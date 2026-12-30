"""Regenerate and review Tables-576, including declarations and tamper checks."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools.ci_suite import needs_inference
from tools import audit_tables, registered_tables, reproduce_tables, review_run, table_trial
from veritas import study_plan
from veritas.protocol import digest
from veritas.submission import Submission


class RegisteredTableTests(unittest.TestCase):
    archive_only = False

    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.result = reproduce_tables.reproduce(cls.root / "replay", rerun=not cls.archive_only)
        cls.source = cls.root / "replay" / "rerun"
        cls.study, _ = registered_tables.prepare(cls.root / "trusted")

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.out = self.work / "review"

    @needs_inference
    def test_public_example_plan_reproduces_every_verdict_in_declared_order(self):
        study, groups = table_trial.load(self.root / "replay" / "draw")
        names = ("bayes", "tree")
        systems = [study_plan.system_file(registered_tables.ARCHIVE.parent / f"public-{name}.json")
                   for name in names]
        self.assertTrue(all(s["exposure"] == "public" and "date" not in s for s in systems))
        saved = table_trial.plan(study, groups, systems, self.work / "plan")
        self.assertNotEqual(saved, registered_tables.PLAN)
        path = self.work / "plan/tables-plan.json"
        runs = [Submission.load(study.packet, self.source / name) for name in names]
        with self.assertRaisesRegex(ValueError, "order"):
            table_trial.compare(study, groups, runs[::-1], path, saved, self.out)
        self.assertFalse(self.out.exists())
        table_trial.compare(study, groups, runs, path, saved, self.out)
        for name in ("TABLES.md", "cases.jsonl"):
            self.assertEqual((self.out / name).read_bytes(), (self.root / "replay" / name).read_bytes())

    def test_both_guides_quote_original_failures_and_the_recomputed_count_table(self):
        data = audit_tables.audit(registered_tables.ARCHIVE)
        rows = data["readers"]
        expected = []
        for field, total in (("all_six", 96), ("passed", 576), ("values_both", 96),
                             ("split_both", 96), ("missing_both", 96), ("unsupported", 384)):
            expected.append([f"{r['counts'][field]}/{total}" for r in rows])
        expected.append([f"{r['complete_families']}/24" for r in rows])
        docs = registered_tables.ARCHIVE.parents[2] / "docs"
        for guide in ("tables.md", "tables.cs.md"):
            with self.subTest(guide=guide):
                text = (docs / guide).read_text(encoding="utf-8")
                for item in data["examples"]:
                    self.assertIn(item["source"]["id"], text)
                results = [[c.replace("**", "").strip() for c in line.split("|")[2:4]]
                           for line in text.splitlines() if line.startswith("|") and line.count("|") == 4
                           and "/" in line]
                self.assertEqual(results, expected)
                if guide == "tables.md":
                    self.assertIn(data["requests_sha256"], text)
                    self.assertIn(registered_tables.PLAN, text)
                    example = next(e["source"] for e in data["examples"] if e["event"] == "first_unsupported")
                    self.assertIn(example["question"], text)

    @needs_inference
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

    @needs_inference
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

    @needs_inference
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

    @needs_inference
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
