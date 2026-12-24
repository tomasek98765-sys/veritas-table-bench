import csv
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from tools.build_reference import write
from veritas.data import load_suite
from veritas.scoring import evaluate

ROOT = Path(__file__).resolve().parents[1] / "reference"
# Table A, p. 1. Independent cross-check using the other two columns per year.
# Ordered as in the Census table. Each tuple contains (apportionment, overseas).
CHECK = {
    2010: [(4802982, 23246), (721523, 11292), (6412700, 20683), (2926229, 10311),
           (37341989, 88033), (5044930, 15734), (3581628, 7531), (900877, 2943),
           (18900773, 99463), (9727566, 39913)],
    2020: [(5030053, 5774), (736081, 2690), (7158923, 7421), (3013756, 2232),
           (39576757, 38534), (5782171, 8457), (3608298, 2354), (990837, 889),
           (21570527, 32340), (10725274, 13366)],
}


class ReferenceTests(unittest.TestCase):
    def test_population_crosscheck(self):
        for year, checks in CHECK.items():
            path = ROOT / "documents" / f"residents-{year}.csv"
            with path.open(encoding="utf-8", newline="") as source:
                data = list(csv.DictReader(source))
            self.assertEqual([r["id"] for r in data], "AL AK AZ AR CA CO CT DE FL GA".split())
            self.assertEqual([int(r["value"]) for r in data], [a-b for a, b in checks])
            self.assertTrue(all(r["unit"] == "people" for r in data))

    def test_wrong_year_right_row(self):
        suite = load_suite(ROOT)
        counts = Counter(q["lang"] for q in suite.questions)
        self.assertEqual(counts, {"cs": 20, "en": 20})
        predictions = []
        for q, g in zip(suite.questions, suite.gold):
            year = q["doc"].split("-")[1]
            self.assertIn(year, q["question"])
            pred = {key: value for key, value in g.items() if key != "pair"}
            if g["status"] == "answer":
                other = suite.documents["residents-" + ("2010" if year == "2020" else "2020")]
                pred["value"] = next(r["value"] for r in other if r["id"] == g["citations"][0])
            predictions.append(pred)
        report = evaluate(suite.gold, predictions)
        self.assertEqual(sum(r["errors"] == ["wrong_value"] for r in report["results"]), 16)
        self.assertEqual(report["summary"]["pairs_passed"], 0)

    def test_repeatable(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(Path(tmp))
            for path in ROOT.glob("*.jsonl"):
                self.assertEqual(path.read_bytes(), (Path(tmp) / path.name).read_bytes())
