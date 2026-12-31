"""Table authoring, closed-world evidence, decimals and two-runtime agreement."""
from copy import deepcopy
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
import json
from pathlib import Path
import random
import shutil
import subprocess
import unittest

from veritas.studio import Invalid
from veritas.studio.contracts import canonical, seal
from veritas.studio.reports import files, share
from veritas.studio.reference import verified
from veritas.studio.sources import default_mapping, parse_csv, project
from veritas.studio.tables import (OPS, derive, reader, render, response, row, score,
                                   solution, task, units, validate)


def sample(**options):
    rows = [row("P1", "Praha", "10.0", "kg", "N"), row("B", "Brno", "10", "kg", "S"),
            row("P2", "Praha", "10", "kg", "N"), row("M", "Most", None, "kg", "N")]
    return task(rows, **dict(dict(selector="label", match="Praha", proof="one"), **options))


def mark(c, answer):
    return score(c, response(c, answer))


class Tables(unittest.TestCase):
    def test_partial_and_extra_citations_and_reversed_order(self):
        c = sample()
        self.assertEqual(derive(c)["groups"], [["P1"], ["P2"]])
        for option in (0, 1):
            self.assertEqual(mark(c, solution(c, option))["status"], "pass")
        r = mark(c, dict(solution(c), citations=["P1", "P2"]))
        self.assertEqual(r["first"]["code"], "extra_citation")
        both = sample(proof="all")
        self.assertEqual(mark(both, solution(c))["first"]["code"], "insufficient_evidence")
        self.assertEqual(mark(both, dict(solution(both), citations=["P2", "P1"]))["status"], "pass")
        self.assertEqual(mark(both, dict(solution(both), citations=["P1", "P1"]))["first"]["code"],
                         "invalid_reply")

    def test_right_number_wrong_evidence(self):
        c = sample(exclude=["P1"])
        for bad, code in (("P1", "excluded_citation"), ("B", "insufficient_evidence"),
                          ("made-up", "unknown_citation")):
            r = mark(c, dict(solution(c), citations=[bad]))
            self.assertEqual(r["first"]["code"], code)
            self.assertTrue(r["value_ok"] and r["unit_ok"])
            self.assertFalse(r["citations_ok"])
        self.assertEqual(mark(c, dict(solution(c), value="10.000", unit="mg"))["first"]["code"],
                         "wrong_unit")
        self.assertEqual(mark(c, dict(solution(c), value="9"))["first"]["code"], "wrong_value")
        self.assertEqual(derive(sample(allow=["B"]))["state"], "no_permitted_proof")
        with self.assertRaises(Invalid):
            sample(allow=["P1"], exclude=["P1"])

    def test_exclusion_never_hides_a_disagreement(self):
        c = sample(exclude=["P2"])
        c["rows"][2]["value"] = "9"
        self.assertEqual(derive(c)["state"], "conflicting_values")
        self.assertEqual(mark(c, {"bad": True})["status"], "blocked")
        c["query"]["on_conflict"] = "report"
        self.assertEqual(derive(c)["state"], "no_permitted_proof")
        c["exclude"] = []
        c["rows"].append(row("P3", "Praha", "10", "kg"))
        self.assertEqual(derive(c)["groups"], [["P1", "P2"], ["P2", "P3"]])
        self.assertEqual(solution(c), dict(status="conflict", value=None, unit=None, citations=["P1", "P2"]))
        self.assertEqual(mark(c, solution(c, 1))["status"], "pass")
        wrong = dict(solution(c), status="missing")
        self.assertEqual(mark(c, wrong)["first"]["code"], "wrong_decision")
        self.assertEqual(mark(c, dict(solution(c), value="0"))["first"]["code"], "invalid_reply")

    def test_missing_and_zero_are_distinct(self):
        c = sample(match="Most")
        self.assertEqual(derive(c)["state"], "missing_value")
        with self.assertRaises(Invalid):
            reader(c)
        c["query"]["on_missing"] = "report"
        self.assertEqual(solution(c), dict(status="missing", unit=None, value=None, citations=["M"]))
        c["query"]["match"] = "Kladno"
        self.assertEqual(solution(c)["citations"], [])
        c["rows"][-1].update(label="Kladno", value="-0.00000")
        self.assertEqual(solution(c)["value"], "0")
        c = sample(selector="group", match="N", op="sum", proof="all", on_missing="report")
        self.assertEqual(solution(c)["status"], "missing")
        c["query"]["op"] = "count"
        self.assertEqual(solution(c)["value"], "3")
        c["query"]["match"] = "other"
        self.assertEqual(solution(c), dict(status="answer", value="0", unit="rows", citations=[]))

    def test_units_and_extrema(self):
        a = sample(selector="all", match=None, op="maximum")
        a["rows"][-1]["value"] = "1"
        self.assertEqual(derive(a)["groups"], [["B"], ["P1"], ["P2"]])
        a["rows"][0]["unit"] = "lbs"
        self.assertEqual(derive(a)["state"], "mixed_units")
        a["query"].update(op="lookup", on_conflict="report", selector="label", match="Praha")
        self.assertEqual(solution(a)["status"], "conflict")
        a["query"].update(op="mean")
        with self.assertRaises(Invalid):
            validate(a)

    def test_arithmetic_does_not_depend_on_python_decimal_context(self):
        cases = [["0.1", "0.2"], ["-0.000001", "-0.000002"], ["-0.000001", "0"],
                 ["999999999999999999.999999"] * 256, ["970000000000000001", "-980000000000000001", "1"]]
        for values in cases:
            numbers = list(map(Decimal, values))
            with localcontext() as ctx:
                ctx.prec = 48
                total = sum(numbers)
                avg = (total / len(numbers)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_EVEN)
                expected = dict(mean=avg, sum=total, minimum=min(numbers), maximum=max(numbers),
                                range=max(numbers)-min(numbers))
            with localcontext() as ctx:
                ctx.prec = 4
                for op, result in expected.items():
                    c = task([row(str(i), "x", n, "ks") for i, n in enumerate(values)], op=op)
                    self.assertEqual(Decimal(solution(c)["value"]), result)
                    self.assertEqual(mark(c, solution(c))["status"], "pass")
        for value in (True, 1, None, "1.", "1e2", " 1", "00", "1,23", "1.2345678", "0\n",
                      "９", "1000000000000000000"):
            with self.assertRaises(Invalid):
                units(value)
        self.assertEqual(render(units("-0.200000")), "-0.2")

    def test_unique_and_ambiguous_join(self):
        links = [dict(id="L2", key="N", label="North"), dict(id="L1", key="N", label="North")]
        c = sample(selector="join", match="North", links=links, op="count", proof="all")
        self.assertEqual(derive(c)["groups"], [["L1", "M", "P1", "P2"], ["L2", "M", "P1", "P2"]])
        self.assertEqual(mark(c, dict(solution(c), citations=["P1", "P2", "M"]))["status"], "fail")
        c["exclude"] = ["L2"]
        self.assertEqual(derive(c)["groups"], [["L1", "M", "P1", "P2"]])
        for key, label in (("N", "South"), ("S", "North")):
            bad = deepcopy(c)
            bad["links"][1].update(key=key, label=label)
            self.assertEqual(derive(bad)["state"], "ambiguous_key")
        c["links"][0]["id"] = "M"
        with self.assertRaises(Invalid):
            derive(c)

    def test_reader_redaction_and_binding(self):
        c = sample(name="secret-case-has-two-answers")
        p = reader(c)
        self.assertNotIn(c["id"], json.dumps(p))
        self.assertEqual(reader(sample()), p)
        self.assertFalse({"status", "answer", "groups", "selected", "state"} & p.keys())
        p["rows"].clear()
        self.assertEqual(len(c["rows"]), 4)
        r = response(c, solution(c))
        c["rows"][0]["unit"] = "g"
        with self.assertRaises(Invalid):
            score(c, r)
        for obj in [dict(c, spare=True), dict(c, allow=["U"]), dict(c, exclude=["M", "M"]),
                    dict(c, rows=[]), dict(c, links=[None]), dict(c, query=dict(c["query"], selector="all"))]:
            with self.assertRaises(Invalid):
                derive(obj)

    def test_invalid_is_not_incomplete_or_blocked(self):
        c = sample()
        for item in c['rows']:
            item['unit'] = 'SecretUnit-kg'
        failed = mark(c, {})
        missing = mark(c, None)
        blocked = mark(sample(match="no-match"), {})
        ok = mark(c, solution(c))
        entries = [failed, missing, blocked, ok]
        self.assertEqual(share(entries)["counts"], {"pass": 1, "fail": 1, "incomplete": 1, "blocked": 1})
        self.assertEqual(share(entries)["scored"], 2)
        for data in files(entries).values():
            for forbidden in (b"Praha", b"P1", b"SecretUnit-kg", b"Brno", b"case_sha256"):
                self.assertNotIn(forbidden, data)

    def test_bounded_alternative_expansion(self):
        c = task([row(str(i), "a", str(i), "kg") for i in range(256)], proof="one", on_conflict="report")
        key = derive(c)
        self.assertEqual((key["state"], key["groups"]), ("too_many_proofs", []))
        c["allow"] = ["1", "255"]
        self.assertEqual(solution(c)["citations"], ["1", "255"])


