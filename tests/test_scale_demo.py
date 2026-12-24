"""Reproduce the train exercise separately from the four fixed suites."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from tools.scale_demo import generate
from veritas.data import load_suite


class ScaleDemoTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_scale_and_reproducibility(self):
        destination = self.root / "trial"
        report = generate(destination)
        suite = load_suite(destination / "suite")
        self.assertEqual(len(suite.documents["custom"]), 200)
        self.assertEqual(len(suite.questions), 1200)
        self.assertTrue(report["demo"])
        self.assertEqual(report["track"], "text")
        self.assertEqual([x["summary"]["passed"] for x in report["runs"]], [600, 1200])
        self.assertEqual(len(report["changes"][0]["resolved_unsafe"]), 600)
        groups = json.loads((destination / "breakdown.json").read_text(encoding="utf-8"))["groups"]
        self.assertEqual([(g["lang"], g["runs"][0]["summary"]["total"]) for g in groups],
                         [("cs", 600), ("en", 600)])
        self.assertEqual(report, generate(self.root / "repeat"))
        with self.assertRaisesRegex(ValueError, "already exists"):
            generate(destination)

    @unittest.skipUnless(importlib.util.find_spec("openpyxl"), "requires openpyxl")
    def test_excel_and_csv_produce_identical_results(self):
        csv_dir, excel_dir = self.root / "csv", self.root / "excel"
        self.assertEqual(generate(csv_dir), generate(excel_dir, xlsx=True))
        self.assertTrue((excel_dir / "stations.xlsx").is_file())
        for file in ("report.html", "breakdown.json", "suite/questions.jsonl",
                     "suite/gold.jsonl", "suite/documents/custom.csv"):
            self.assertEqual((excel_dir / file).read_bytes(), (csv_dir / file).read_bytes())
