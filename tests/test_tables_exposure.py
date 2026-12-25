"""The first table trial is now public. Only its exact originals count as historical."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from tools.table_changes import draw
from veritas import study_plan
from veritas.protocol import Study, overlap_identity, overlap_text
from veritas.study_metrics import markdown, score
from veritas.submission import Submission

RECORD = Path(__file__).resolve().parents[1] / "examples/study/tables"


class PublicTableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        seed = (RECORD / "seed.txt").read_text().strip()
        cls.study, _ = draw(Path(temp.name) / "draw", seed)
        cls.runs = [Submission.load(cls.study.packet, RECORD / name) for name in ("bayes", "tree")]

    def test_every_question_and_cell_identity_is_registered(self):
        suite = self.study.collection["custom"]
        known = study_plan._table_evidence("tables.csv", study_plan.TABLES_ROWS)
        actual = [row for rows in suite.documents.values() for row in rows]
        self.assertEqual(set(map(overlap_identity, known)), set(map(overlap_identity, actual)))
        outside = study_plan._table_evidence("questions.csv", study_plan.TABLES_QUESTIONS)
        expected = {overlap_text(q["question"]) for q in suite.questions}
        self.assertEqual(expected, {overlap_text(q["question"]) for q in outside})
        self.assertEqual((len(actual), len(set(map(overlap_identity, known))), len(expected)), (1152, 312, 96))

    def test_unmodified_record_and_single_reader_are_marked_as_archive(self):
        for readers in (self.runs, self.runs[:1], self.runs[-1:]):
            report, _ = score(self.study, readers)
            receipt = report["exposure_check"]
            self.assertEqual(receipt["archive"], "tables-576")
            self.assertEqual(receipt["status"], "archived_replay")
            self.assertTrue(receipt["requires_human_review"])
            self.assertEqual(receipt["checked_depots_index_sha256"], study_plan.DEPOTS_INDEX)
            self.assertIn("Historical replay of Tables-576", markdown(report))
            self.assertIn("Historické opakování Tables-576", study_plan.exposure_notes(receipt)[1])

    def test_new_plan_and_edited_manifest_cannot_inherit_first_run_status(self):
        plan = json.loads((RECORD / "tables-plan.json").read_bytes())
        with self.assertRaisesRegex(ValueError, "Tables-576 packet is already public"):
            study_plan.create(self.study, plan["systems"], [], None)
        changed = deepcopy(self.runs[0])
        changed.system["date"] = "2025-01-01"
        with self.assertRaisesRegex(ValueError, "already public"):
            score(self.study, [changed])
        changed = deepcopy(self.runs[1])
        next(iter(changed.responses.values()))["output"] += " "
        with self.assertRaisesRegex(ValueError, "already public"):
            score(self.study, [self.runs[0], changed])
        hidden = deepcopy(self.study.collection)
        hidden["custom"].gold[0]["pair"] = "modified"
        with self.assertRaisesRegex(ValueError, "already public"):
            score(Study.create(hidden), self.runs)

    def test_partial_reuse_and_modified_evidence_are_detected(self):
        subset = deepcopy(self.study.collection)
        subset["custom"].questions = subset["custom"].questions[:2]
        subset["custom"].gold = subset["custom"].gold[:2]
        subset_study = Study.create(subset)
        with self.assertRaisesRegex(ValueError, "Tables-576 row or query"):
            study_plan.create(subset_study, [self.runs[0].system], [], None)
        with patch.object(study_plan, "TABLES_ROWS", "a"*64), self.assertRaisesRegex(ValueError, "tables.csv"):
            study_plan.create(subset_study, [self.runs[0].system], [], None)
        with patch.object(study_plan, "TABLES_QUESTIONS", "a"*64), self.assertRaisesRegex(ValueError, "questions.csv"):
            study_plan.create(subset_study, [self.runs[0].system], [], None)

    def test_question_still_blocked_after_relabelling_all_selectors(self):
        source = deepcopy(self.study.collection)
        suite = source["custom"]
        for rows in suite.documents.values():
            for r in rows:
                r["id"] = "new-" + r["id"]
        for q in suite.questions:
            q["query"]["id"] = "new-" + q["query"]["id"]
        with self.assertRaisesRegex(ValueError, "Tables-576 question text"):
            study_plan.create(Study.create(source), [self.runs[0].system], [], None)