GOOD = [
    dict(csv='\ufeffid;label;value;unit;private\r\na;"V, ""A""";-12,035;€;SECRET\r\n'
             'z;🙂;;JPY;SECRET\r\n', options=dict(comma=True)),
    dict(csv="name\tdata\nX\t0\nY\t3\n", options=dict(fixed_unit="pcs")),
    dict(csv="key,id,label\nN,n1,北\nS,n2,南", options=dict(links=True)),
    dict(csv='číslo;město;kusů;oddíl;vlastník\nA1;"Praha; 1";5;V;SECRET',
         mapping=dict(id="číslo", label="město", value="kusů", unit=None, group="oddíl"),
         options=dict(fixed_unit="ks")),
    dict(csv="label,value,unit,group\nA,,kg,x\nB,0,kg,", options={}),
    dict(csv="name,data\n\"👨‍👩‍👧‍👦\",1", options=dict(fixed_unit="kg"))
]


class Sources(unittest.TestCase):
    def test_columns_and_ignored_values_never_pass_to_reader(self):
        for x in GOOD:
            sheet = parse_csv(x["csv"])
            result = project(sheet, x.get("mapping"), **x["options"])
            self.assertNotIn("SECRET", json.dumps(result))
        self.assertEqual(project(parse_csv(GOOD[0]["csv"]), comma=True), [
            row("a", 'V, "A"', "-12.035", "€"), row("z", "🙂", None, "JPY")])
        self.assertEqual(project(parse_csv(GOOD[1]["csv"]), fixed_unit="ks")[1]["id"], "r3")
        self.assertIsNone(default_mapping(parse_csv(GOOD[0]["csv"]))["group"])

    def test_broken_rows_ambiguous_csv_and_column_collisions(self):
        for bad in ["a;a\n1;2", "a,b\nx", "a,b\n1,2,\n", 'a,b\n"x,y', 'a,b\nx",12', 'a,b\n"x"z,1',
                    "a,b\n1,2\n\n", 'a,b\n"x\ny",3', "a,b;c\n1,2;3", b"\xff,1\n1,1", "a,b\nn,\x00"]:
            with self.subTest(bad=bad), self.assertRaises(Invalid):
                parse_csv(bad)
        sheet = parse_csv("label,value\n1,1.3")
        for m, opts in ((None, {}), (None, dict(comma=True, fixed_unit="K")),
                        (dict(id=None, label="label", value="label", group=None, unit=None), dict(fixed_unit="K"))):
            with self.assertRaises(Invalid):
                project(sheet, m, **opts)

    @unittest.skipUnless(shutil.which("node"), "Node required for second implementation")
    def test_browser_parity(self):
        inputs, expected = [], []
        for x in GOOD:
            t = parse_csv(x["csv"])
            inputs.append(x)
            expected.append(dict(sheet=t, rows=project(t, x.get("mapping"), **x["options"])))
        for s in ["a,b\n1", 'a,b\n"a"z,1', "a,b;c\n1,2;3", "a,b\n1,1\n\n", "a,b\n1,1,1"]:
            inputs.append(dict(csv=s, options=dict(fixed_unit="kg"), invalid=True))
            expected.append(None)
        rng = random.Random(117)
        for i in range(280):
            op = OPS[i % len(OPS)]
            selector = ("label", "group", "join", "all", "id")[i % 5]
            links = [dict(id="L1", key="x", label="Z"), dict(id="L2", key="x", label="Z")] if selector == "join" else []
            rows = [row(f"k{n}", ("Z", "⭐", "Z")[n % 3],
                        rng.choice(["0", "1.0", "2", "0.000001", None, "-9007199254740993.999999"]),
                        "mg" if i % 11 or n else "g", "x" if n % 2 else "y") for n in range(6)]
            match = dict(label="Z", group="x", join="Z", all=None, id="k4")[selector]
            proof = "one" if op in ("lookup", "minimum", "maximum") and i % 3 else "all"
            c = task(rows, name=f"x-{i}", op=op, selector=selector, match=match, links=links, proof=proof,
                     on_conflict="report" if i % 2 else "block", on_missing="report" if i % 3 else "block",
                     exclude=["k3"] if i % 4 == 0 else [])
            k = verified(c)
            ok = k["state"] == "ready"
            valid = solution(c, len(k["groups"])-1) if ok else None
            answers = [None, {}, dict(status="abstain", value=None, unit=None, citations=["fake"])]
            if ok:
                answers.extend([valid, dict(valid, citations=["k1"]), dict(valid, status="answer", value="3", unit="g")])
            inputs.append(dict(task=canonical(seal(c)).decode(), answers=answers))
            expected.append(dict(key=k, reader=reader(c) if ok else None, valid=valid,
                                 results=[score(c, response(c, a, "recorded")) for a in answers]))
        run = subprocess.run(["node", str(Path(__file__).with_name("studio_tables.cjs"))], check=True,
                             input=json.dumps(inputs, ensure_ascii=False).encode(), capture_output=True, timeout=60)
        actual = list(map(json.loads, run.stdout.splitlines()))
        self.assertEqual(len(actual), len(expected))
        for i, (a, b) in enumerate(zip(expected, actual)):
            with self.subTest(i=i):
                self.assertEqual(a, b)
