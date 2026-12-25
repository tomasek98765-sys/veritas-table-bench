"""Regenerate and review Tables-576, including declarations and tamper checks."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import audit_tables, registered_tables, reproduce_tables, review_run
from veritas.protocol import digest
from veritas.submission import Submission


class RegisteredTableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.result = reproduce_tables.reproduce(cls.root / "replay", rerun=True)
        cls.source = cls.root / "replay" / "rerun"
        cls.study, _ = registered_tables.prepare(cls.root / "trusted")

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.out = self.work / "review"

    def test_compare_originals_and_public_replications(self):
        scores = [(r["counts"]["all_six"], r["counts"]["passed"], r["counts"]["unsupported"])
                  for r in self.result["runs"]]
        self.assertEqual(scores, [(24, 350, 2), (24, 264, 0)])
        self.assertEqual(self.result["comparisons"][0],
                         dict(baseline=1, candidate=2, both=24, neither=72, baseline_only=0, candidate_only=0))
        self.assertEqual(self.result["original_plan_sha256"], registered_tables.PLAN)
        for name in ("bayes", "tree"):
            redo = Submission.load(self.study.packet, self.source / name)
            first = Submission.load(self.study.packet, registered_tables.ARCHIVE / name)
            self.assertEqual(first.system["exposure"], "unseen")
            self.assertEqual(redo.system["exposure"], "public")
            self.assertEqual(first.bytes(), redo.bytes())
        folder = self.root / "replay"
        standard = json.loads((folder / "study.json").read_bytes())
        self.assertEqual(standard["exposure_check"]["archive"], "tables-576")
        self.assertNotIn("plan", standard)
        self.assertEqual(standard["original_plan_sha256"], registered_tables.PLAN)
        self.assertIn("Historical replay of Tables-576", (folder / "SUMMARY.md").read_text(encoding="utf-8"))
        self.assertIn("Historické opakování Tables-576", (folder / "review.html").read_text(encoding="utf-8"))
        with (registered_tables.ARCHIVE / "CASES.sha256").open() as source:
            self.assertEqual(digest((folder / "cases.jsonl").read_bytes()), source.read().split()[0])

    def test_data_only_review_recomputes_each_group_and_matches_original_bytes(self):
        with patch("subprocess.run", side_effect=AssertionError("never execute a contribution")), \
                patch.object(registered_tables, "ARCHIVE", self.root / "replay" / "draw"):
            receipt = review_run.review("tables-576", self.source / "bayes", self.out, html=True)
        self.assertEqual(receipt["matches"], ["bayes"])
        self.assertEqual(receipt["tables"], self.result["runs"][0]["counts"])
        self.assertEqual(receipt["complete_families"], 6)
        self.assertEqual(len(receipt["files"]), 6)
        for name, fingerprint in receipt["files"].items():
            self.assertEqual(digest((self.out / name).read_bytes()), fingerprint)
        self.assertEqual(receipt["flags"], ["matching_archived_or_example_output"])
        self.assertTrue(receipt["requires_human_review"])
        self.assertNotIn(b"href=", (self.out / "review.html").read_bytes())

    def test_no_new_unseen_contribution_or_wrong_task(self):
        with self.assertRaisesRegex(ValueError, "public"):
            review_run.review("tables-576", registered_tables.ARCHIVE / "bayes", self.out)
        with self.assertRaisesRegex(ValueError, "different packet"):
            review_run.review("tables-576", registered_tables.ARCHIVE.parent / "depots/tree", self.out)
        self.assertFalse(self.out.exists())

    def test_refuse_altered_task_and_opaque_output_without_publishing(self):
        with patch.object(registered_tables, "INDEX", "0"*64), self.assertRaisesRegex(ValueError, "groups"):
            review_run.review("tables-576", self.source / "bayes", self.out)
        with patch.dict(reproduce_tables.RECORDS, {"PLAN.sha256": "f"*64}), self.assertRaisesRegex(ValueError, "PLAN"):
            reproduce_tables.reproduce(self.out)
        self.assertFalse(self.out.exists())

    def test_archive_only_audit_matches_every_extracted_event(self):
        summary = audit_tables.audit()
        self.assertEqual(summary["paired"], self.result["comparisons"][0])
        for actual, stored in zip(summary["readers"], self.result["runs"], strict=True):
            self.assertEqual(actual["counts"], stored["counts"])
            self.assertEqual(actual["first_failure"], stored["first_failure"])
            self.assertEqual(actual["first_unsupported"], stored["first_unsupported"])
        examples = {row["source"]["id"]: row for row in summary["examples"]}
        self.assertEqual(len(examples), 2)
        unsafe = examples["q-3d76e5ec9964c8aab889d0ee"]
        self.assertEqual(unsafe["source"]["expected"], "unknown")
        self.assertNotIn("Nová cesta", [row["label"] for row in unsafe["source"]["rows"]])
        self.assertEqual(unsafe["reply"]["citations"], ["MV39-116"])
        self.assertEqual((unsafe["reply"]["value"], unsafe["reply"]["unit"]), ("60.41", "m³"))

    def test_review_counts_invalid_reply_while_preserving_the_full_denominator(self):
        run = deepcopy(Submission.load(self.study.packet, self.source / "tree"))
        plain = next(g for g in self.result["groups"] if g["template"] == "plain")
        run.responses[plain["requests"]["updated"]].update(output="invalid-test-output")
        submission = self.work / "contribution"
        submission.mkdir()
        run.write(submission)
        receipt = review_run.review("tables-576", submission, self.out, html=True)
        self.assertEqual((receipt["passed"], receipt["total"], receipt["invalid"]), (263, 576, 1))
        self.assertEqual((receipt["tables"]["all_six"], receipt["tables"]["groups"]), (23, 96))
        self.assertEqual(receipt["matches"], [])
        self.assertEqual(receipt["flags"], ["unusable_attempts"])
        for path in self.out.iterdir():
            self.assertNotIn(b"invalid-test-output", path.read_bytes())
