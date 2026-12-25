"""Public reviews use trusted tasks, preserve failures and flag exact replications."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import review_run
from veritas.protocol import Study, digest, suites
from veritas.study import example
from veritas.submission import Submission


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = Study.create(suites("all"))
        cls.rule = example(cls.study.packet, "id")

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.submission = self.root / "input"
        self.submission.mkdir()
        self.out = self.root / "review"

    def check(self):
        return review_run.review("public-500", self.submission, self.out)

    def test_receipt_is_reproducible_and_matches_the_files(self):
        self.rule.write(self.submission)
        receipt = self.check()
        self.assertEqual(receipt, json.loads((self.out / "review.json").read_bytes()))
        self.assertEqual(receipt["matches"], ["id"])
        self.assertTrue(receipt["requires_human_review"])
        self.assertEqual(receipt["passed"], 162)
        self.assertEqual(receipt["total"], 500)
        for field, name in (("run_sha256", "run.json"), ("responses_sha256", "responses.jsonl")):
            self.assertEqual(receipt[field], digest((self.submission / name).read_bytes()))
        for name in ("study.json", "cases.jsonl", "SUMMARY.md"):
            self.assertEqual(receipt["files"][name], digest((self.out / name).read_bytes()))
        again = review_run.review("public-500", self.submission, self.root / "again")
        self.assertEqual(receipt, again)
        with self.assertRaisesRegex(ValueError, "exists"):
            self.check()

    def test_different_task_unseen_and_damaged_reference_are_rejected(self):
        study = Study.create(suites("challenge"))
        example(study.packet, "both").write(self.submission)
        with self.assertRaisesRegex(ValueError, "different packet"):
            self.check()
        with patch.object(review_run, "PUBLIC_REFERENCES", "0" * 64):
            with self.assertRaisesRegex(ValueError, "registered task"):
                self.check()
        public = deepcopy(self.rule)
        public.system["exposure"] = "unseen"
        public.write(self.submission)
        with self.assertRaisesRegex(ValueError, "public"):
            self.check()
        self.assertFalse(self.out.exists())

    def test_no_models_or_contributed_programs_needed_for_depot_replication(self):
        with TemporaryDirectory() as tmp:
            study, _, _ = review_run._trusted_task("depots-864", Path(tmp))
        replay = Submission.load(study.packet, review_run.ARCHIVE / "bayes")
        # Re-submit those saved bytes as a public replication for this test.
        replay.system["exposure"] = "public"
        replay.write(self.submission)
        with patch("subprocess.run", side_effect=AssertionError("no external programs")):
            reviewed = review_run.review("depots-864", self.submission, self.out)
        self.assertEqual((reviewed["total"], reviewed["passed"], reviewed["matches"]),
                         (864, 574, ["bayes"]))
        self.assertEqual(reviewed["references_sha256"], study.references_sha256)
        details = json.loads((self.out / "study.json").read_bytes())
        self.assertEqual(details["checked_development_sha256"], [self.study.references_sha256])
        self.assertEqual(details["runs"][0]["counts"]["unsupported_number"], 48)

    def test_wording_review_checks_both_questions_and_groups_from_data_alone(self):
        archive = review_run.wording.RECORD / "tree"
        with patch("subprocess.run", side_effect=AssertionError("no external programs")):
            receipt = review_run.review("wordings-5184", archive, self.out)
        self.assertEqual(receipt["matches"], ["tree"])
        self.assertEqual(receipt["flags"], ["matching_archived_or_example_output"])
        self.assertEqual((receipt["total"], receipt["passed"]), (5184, 3209))
        self.assertEqual((receipt["requests_sha256"], receipt["references_sha256"]),
                         (review_run.WORDING_REQUESTS, review_run.WORDING_REFERENCES))
        self.assertEqual(set(receipt["files"]), {"wordings.json", "WORDINGS.md",
                                                 "study.json", "cases.jsonl", "SUMMARY.md"})
        for name, sha in receipt["files"].items():
            self.assertEqual(digest((self.out / name).read_bytes()), sha)
        groups = receipt["wordings"]
        self.assertEqual((groups["all_passed"], groups["groups"]), (0, 864))
        self.assertEqual((groups["any_unsupported"], groups["non_answer"]), (142, 576))
        self.assertEqual(groups["passed"], receipt["passed"])
        data = json.loads((self.out / "wordings.json").read_bytes())
        self.assertEqual(data["runs"][0]["counts"], groups)
        self.assertEqual(data["sizes"], [{"size": 6, "groups": 864}])

    def test_wording_review_requires_the_registered_packet_even_if_an_archive_is_changed(self):
        with patch.object(review_run, "WORDING_REFERENCES", "0" * 64):
            with self.assertRaisesRegex(ValueError, "registered task"):
                review_run.review("wordings-5184", review_run.wording.RECORD / "bayes", self.out)
        self.assertFalse(self.out.exists())

    def test_incomplete_disclosures_and_invalid_reply_count_without_reprinting_raw_text(self):
        run = deepcopy(self.rule)
        run.system.update(exposure="unknown", revision=None, parameters={"method": None})
        first = next(iter(run.responses.values()))
        first["output"] = "unusable private text in a test fixture"
        run.write(self.submission)
        logs = io.StringIO()
        argv = ["review_run", "--task", "public-500", "--submission", str(self.submission),
                "--out", str(self.out), "--fail-on-invalid"]
        with redirect_stdout(logs), redirect_stderr(logs), patch.object(sys, "argv", argv):
            self.assertEqual(review_run.main(), 1)
        self.assertNotIn(first["output"], logs.getvalue())
        for path in self.out.iterdir():
            self.assertNotIn(first["output"].encode(), path.read_bytes())
        receipt = json.loads((self.out / "review.json").read_bytes())
        self.assertEqual((receipt["invalid"], receipt["total"]), (1, 500))
        self.assertEqual(receipt["matches"], [])
        self.assertEqual(receipt["flags"], ["unknown_exposure", "unknown_revision",
                                            "unknown_parameters", "unusable_attempts"])

    def test_rejects_extra_files_nested_output_and_computed_grades(self):
        self.rule.write(self.submission)
        with self.assertRaisesRegex(ValueError, "outside"):
            review_run.review("public-500", self.submission, self.submission / "review")
        for name in ("review.json", "grade.py", "packet.json", "SUMMARY.md"):
            with self.subTest(name=name):
                extra = self.submission / name
                extra.write_bytes(b"untrusted")
                with self.assertRaisesRegex(ValueError, "inventory"):
                    self.check()
                extra.unlink()
        self.assertFalse(self.out.exists())

    def test_trained_receipt_always_signals_development_only(self):
        test = deepcopy(self.rule)
        test.system["exposure"] = "trained"
        test.write(self.submission)
        self.assertIn("development_only", self.check()["flags"])
        self.assertIn("Development results", (self.out / "SUMMARY.md").read_text(encoding="utf-8"))
