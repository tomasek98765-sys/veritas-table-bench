"""Protect the registered packet, the reference counts and the wording figures."""

from copy import deepcopy
import json
from pathlib import Path
import unittest
from xml.etree import ElementTree

from tools import wording_figures
from tools.review_run import WORDING_REQUESTS, WORDING_REFERENCES
from tools.wording import NAMES, RECORD

ROOT = Path(__file__).resolve().parents[1]


class WordingRecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = json.loads((RECORD / "study.json").read_bytes())
        cls.styles = json.loads((RECORD / "styles.json").read_bytes())

    def test_every_style_covers_the_same_decisions_and_all_paired_changes_balance(self):
        self.assertEqual(self.study["requests_sha256"], WORDING_REQUESTS)
        self.assertEqual(self.study["references_sha256"], WORDING_REFERENCES)
        self.assertEqual(self.styles["styles"], list(NAMES))
        for data, run in zip(self.styles["runs"], self.study["runs"], strict=True):
            styles = data["styles"]
            self.assertEqual(set(styles), set(NAMES))
            original = styles["direct"]["passed"]
            for row in styles.values():
                self.assertEqual(row["total"], 864)
                self.assertEqual(row["passed"], original + row["fixed"] - row["lost"])
                totals = [row[key + "_passed"] for key in ("answer", "conflict", "unknown")]
                self.assertTrue(all(0 <= n <= 288 for n in totals))
                self.assertEqual(row["passed"], sum(totals))
            for key in ("passed", "total", "answer_passed", "conflict_passed", "unknown_passed"):
                self.assertEqual(sum(row[key] for row in styles.values()), run["counts"][key])
            self.assertEqual(sum(row["unsupported"] for row in styles.values()), run["counts"]["unsupported_number"])

    def test_figures_and_their_accessible_descriptions_include_both_denominators(self):
        self.assertEqual(wording_figures.measures(self.study, self.styles), [
            ("BernoulliNB", 269, 3456, 72, 576), ("DecisionTreeClassifier", 149, 3456, 142, 576)])
        for lang in ("cs", "en"):
            svg = (ROOT / "docs" / f"wordings-{lang}.svg").read_bytes()
            self.assertEqual(wording_figures.figure(self.study, self.styles, lang).encode(), svg)
            root = ElementTree.fromstring(svg)
            description = root.find("{http://www.w3.org/2000/svg}desc").text
            for label in ("269/3456", "149/3456", "72/576", "142/576"):
                self.assertIn(label, description)

    def test_figures_reject_mixed_sources_and_inconsistent_histograms(self):
        broken = deepcopy(self.styles)
        broken["runs"][1]["unsupported_histogram"][0] -= 1
        broken["runs"][1]["unsupported_histogram"][1] += 1
        with self.assertRaisesRegex(ValueError, "histogram"):
            wording_figures.measures(self.study, broken)
        with self.assertRaisesRegex(ValueError, "same six-wording"):
            wording_figures.measures(self.study, dict(self.styles, requests_sha256="0" * 64))
