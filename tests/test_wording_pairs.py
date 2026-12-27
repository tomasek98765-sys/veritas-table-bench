"""Verify the complete retrospective comparison, including the paired citation example."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from tools.world import recording, wording_pairs
from veritas.protocol import digest

ROOT = Path(__file__).resolve().parents[1]
COUNTS = {
    # Both pass, direct only, exclusion only, both fail, citation-only, invalid.
    "qwen": (6, 0, 1, 17, 3, 0),
    "smol": (0, 2, 0, 22, 4, 24),
    "small": (0, 0, 0, 24, 3, 38),
    "large": (1, 1, 0, 22, 8, 12),
}


class WordingPairs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = recording.build()
        cls.results = wording_pairs.analyse(cls.archive)

    def test_complete_recount_with_no_new_attempts(self):
        results = self.results
        self.assertEqual(results["generated_replies"], 0)
        self.assertEqual(results["analysis"], "retrospective")
        pairs = results["pairs"]
        self.assertEqual(len(pairs), 24)
        self.assertCountEqual([cid for pair in pairs for cid in pair["cases"]], recording.CASES)
        self.assertEqual(set(results["readers"]), set(COUNTS))
        for key, counts in COUNTS.items():
            entry = results["readers"][key]
            table = entry["pairs"]
            self.assertEqual(entry["lookups"], 16)
            self.assertEqual(tuple(table[k] for k in ("both", "direct_only", "excluded_only", "neither"))
                             + (entry["citation_only"], entry["invalid"]), counts)
            self.assertEqual(sum(table.values()), 24)
            for verdict in wording_pairs.VERDICTS:
                self.assertEqual(table[verdict], sum(p["outcomes"][key] == verdict for p in pairs))
            expected = "| " + entry["model"] + " | " + " | ".join(map(str, counts)) + " |"
            for filename in ("wording-pairs.md", "wording-pairs.cs.md"):
                self.assertIn(expected, (ROOT / "docs" / filename).read_text(encoding="utf-8"))

    def test_equal_number_opposite_directions_on_same_two_prompts(self):
        pair, = (x for x in self.results["pairs"] if x["cases"] == ["s40", "s28"])
        self.assertEqual(pair["outcomes"]["qwen"], "excluded_only")
        self.assertEqual(pair["outcomes"]["smol"], "direct_only")
        for cid, line, qwen, smol in (("s40", 29, ["SVI-544"], ["SVI-371"]), ("s28", 24, ["SVI-371"], [])):
            case = self.archive["cases"][cid]
            self.assertEqual(case["item"]["gold"]["citations"], ["SVI-371"])
            self.assertEqual(case["tied"], ["SVI-371", "SVI-544"])
            for key, ids in (("qwen", qwen), ("smol", smol)):
                reply = case["replies"][key]
                self.assertEqual(reply["line"], line)
                raw = json.loads(reply["output"])
                self.assertEqual((raw["value"], raw["unit"], raw["citations"]), ("732.77", "lx", ids))

    def test_never_pair_different_questions_sources_or_keys(self):
        for what in ("extra", "removed", "query", "citation", "prompt", "table", "verdict"):
            with self.subTest(what=what):
                data = deepcopy(self.archive)
                sample = data["cases"]["s28"]
                if what == "extra":
                    data["cases"]["s49"] = sample
                elif what == "removed":
                    del data["cases"]["s40"]
                elif what == "query":
                    sample["item"]["query"]["id"] = "SVI-544"
                elif what == "citation":
                    sample["item"]["gold"]["citations"] = ["SVI-544"]
                elif what == "prompt":
                    sample["request"]["prompt"] += "\n"
                elif what == "table":
                    req = sample["request"]
                    req["prompt"] = req["prompt"].replace("732.77", "123.45")
                    req["prompt_sha256"] = digest(req["prompt"].encode())
                elif what == "verdict":
                    sample["replies"]["qwen"]["passed"] = False
                with self.assertRaises(ValueError):
                    wording_pairs.analyse(data)
