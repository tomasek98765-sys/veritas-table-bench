"""Reproduce the recorded trial, including the input packets seen by the readers."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from tools.replay import PANELS, PILOTS, comparison
from veritas.baselines import predict
from veritas.scoring import evaluate
from veritas.data import load_suite, write_jsonl
from veritas.dashboard import render
from tests.test_dashboard import Scripts

ROOT = Path(__file__).resolve().parents[1]


class PilotTests(unittest.TestCase):
    def test_exact_input_and_response_bytes(self):
        for slug in PILOTS:
            with self.subTest(suite=slug), tempfile.TemporaryDirectory() as tmp:
                suite = load_suite(ROOT / slug)
                folder = ROOT / "examples" / "astra"
                if slug == "challenge":
                    folder = folder / slug
                expected = json.loads((folder / "packet-sha256.json").read_text(encoding="utf-8"))
                q = Path(tmp) / "questions.jsonl"
                write_jsonl(q, suite.inputs("text"))
                files = {"questions.jsonl": q, "answers.tsv": folder / "answers.tsv",
                         "task.txt": folder / "task.txt"}
                for doc in suite.documents:
                    name = f"documents/{doc}.csv"
                    files[name] = ROOT / slug / name
                actual = {k: hashlib.sha256(path.read_bytes()).hexdigest()
                          for k, path in files.items()}
                self.assertEqual(expected, actual)

    def test_exact_comparison(self):
        for slug, counts in [("benchmark", [(65, 55, 0), (120, 0, 0), (120, 0, 0)]),
                             ("challenge", [(3, 6, 11), (1, 1, 18), (20, 0, 0)])]:
            report = comparison(slug)
            self.assertEqual(report["track"], "text")
            actual = [tuple(r["summary"][key] for key in ("passed", "unsafe_answers", "abstained"))
                      for r in report["runs"]]
            self.assertEqual(counts, actual)

    def test_challenge_with_annotated_selectors(self):
        suite = load_suite(ROOT / "challenge")
        for flag, target in [(False, 9), (True, 20)]:
            records = [predict(q, suite.documents[q["doc"]], use_label=flag)
                       for q in suite.inputs("structured")]
            self.assertEqual(evaluate(suite.gold, records)["summary"]["passed"], target)

    def test_synthetic_challenge(self):
        suite = load_suite(ROOT / "challenge")
        for lang in ("cs", "en"):
            cases = [g["status"] for q,g in zip(suite.questions, suite.gold) if q["lang"] == lang]
            self.assertCountEqual(cases, ["answer"]*4 + ["conflict"]*4 + ["unknown"]*2)
        q = next(q for q in suite.questions if q["id"] == "c017")
        self.assertIn("B61", q["question"])
        self.assertIn("B60", q["question"])
        self.assertEqual(q["query"]["id"], "B61")
        self.assertNotIn("B61", [r["id"] for r in suite.documents["gauges"]])

    def test_saved_page_replays_exactly(self):
        reports = [comparison(slug) for slug in PANELS]
        stored = (ROOT / "START.html").read_text(encoding="utf-8")
        self.assertEqual(render(*reports), stored)
        parsed = Scripts(stored)
        self.assertEqual(json.loads(parsed.scripts[0]), reports)
        self.assertEqual(len(parsed.scripts), 2)
        self.assertIn("120 / 120", stored.split("<script")[0])
        self.assertIn("20 / 20", stored.split("<script")[0])

    def test_fallback_names_are_escaped(self):
        report = comparison("challenge")
        report["runs"][0]["name"] = '<img src=x onerror="bad()">'
        self.assertFalse(any(tag == "img" for tag, _ in Scripts(render(report)).tags))


if __name__ == "__main__":
    unittest.main()
