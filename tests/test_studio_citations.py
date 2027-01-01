"""Citation completeness, structured date applicability and independent replay."""
from __future__ import annotations

from copy import deepcopy
from itertools import combinations, permutations
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from experiments.bench20 import citation_cases as study
from tests.test_studio_browser_sessions import run_node
from veritas.studio import Invalid, reports, sessions, tables as t
from veritas.studio.contracts import canonical, digest, read, seal
from veritas.studio.reference import verified
from veritas.studio.table_variants import variant


def replies(c):
    ids = [r["id"] for r in c["rows"]]
    answer = t.solution(c)
    for n in range(len(ids)+1):
        for selected in combinations(ids, n):
            for order in permutations(selected):
                yield dict(answer, citations=list(order))
    yield dict(answer, citations=["unknown"])
    yield dict(answer, citations=answer["citations"]*2)
    yield dict(answer, unit="EUR")
    yield dict(answer, value="42")


def check(c, ids):
    return t.score(c, t.response(c, dict(t.solution(c), citations=ids)))


class EvidenceRules(unittest.TestCase):
    def test_only_both_addends_count_never_the_total_or_a_superset(self):
        c = study.cases()[0]
        self.assertEqual(t.solution(c), dict(status="answer", value="200", unit="CZK", citations=["R1", "R3"]))
        self.assertFalse(c["exclude"])
        self.assertIsNone(c["allow"])
        for n in range(4):
            for order in permutations(("R1", "R2", "R3"), n):
                r = check(c, list(order))
                self.assertTrue(r["value_ok"] and r["unit_ok"])
                self.assertEqual(r["citations_ok"], set(order) == {"R1", "R3"})
                self.assertEqual(r["status"] == "pass", r["citations_ok"])
        self.assertEqual(check(c, ["R2"])["first"]["code"], "insufficient_evidence")
        self.assertEqual(check(c, ["R1", "R2", "R3"])["first"]["code"], "extra_citation")
        c["rows"][1]["value"] = "190"
        self.assertEqual(verified(c)["value"], "200")
        c["rows"][0]["value"] = "125"
        self.assertEqual(verified(c)["value"], "205")

    def test_only_day_changes_the_accepted_proof(self):
        _, first, second = study.cases()
        self.assertEqual(first["rows"], second["rows"])
        self.assertNotEqual(digest(t.reader(first)), digest(t.reader(second)))
        self.assertEqual(dict(first["query"], as_of=study.DAYS[1]), second["query"])
        for c, valid, invalid in ((first, "R2", "R1"), (second, "R1", "R2")):
            self.assertEqual(verified(c)["selected"], [valid])
            self.assertEqual(t.solution(c)["value"], "90")
            self.assertEqual(check(c, [valid])["status"], "pass")
            for ids in ([invalid], [invalid,valid], [valid,invalid]):
                r = check(c, ids)
                self.assertTrue(r["value_ok"] and r["unit_ok"] and not r["citations_ok"])
                self.assertEqual(r["first"], dict(code="date_exception", row=invalid, step=1))
                files = reports.files([r])
                self.assertIn(b"date_exception", b"".join(files.values()))
                self.assertFalse(any(b"2026-06" in b or b"Day pass" in b for b in files.values()))
            self.assertEqual(check(c, [])["first"]["code"], "insufficient_evidence")
        with self.assertRaises(Invalid):
            t.score(second, t.response(first, t.solution(first)))
        first["query"]["as_of"] = "2026-06-03"
        self.assertEqual(verified(first)["groups"], [["R1"], ["R2"]])
        self.assertEqual(check(first, ["R1", "R2"])["first"]["code"], "extra_citation")

    def test_date_precedes_arithmetic_missing_values_units_and_conflicts(self):
        day = "2024-02-29"
        for op in t.OPS:
            for amount, unit in (("25", "kg"), (None, "kg"), ("150", "USD")):
                c = t.task([t.row("A", "A", "7", "kg"), t.row("B", "B", amount, unit, except_on=day)],
                           op=op, as_of=day)
                k = verified(c)
                self.assertEqual(k["value"], {"count":"1", "range":"0"}.get(op, "7"))
                self.assertEqual(k["groups"], [["A"]])
                c["exclude"] = ["A"]
                self.assertEqual(verified(c)["state"], "no_permitted_proof")
        rows = [t.row("A", "A", "7", "kg"), t.row("B", "B", "2", "kg")]
        self.assertEqual(verified(t.task(rows, op="sum", exclude=["B"]))["state"], "no_permitted_proof")

    def test_empty_day_and_join_proofs(self):
        day = "2026-06-01"
        rows = [t.row("A", "F", "9", "kg", "K", except_on=day)]
        self.assertEqual(verified(t.task(rows, as_of=day))["state"], "no_match")
        missing = t.task(rows, as_of=day, on_missing="report")
        self.assertEqual(t.solution(missing), dict(status="missing", value=None, unit=None, citations=[]))
        count = t.task(rows, as_of=day, op="count")
        self.assertEqual(t.solution(count), dict(status="answer", value="0", unit="rows", citations=[]))
        rows.append(t.row("B", "F", "2", "kg", "K"))
        joined = t.task(rows, selector="join", match="F", op="sum", as_of=day,
                        links=[dict(id="M", label="F", key="K")])
        self.assertEqual(verified(joined)["groups"], [["B", "M"]])
        self.assertEqual(check(joined, ["A", "M"])["first"]["code"], "date_exception")
        self.assertEqual(check(joined, ["B"])["first"]["code"], "insufficient_evidence")
        self.assertEqual(check(joined, ["B", "M"])["status"], "pass")

    def test_footnote_survives_reordering_and_source_rename(self):
        _, first, _ = study.cases()
        for recipe in ("reorder", "unrelated", "new_source", "excluded_twin"):
            new = variant(first, recipe)["task"]
            k = verified(new)
            self.assertEqual(k["value"], "90")
            self.assertNotIn("R1", k["selected"])
            self.assertEqual(check(new, ["R1"])["first"]["code"], "date_exception")

    @staticmethod
    def invalid():
        for key in ("as_of", "except_on"):
            for bad in (None, 42, False, [], "20260601", "2026-06-1", "2026-06-01T00:00:00Z",
                        "0000-01-01", "2025-02-29", "2026-02-30", "2026-06-01\n", "2026-13-01",
                        "2026-W01-2", "2026-00-15", "2026-06-01 ", "２０２６-０６-０１"):
                c = study.cases()[1]
                (c["query"] if key == "as_of" else c["rows"][0])[key] = bad
                yield c
        c = study.cases()[1]
        del c["query"]["as_of"]
        yield c
        c = study.cases()[1]
        c["rows"][0]["except"] = "2026-06-01"
        yield c

    def test_dates_are_strict_and_optional(self):
        for c in self.invalid():
            with self.subTest(case=c), self.assertRaises(Invalid):
                t.derive(c)
        for day in ("0001-01-01","2000-02-29","2024-02-29","9999-12-31"):
            c = t.task([t.row("x", "One", "1", "kg", except_on=day)], as_of=day)
            self.assertEqual(verified(c)["state"], "no_match")
        c = study.cases()[0]
        self.assertNotIn("as_of", c["query"])
        self.assertNotIn(sessions.DATE_RULE, sessions.messages(c, study.config("small"))[0]["content"])

    def test_sealed_plan_and_reader_have_no_operator_keys(self):
        spec = study.checked_plan()
        for c, a in zip(study.cases(), spec["assignments"], strict=True):
            left = sessions.messages(c, study.config("small"))
            self.assertEqual(left, sessions.messages(c, study.config("large")))
            self.assertEqual(digest(left), a["initial_sha256"]["small"])
            payload = json.loads(left[1]["content"])
            self.assertEqual(payload, t.reader(c))
            self.assertNotIn(c["id"], left[1]["content"])
            self.assertTrue(set(payload).isdisjoint({"groups","selected","key","expected","result","runs"}))
            self.assertEqual(payload["exclude"], [])
            self.assertIsNone(payload["allow"])
            self.assertEqual("as_of" in c["query"], sessions.DATE_RULE in left[0]["content"])

    def test_csv_cli_with_explicit_date_exceptions(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            data = folder/"prices.csv"
            data.write_text("id,label,value,unit\nX,Fare,55,CZK\nY,Fare,120,CZK\n", encoding="utf-8")
            cmd = [sys.executable, "-BS", "-m", "veritas.studio", "table", str(data), "--proof", "one"]
            for i, flags in enumerate((["--except-on","X=2026-06-01"],
                                       ["--as-of","2026-06-01","--except-on","Z=2026-06-01"],
                                       ["--as-of","2026-06-01","--except-on","X=2026-06-01","--except-on","X=2026-06-02"],
                                       ["--as-of","2026-06-01","--except-on","X=2026-06-01"])):
                out = folder/str(i)
                proc = subprocess.run([*cmd, *flags, "--out", str(out)], capture_output=True, timeout=30)
                self.assertNotIn(b"Traceback", proc.stderr)
                if i < 3:
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertFalse(out.exists())
                else:
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    self.assertEqual(read(out/"key.json")["groups"], [["Y"]])
                    self.assertEqual(read(out/"key.json")["value"], "120")

    @unittest.skipUnless(shutil.which("node"), "requires Node for independent browser logic")
    def test_browser_parity_including_malformed_dates_and_all_proofs(self):
        inputs, expected, prompts = [], [], []
        for c in self.invalid():
            inputs.append(dict(task=canonical(seal(c)).decode(), answers=[], invalid=True))
            expected.append(None)
        tasks = study.cases()
        for day in ("2024-02-29","0001-01-01","9999-12-31"):
            for op in t.OPS:
                tasks.append(t.task([t.row("X","Old","8","kg",except_on=day),
                                     t.row("Y","New","7","kg")], as_of=day, op=op))
        for c in tasks:
            answers = list(replies(c))
            inputs.append(dict(task=canonical(seal(c)).decode(), answers=answers))
            expected.append(dict(key=verified(c), reader=t.reader(c), valid=t.solution(c),
                                 results=[t.score(c, t.response(c, x, "recorded")) for x in answers]))
            prompts.append(dict(task=c, cfg=study.config("small"), initial=True))
        run = subprocess.run(["node", str(Path(__file__).with_name("studio_tables.cjs"))], check=True,
                             input=json.dumps(inputs).encode(), capture_output=True, timeout=90)
        self.assertEqual([json.loads(line) for line in run.stdout.splitlines()], expected)
        self.assertEqual(run_node(prompts), [sessions.messages(v["task"], v["cfg"]) for v in prompts])
