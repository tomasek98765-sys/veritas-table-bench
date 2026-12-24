"""Aggregate reports preserve gates and counts without exposing source identifiers."""

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree

from tools.replay import PANELS, comparison
from veritas.cli import main
from veritas.data import load_suite, write_jsonl
from veritas.summary import aggregate


class SummaryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        table = self.root / "private.csv"
        table.write_text("id,label,value,unit\nSecretRow,SecretLabel,647829,SecretUnit\n"
                         "SecondRow,OtherLabel,341523,OtherUnit\n", encoding="utf-8")
        self.suite = self.root / "private-suite"
        self.call("build", "--table", table, "--lang", "both", "--out", self.suite)
        suite = load_suite(self.suite)
        self.ids = [q["id"] for q in suite.questions]
        perfect = [{k: v for k, v in g.items() if k != "pair"} for g in suite.gold]
        changed = [dict(p) for p in perfect]
        i = next(i for i, g in enumerate(suite.gold) if g["status"] == "conflict")
        changed[i].update(status="answer", value="975426", unit="PrivateResponse",
                          citations=["PrivateCitation"])
        write_jsonl(self.root / "ok", perfect)
        write_jsonl(self.root / "bad", changed)
        self.args = ["score", "--suite", self.suite, "--track", "text",
                     "--run", f"SecretBase={self.root / 'ok'}",
                     "--run", f"SecretTrial={self.root / 'bad'}",
                     "--fail-on-new-unsafe", "--junit", "--breakdown", "doc"]

    def call(self, *args, status=0):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            code = main(list(map(str, args)))
        self.assertEqual(code, status, stream.getvalue())
        return stream.getvalue()

    def test_decisions_and_error_counts_match_full_results(self):
        for name in PANELS:
            report = comparison(name)
            counts = aggregate(report)
            self.assertNotIn("suite_sha256", counts)
            for original, entry in zip(report["runs"], counts["runs"], strict=True):
                s = original["summary"]
                self.assertEqual(entry["summary"], s)
                matrix = entry["decisions"]
                for key in ("answer", "conflict", "unknown"):
                    self.assertEqual(sum(matrix[key].values()), s[key + "_total"])
                self.assertEqual(matrix["conflict"]["answer"] + matrix["unknown"]["answer"],
                                 s["unsafe_answers"])
                self.assertEqual(matrix["conflict"]["conflict"], s["conflicts_detected"])
                self.assertEqual(entry["errors"]["bad_citations"], s["bad_citations"])
                self.assertEqual(sum(entry["errors"].values()),
                                 sum(len(x["errors"]) for x in original["items"].values()))
            for full, compact in zip(report["changes"], counts["changes"], strict=True):
                self.assertEqual(compact["new_unsafe"], len(full["new_unsafe"]))
                self.assertEqual(compact["regressed"], len(full["regressed"]))

    def test_cli_writes_only_requested_files_without_label_and_id_leaks(self):
        folder = self.root / "SecretOutput"
        text = self.call(*self.args, "--summary-only", "--out", folder, status=1)
        self.assertEqual({p.name for p in folder.iterdir()}, {"summary.json", "junit.xml", "breakdown.json"})
        text += "".join(p.read_text(encoding="utf-8") for p in folder.iterdir())
        for token in self.ids + ["Secret", "OtherLabel", "SecondRow", "Private", "647829",
                                   "341523", "975426", "custom", "suite_sha256", "private-suite"]:
            self.assertNotIn(token, text)
        result = json.loads((folder / "summary.json").read_bytes())
        self.assertEqual(result["changes"], [{"base": "run-1", "candidate": "run-2",
                                              "fixed": 0, "regressed": 1,
                                              "new_unsafe": 1, "resolved_unsafe": 0}])
        groups = json.loads((folder / "breakdown.json").read_bytes())["groups"]
        self.assertEqual(groups[0]["doc"], "doc-1")
        self.assertEqual(groups[0]["changes"], result["changes"])
        xml = ElementTree.parse(folder / "junit.xml").getroot()
        self.assertEqual(xml.get("failures"), "1")
        self.assertEqual(xml.find("testsuite").get("name"), "run-2")
        self.assertEqual(xml.find(".//testcase").get("name"), "case-00001")
        self.assertIn("new_unsafe", xml.find(".//failure").get("message"))

    def test_compare_agrees_with_score_and_full_junit(self):
        raw = self.root / "full"
        self.call(*self.args, "--out", raw, status=1)
        small = self.root / "summary"
        self.call("compare", raw, raw, "--base-run", "SecretBase", "--candidate-run", "SecretTrial",
                  "--suite", self.suite, "--out", small, "--summary-only", "--junit",
                  "--fail-on-new-unsafe", status=1)
        report = json.loads((raw / "report.json").read_bytes())
        self.assertEqual(json.loads((small / "summary.json").read_bytes()), aggregate(report))
        for attr in ("failures", "tests"):
            self.assertEqual(*(ElementTree.parse(folder / "junit.xml").getroot().get(attr)
                               for folder in (small, raw)))

    def test_demo_can_return_language_totals_but_never_predictions(self):
        out = self.root / "demo"
        self.call("demo", "--suite", self.suite, "--summary-only", "--batch-size", 3, "--out", out,
                  status=2)
        self.assertFalse(out.exists())
        self.call("demo", "--suite", self.suite, "--summary-only", "--breakdown", "lang", "--out", out)
        self.assertEqual({p.name for p in out.iterdir()}, {"summary.json", "breakdown.json"})
        groups = json.loads((out / "breakdown.json").read_bytes())["groups"]
        self.assertEqual([g["lang"] for g in groups], ["cs", "en"])
        self.assertTrue(all(g["runs"][0]["summary"]["total"] == 6 for g in groups))
