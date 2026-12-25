"""Public packets cannot be presented as a new unseen test by omitting a study plan."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import csv
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import normalize
import unittest
from unittest.mock import patch

from tests.test_wordings import RepeatedFixture
from veritas.author import COLUMNS, create_authored
from tools import holdout
from veritas import study_plan
from veritas.cli import main
from veritas.protocol import Study, check_separation, digest, encoded, suites
from veritas.study import example
from veritas.study_metrics import score
from veritas.submission import Submission


class ExposureTests(RepeatedFixture, unittest.TestCase):
    def cli(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            actual = main(["study", *map(str, args)])
        self.assertEqual(actual, status, err.getvalue())
        if status == 2:
            if "--out" in args:
                self.assertFalse(Path(args[args.index("--out") + 1]).exists())
            return err.getvalue()
        return out.getvalue()

    def store(self, name, value):
        folder = self.root / name
        folder.mkdir()
        value.write(folder)
        return folder

    def test_unplanned_development_subset_fails_at_every_grading_entry_point(self):
        task = Study.create(suites("challenge"))
        rule = example(task.packet, "both")
        rule.system["exposure"] = "unseen"
        args = ["--suite", "challenge", "--run", self.store("reader", rule),
                "--packet", self.store("packet", task.packet)]
        for action, flags in [("check", []), ("score", ["--html", "--out", self.root / "result"]),
                              ("explain", ["--case", "c017", "--json"])]:
            with self.subTest(action=action):
                self.assertIn("overlap", self.cli(action, *args, *flags, status=2))
        with self.assertRaisesRegex(ValueError, "overlap"):
            score(task, [rule])

    def test_identity_alone_on_a_new_table_is_checked_without_a_plan(self):
        data = deepcopy(self.study.collection)
        table = data["custom"].documents["custom"]
        table[0].update(id="DP11-115", label="Jižní   Točna")
        altered = Study.create(data)
        run = example(altered.packet, "both")
        run.system["exposure"] = "unseen"
        with self.assertRaisesRegex(ValueError, "Depots row or query"):
            score(altered, [run])

    def test_decomposed_czech_labels_cannot_hide_a_published_identity(self):
        data = deepcopy(self.study.collection)
        row = data["custom"].documents["custom"][0]
        name = normalize("NFD", "Jižní točna")
        row.update(id="DP11-115", label=name)
        task = Study.create(data)
        self.assertNotEqual(name, "Jižní točna")
        self.assertIn(name, task.packet.records[0]["prompt"])
        run = example(task.packet, "both")
        run.system["exposure"] = "unseen"
        with self.assertRaisesRegex(ValueError, "Depots row or query"):
            score(task, [run])
        with self.assertRaisesRegex(ValueError, "Depots row or query"):
            study_plan.create(task, [run.system], [], None)
        self.assertIn(name, task.packet.records[0]["prompt"])

    def test_development_checks_compose_accents_but_keep_code_case(self):
        left = deepcopy(self.study.collection)
        right = deepcopy(self.study.collection)
        entry = left["custom"].questions[0]
        entry["question"] = "Které číslo?"
        entry["query"] = {"id": "Á2", "label": "Zelená"}
        other = right["custom"].questions[0]
        other["question"] = normalize("NFD", "KTERÉ   ČÍSLO?")
        other["query"] = {"id": "other", "label": "Elsewhere"}
        for data in (left, right):
            data["custom"].documents.clear()
            del data["custom"].questions[1:]
        with self.assertRaisesRegex(ValueError, "question text"):
            check_separation(left, right)
        other["question"] = "Different question"
        other["query"] = {"id": normalize("NFD", "Á2"), "label": normalize("NFD", "ZELENÁ")}
        with self.assertRaisesRegex(ValueError, "row or query identity"):
            check_separation(left, right)
        other["query"]["id"] = "á2"
        check_separation(left, right)

    def test_public_wording_with_new_annotations_and_new_rows_is_not_unseen(self):
        # The annotation stops at "Depot" even though the original question says "Depot II".
        folder = self.root / "reuse"
        folder.mkdir()
        with (self.root / "altered.csv").open("w", newline="", encoding="utf8") as stream:
            writer = csv.writer(stream)
            writer.writerow(COLUMNS)
            writer.writerow([1, "cs", "Jaká hodnota je uvedena pro kód {id} a název „{label} II“?",
                             "DP02-117", "High Depot", "", ""])
        rows = [{"id": "ABC1", "label": "Nepoužitá", "unit": "m", "value": "3"},
                {"id": "ABC2", "label": "Jiná", "unit": "m", "value": "6"}]
        create_authored(folder, {"custom": rows}, self.root / "altered.csv")
        study = Study.create(suites(str(folder)))
        run = example(study.packet, "both")
        run.system["exposure"] = "unseen"
        with self.assertRaisesRegex(ValueError, "Depots question text"):
            study_plan.create(study, [run.system], [], None)
        with self.assertRaisesRegex(ValueError, "Depots question text"):
            score(study, [run])
        run.system["exposure"] = "public"
        self.assertEqual(len(score(study, [run])[1]), 1)

    def test_every_known_wording_is_covered_and_an_altered_index_is_rejected(self):
        known = study_plan.depot_questions()
        self.assertEqual(len(known), 5184)
        self.assertIn("jaká hodnota je uvedena pro kód dp02-117 a název „high depot ii“?", known)
        self.run.system["exposure"] = "unseen"
        with patch.object(study_plan, "DEPOTS_QUESTIONS", "0" * 64):
            with self.assertRaisesRegex(ValueError, "different archived Depots questions"):
                score(self.study, [self.run])

    def test_distinct_unseen_runs_get_the_same_checks_with_or_without_a_plan(self):
        self.run.system["exposure"] = "unseen"
        system = self.root / "system.json"
        system.write_bytes(encoded(self.run.system))
        packet = self.store("packet", self.study.packet)
        path = self.root / "planned"
        args = ["--suite", self.source, "--packet", packet]
        self.cli("plan", *args, "--system", system, "--out", path)
        plan = json.loads((path / "plan.json").read_bytes())
        args.extend(["--run", self.store("local", self.run)])
        self.assertIn("no known overlap", self.cli("check", *args).lower())
        self.cli("score", *args, "--out", self.root / "no-plan")
        self.cli("score", *args, "--plan", path / "plan.json", "--out", self.root / "matched")
        standalone = json.loads((self.root / "no-plan/study.json").read_bytes())
        locked = json.loads((self.root / "matched/study.json").read_bytes())
        self.assertEqual(locked.pop("plan")["sha256"], digest((path / "plan.json").read_bytes()))
        self.assertEqual(locked, standalone)
        self.assertEqual(locked["checked_development_sha256"], plan["checked_development_sha256"])
        check = locked["exposure_check"]
        self.assertEqual(check["status"], "no_known_overlap")
        self.assertEqual(check["checked_depots_index_sha256"], study_plan.DEPOTS_INDEX)
        self.assertEqual(check["checked_depots_questions_sha256"], study_plan.DEPOTS_QUESTIONS)
        self.assertEqual(plan["checked_depots_questions_sha256"], study_plan.DEPOTS_QUESTIONS)
        self.assertTrue(check["requires_human_review"])
        result = json.loads(self.cli("explain", *args, "--request", next(iter(self.study.ids.values())), "--json"))
        self.assertEqual(result["exposure_check"], check)

    def test_ordinary_public_and_unknown_runs_keep_their_existing_metadata(self):
        for exposure in ("public", "trained", "unknown"):
            self.run.system["exposure"] = exposure
            report, details = score(self.study, [self.run])
            self.assertNotIn("exposure_check", report)
            self.assertEqual(len(details), 6)


class ArchivedExposureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.archive = Path(__file__).resolve().parents[1] / "examples/study/depots"
        seed = (cls.archive / "SEED.txt").read_text().strip()
        holdout.generate(cls.root / "draw", seed)
        cls.study = holdout.audit(cls.root / "draw/suite")
        cls.runs = [Submission.load(cls.study.packet, cls.archive / name) for name in ("bayes", "tree")]

    def test_original_is_identified_as_a_replay_including_single_reader_reviews(self):
        for runs in (self.runs, self.runs[1:], self.runs[::-1]):
            result, _ = score(self.study, runs)
            receipt = result["exposure_check"]
            self.assertEqual(receipt["status"], "archived_replay")
            self.assertTrue(receipt["requires_human_review"])
            self.assertEqual(receipt["run_sha256"], [
                digest(encoded(run.manifest(run.bytes())) + b"\n") for run in runs
            ])
        out = self.root / "verified"
        args = ["--suite", self.root / "draw/suite", "--run", self.archive / "bayes"]
        text = io.StringIO()
        with redirect_stdout(text):
            self.assertEqual(main(["study", "score", *map(str, args), "--html", "--out", str(out)]), 0)
        for output in [text.getvalue(), (out / "SUMMARY.md").read_text(encoding="utf8"),
                       (out / "review.html").read_text(encoding="utf8")]:
            self.assertIn("Historical replay", output)
        with redirect_stdout(text):
            self.assertEqual(main(["study", "explain", *map(str, args), "--language", "cs"]), 0)
        self.assertIn("Historické", text.getvalue())

    def test_changed_declaration_answers_or_hidden_key_cannot_inherit_the_archive_status(self):
        changed = deepcopy(self.runs[0])
        changed.system["date"] = "2026-01-02"
        with self.assertRaisesRegex(ValueError, "already public"):
            score(self.study, [self.runs[1], changed])
        changed = deepcopy(self.runs[0])
        next(iter(changed.responses.values()))["output"] += " "
        with self.assertRaisesRegex(ValueError, "already public"):
            score(self.study, [changed])
        modified = deepcopy(self.study.collection)
        modified["custom"].questions[0]["query"]["label"] += " changed"
        altered = Study.create(modified)
        self.assertEqual(self.study.packet.sha256, altered.packet.sha256)
        with self.assertRaisesRegex(ValueError, "already public"):
            score(altered, self.runs)
        with self.assertRaisesRegex(ValueError, "already public"):
            study_plan.create(self.study, [self.runs[0].system], [], None)
