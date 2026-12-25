"""Protect the published numbers and relative documentation links."""
from collections import Counter
from pathlib import Path
import re
import unittest

from tools.replay import PANELS, comparison

ROOT = Path(__file__).resolve().parents[1]


class DocumentationTests(unittest.TestCase):
    def test_tables_match_recorded_runs(self):
        results = (ROOT / "docs" / "results.md").read_text(encoding="utf-8")
        langs = Counter()
        pair_count = 0
        statuses = Counter()
        for suite in PANELS:
            report = comparison(suite)
            langs.update(c["lang"] for c in report["cases"])
            statuses.update(c["gold"]["status"] for c in report["cases"])
            pair_count += report["runs"][0]["summary"]["pair_total"]
            for row, name in zip(report["runs"], ("ID only", "ID and label", "Astra"), strict=True):
                s = row["summary"]
                expected = (f"| {report['title_en']} | {name} | {s['passed']}/{s['total']} | "
                            f"{s['pairs_passed']}/{s['pair_total']} | {s['unsafe_answers']} | "
                            f"{s['abstained']} |")
                self.assertIn(expected, results)
        self.assertEqual(langs, {"en": 230, "cs": 270})
        self.assertEqual(pair_count, 202)
        self.assertEqual(statuses, {"answer": 202, "conflict": 202, "unknown": 96})

    def test_local_links(self):
        for folder in ("", "docs", "challenge", "reference", "stress",
                       "experiments/districts", "experiments/signal48", "experiments/gguf",
                       "experiments/cells", "experiments/placement"):
            for md in (ROOT / folder).glob("*.md"):
                for link in re.findall(r"\[[^\]]+\]\(([^)]+)\)", md.read_text(encoding="utf-8")):
                    if link.startswith(("https://", "#")):
                        continue
                    target = (md.parent / link.split("#", 1)[0]).resolve()
                    with self.subTest(document=md.name, target=link):
                        self.assertTrue(target.is_relative_to(ROOT))
                        self.assertTrue(target.exists())


if __name__ == "__main__":
    unittest.main()
