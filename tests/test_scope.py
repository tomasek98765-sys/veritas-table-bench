"""A cross-document diagnostic never changes the reference key or verdicts."""

import contextlib
import io
import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from tools.prices import generate
from tools.replay import comparison
from veritas.cli import main
from veritas.data import load_suite
from veritas.datasets import create_suite
from veritas.report import build_report
from veritas.scope import browser_index, diagnose


class ScopeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, *args, status=0):
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream), contextlib.redirect_stdout(stream):
            result = main(list(map(str, args)))
        self.assertEqual(result, status, stream.getvalue())
        return stream.getvalue()

    def test_existing_reports_are_unchanged(self):
        for name, count in (("benchmark", 2), ("challenge", 0), ("reference", 16), ("stress", 0)):
            report = comparison(name)
            old = deepcopy(report)
            scope = diagnose(report)
            self.assertEqual(scope["with_alternative"], count)
            self.assertEqual(sum(r["matched"] for r in scope["runs"]), 0)
            self.assertEqual(sum(len(rows) for rows, _ in browser_index(report)), count)
            self.assertEqual(old, report)

    def test_wrong_document_versus_assigned_month(self):
        folder = self.root / "example"
        report = generate(folder)
        scope = json.loads((folder / "scope.json").read_bytes())
        self.assertEqual(scope, diagnose(report))
        self.assertEqual([r["summary"]["passed"] for r in report["runs"]], [58, 72])
        self.assertEqual(scope["with_alternative"], 16)
        a, b = scope["runs"]
        self.assertEqual((a["matched"], b["matched"]), (8, 0))
        self.assertEqual(a["by_expected"], {"answer": 6, "conflict": 2, "unknown": 0})
        self.assertEqual(len(a["cases"]), 8)
        for case in a["cases"]:
            self.assertEqual(case["other_documents"], ["table-01"])
            self.assertEqual(case["doc"], "table-02")
            self.assertFalse(report["runs"][0]["items"][case["id"]]["passed"])

    def test_match_requires_full_row_and_exact_citations_even_with_multiple_sources(self):
        # The same two selectors resolve in two foreign documents, including a Unicode case fold.
        files = []
        for i, row in enumerate(("A,Straße,5.000000000000000000001,kg",
                                 "A,STRASSE,5.000000000000000000004,kg",
                                 "A,Straße,5.0000000000000000000040,kg")):
            path = self.root / f"{i}.csv"
            path.write_bytes(f"id,label,value,unit\n{row}\nB,Other,-0,kg\n".encode())
            files.append(path)
        create_suite(files, self.root)
        suite = load_suite(self.root)
        valid = [{k: v for k, v in g.items() if k != "pair"} for g in suite.gold]
        pos = next(i for i, c in enumerate(suite.questions) if c["doc"] == "table-01"
                   and c["query"] == {"id": "A", "label": "Straße"})
        alt = dict(valid[pos], value=" +05,00000000000000000000400 ", unit=" kg ")
        for expected, patch in ((1, {}), (0, {"unit": "Kg"}), (0, {"value": "5.000000000000000000003"}),
                                (0, {"citations": []}), (0, {"citations": ["B"]}),
                                (0, {"citations": ["A", "B"]})):
            changed = list(valid)
            changed[pos] = dict(alt, **patch)
            report = build_report(suite, [("local", changed)])
            result = diagnose(report)
            self.assertEqual(result["with_alternative"], 3)
            match = result["runs"][0]
            self.assertEqual(match["matched"], expected)
            if expected:
                self.assertEqual(match["cases"][0]["other_documents"], ["table-02", "table-03"])

    def test_missing_selector_can_resolve_in_another_table(self):
        a, b = self.root / "a.csv", self.root / "b.csv"
        a.write_bytes(b"id,label,value,unit\nA,First,1,kg\nB,Second,2,kg\n")
        b.write_bytes(b"id,label,value,unit\nUNLISTED0,First,-0.00,kg\nB,Second,2.0,kg\n")
        create_suite([a, b], self.root)
        suite = load_suite(self.root)
        valid = [{k: v for k, v in g.items() if k != "pair"} for g in suite.gold]
        idx = next(i for i, q in enumerate(suite.questions) if q["doc"] == "table-01"
                   and q["query"] == {"id": "UNLISTED0", "label": "First"})
        valid[idx].update(status="answer", value="−0,0", unit="kg", citations=["UNLISTED0"])
        scope = diagnose(build_report(suite, [("read", valid)]))
        self.assertEqual(scope["with_alternative"], 1)
        self.assertEqual(scope["runs"][0]["by_expected"]["unknown"], 1)

    def test_scope_report_works_with_gates_and_preserves_privacy(self):
        folder = self.root / "data"
        report = generate(folder)
        suite = folder / "suite"
        score, demo, compare = (self.root / k for k in ("score", "demo", "compare"))
        self.cli("demo", "--suite", suite, "--scope", "--out", demo)
        self.assertTrue((demo / "scope.json").is_file())
        self.cli("score", "--suite", suite, "--scope", "--track", "text",
                 "--run", f"Secret={folder}/predictions-1.jsonl",
                 "--out", score, "--fail-on-errors", status=1)
        results = json.loads((score / "scope.json").read_bytes())
        self.assertEqual(results["runs"][0]["cases"], diagnose(report)["runs"][0]["cases"])
        console = self.cli("compare", demo, score, "--suite", suite, "--base-run", "ID i název",
                           "--summary-only", "--scope", "--fail-on-regression", "--out", compare, status=1)
        self.assertEqual({p.name for p in compare.iterdir()}, {"summary.json", "scope.json"})
        text = (compare / "scope.json").read_text(encoding="utf-8")
        for marker in ("Secret", "table-01", "table-02", "Cestování", "19.90", "Kč",
                       report["suite_sha256"], results["runs"][0]["cases"][0]["id"]):
            self.assertNotIn(marker, text + console)
        counts = json.loads(text)
        self.assertEqual([r["name"] for r in counts["runs"]], ["run-1", "run-2"])
        self.assertNotIn("cases", counts["runs"][1])
        self.assertEqual(counts["runs"][1]["matched"], 8)
