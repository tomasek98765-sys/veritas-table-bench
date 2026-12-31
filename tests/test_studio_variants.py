"""A second reference for table tasks and counterfactuals tested across runtimes."""
from copy import deepcopy
from decimal import localcontext
import json
from pathlib import Path
import random
import shutil
import subprocess
import unittest

from veritas.studio.contracts import Invalid, digest
from veritas.studio.reference import verified
from veritas.studio.table_variants import RECIPES, validate_variant, variant
from veritas.studio.tables import OPS, row, solution, task
from veritas.studio.variants import NotApplicable


def sample(**changes):
    rows = [row("P1", "Aloe", "490", "CZK", "A"), row("P2", "Aloe", "490.00", "CZK", "A"),
            row("K8", "Aloe XL", "690", "CZK", "B"), row("H7", "Mint", None, "CZK", "B")]
    kwargs = dict(selector="label", match="Aloe", proof="one", exclude=["P1"],
                  on_conflict="report", on_missing="report")
    kwargs.update(changes)
    return task(rows, **kwargs)


def cases():
    yield sample()
    yield sample(allow=["P2"])
    yield sample(match="Mint")
    yield sample(match="absent")
    yield sample(match="absent", on_missing="block")
    yield sample(selector="id", match="P2")
    yield sample(selector="group", match="A")
    yield sample(selector="join", match="Área", exclude=[],
                 links=[dict(id="L", key="A", label="Área"), dict(id="L1", key="A", label="Área")])
    for op in OPS:
        for unit in ["kg", "unit-B"]:
            rows = [row("V001", "🇨🇿" * 126, "999999999999999999.999999", unit),
                    row("x", "Item 1", "12", unit)]
            yield task(rows, op=op, selector="id", match="V001")
        for selector, match in (("label", "Aloe"), ("all", None), ("group", "A")):
            yield sample(selector=selector, match=match, op=op, proof="all", exclude=[])


class Variants(unittest.TestCase):
    def test_ten_variants_require_a_specified_effect(self):
        c = sample()
        answers = {}
        for recipe in RECIPES:
            record = variant(c, recipe)
            new = validate_variant(c, record)
            answers[recipe] = solution(new)
            self.assertEqual(record["parent_sha256"], digest(c))
            self.assertEqual(record["key_sha256"], digest(verified(new)))
            for key, value in [("changed", ["bogus"]), ("parent_sha256", "0" * 64), ("generator", "v2")]:
                with self.assertRaises(Invalid):
                    validate_variant(c, dict(record, **{key: value}))
        for recipe in ("reorder", "near_name", "same_value", "unrelated", "excluded_twin"):
            self.assertEqual(answers[recipe], solution(c))
        self.assertEqual(answers["change_unit"], dict(solution(c), unit="EUR"))
        self.assertEqual(answers["change_price"], dict(solution(c), value="491"))
        self.assertEqual(answers["new_source"], dict(solution(c), citations=["V001"]))
        self.assertEqual(answers["blank"], dict(status="missing", value=None, unit=None, citations=["P2"]))
        self.assertEqual(answers["conflict"], dict(status="conflict", value=None, unit=None,
                                                  citations=["P2", "V001"]))
        self.assertEqual(c, sample())
        with self.assertRaises(NotApplicable):
            variant(sample(on_conflict="block"), "conflict")
        with self.assertRaises(NotApplicable):
            variant(task([row("A", "A", "1", "pcs")]), "reorder")

    def test_deterministic_variants_in_both_runtimes(self):
        inputs, expected = [], []
        for c in cases():
            inputs.append(c)
            variants = {}
            for recipe in RECIPES:
                try:
                    record = variant(c, recipe)
                except NotApplicable:
                    continue
                variants[recipe] = digest(record)
            expected.append(variants)
        self.assertGreater(sum(map(len, expected)), 140)
        if not shutil.which("node"):
            self.skipTest("Node required for second implementation")
        proc = subprocess.run(["node", str(Path(__file__).with_name("studio_variants.cjs"))], check=True,
                              input=json.dumps(inputs, ensure_ascii=False).encode(), capture_output=True, timeout=60)
        actual = list(map(json.loads, proc.stdout.splitlines()))
        self.assertEqual(len(expected), len(actual))
        for i, pair in enumerate(zip(expected, actual)):
            with self.subTest(i=i):
                self.assertEqual(*pair)

    def test_independent_sql_key_including_ambiguity_extrema_and_precision(self):
        r = random.Random(4655)
        with localcontext() as ctx:
            ctx.prec = 3
            for i in range(600):
                op = r.choice(OPS)
                selector = r.choice(["label", "id", "group", "join", "all"])
                match = None if selector == "all" else ("1" if selector == "id" else "A")
                links = []
                if selector == "join":
                    links = [dict(id="X", key="A", label="A"),
                             dict(id="Y", key=r.choice(["A", "A", "B"]), label=r.choice(["B", "A"]))]
                rows = [row(str(k), r.choice("ABA"), r.choice(["123456789012345678.123456", "-0.5",
                         "-0.000001", "-0.000002", "2.0", "2", None, "0.001"]),
                         "kg" if i % 4 or k else "g", r.choice("ABA")) for k in range(1, r.randint(3, 10))]
                if i % 7 == 0:
                    rows[-1]["unit"] = "pcs"
                proof = r.choice(["one", "all"]) if op in ("lookup", "minimum", "maximum") else "all"
                c = task(rows, op=op, selector=selector, match=match, links=links, proof=proof,
                         on_missing=r.choice(["report", "block"]), on_conflict=r.choice(["report", "block"]),
                         exclude=[x["id"] for x in rows + links if r.random() < 0.15])
                original = deepcopy(c)
                verified(c)
                self.assertEqual(c, original)
        big = task([row(str(i), "x", str(i), "u") for i in range(256)], proof="one", on_conflict="report")
        self.assertEqual(verified(big)["state"], "too_many_proofs")
