"""Post-hoc sensitivity probes never rewrite the registered study."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from experiments.edits import prefix, study as s


class EditedDistricts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs, cls.answers = s.sources()
        cls.raw = (s.SAVED / "probes.jsonl").read_bytes()

    def test_pinned_recount_and_controls(self):
        found = s.run()
        self.assertTrue(found["post_hoc"])
        self.assertEqual(found["probes_sha256"], s.PROBES)
        for reader, expected in (("window", (23, 15, 10)), ("gru", (36, 8, 4))):
            totals = found["readers"][reader]
            for field in ("cases", "unchanged_citations", "unchanged_controls", "singles_agree", "matched_year_agrees"):
                self.assertEqual(totals[field], 48, (reader, field))
            tab = totals["by_citation"]
            self.assertEqual((tab["target"]["target"], tab["excluded"]["target"], tab["excluded"]["excluded"]), expected)

    def test_only_declared_cells_can_change(self):
        for case, _, prompt in self.pairs:
            prefix, raw, tail = prompt.rsplit("\n", 2)
            self.assertEqual(s.alter(prompt, {}), prompt)
            for name, updates in s.edits(case).items():
                actual = s.alter(prompt, updates)
                before = json.loads(raw)
                for row in before["rows"]:
                    if row["id"] in updates:
                        row["value"] = updates[row["id"]]
                self.assertEqual(actual, "\n".join((prefix, s.canon(before).decode(), tail)), name)
        with self.assertRaises(ValueError):
            s.alter(prompt, {"not-a-row": s.LOW})
        copy = deepcopy(case)
        copy["rows"][0]["value"] = s.LOW
        with self.assertRaises(ValueError):
            s.edits(copy)

    def test_constant_number_and_partial_match_do_not_establish_tracking(self):
        forward, back = (s.LOW, s.HIGH), (s.HIGH, s.LOW)
        for pair in ((s.HIGH, s.HIGH), (s.LOW, s.LOW), (None, s.HIGH), ("43.2", s.LOW)):
            self.assertEqual(s.follows(pair, forward, back), "neither")

    def test_order_changes_missing_outputs_and_stale_hashes_do_not_survive(self):
        lines = self.raw.splitlines(keepends=True)
        for raw in (b"".join(lines[:-1]), self.raw + lines[-1], lines[1] + self.raw,
                    self.raw.replace(b'"prompt_sha256":"', b'"prompt_sha256":"0', 1)):
            with self.assertRaises(ValueError):
                s.analyze(raw, self.pairs, self.answers)

    def test_interventions_have_separate_verified_counts(self):
        for kind, data in prefix.run().items():
            self.assertEqual((data["cases"], data["same_prefix_and_scores"]), (48, 48))
            self.assertEqual((data["followed_excluded"], data["switched_to_target"]),
                             (10, 6) if kind == "window" else (4, 2))
            self.assertEqual(data["stayed_on_target"], data["followed_target"])
        damaged = prefix.TRACE.read_bytes().replace(b'"forced_id":"', b'"forced_id":"other-', 1)
        with self.assertRaises(ValueError):
            prefix.recount(damaged)

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                s.run(Path(root))
