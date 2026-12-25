"""New registrations must fail closed on overlap, altered settings and packet mixups."""

from __future__ import annotations

from contextlib import redirect_stdout, redirect_stderr
from io import BytesIO, StringIO
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools import agreement, fresh_study as fresh, review_run
from veritas.datasets import create_suite
from veritas.protocol import Study, digest, encoded, suites
from veritas.study import example, example_system

ROOT = Path(__file__).resolve().parents[1]
TABLE = "id,label,value,unit\nXJ7,Dolní,42.2,kW\nTR9,Sever,42.2,kW\nHN2,Vinice,51.4,kW\n"


def build(root, text=TABLE):
    root.mkdir()
    table = root / "power.csv"
    table.write_bytes(text.encode())
    dest = root / "suite"
    dest.mkdir()
    create_suite(table, dest, "paired")
    return dest


def main(*args, expected=0):
    stream = StringIO()
    with redirect_stderr(stream), redirect_stdout(stream):
        try:
            code = fresh.main(list(map(str, args)))
        except SystemExit as exc:
            code = exc.code
    if code != expected:
        raise AssertionError((code, expected, stream.getvalue()))
    return stream.getvalue()


class FreshStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.suite = build(cls.root / "source")
        cls.study = Study.create(suites(str(cls.suite)))
        cls.lock = cls.root / "registration"
        cls.systems = [example_system(k) for k in ("id", "both")]
        cls.pin, cls.receipt = fresh.register(cls.suite, cls.systems, cls.lock)
        cls.runs = []
        for method in ("id", "both"):
            path = cls.root / method
            path.mkdir()
            example(cls.study.packet, method).write(path)
            cls.runs.append(path)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.out = self.tmp / "out"

    def test_only_the_one_reader_and_identical_questions_go_to_each_operator(self):
        self.assertEqual(self.pin, digest((self.lock / fresh.RECEIPT).read_bytes()))
        self.assertEqual(self.receipt["questions"], 18)
        screen = self.receipt["screening"]
        self.assertTrue(screen["human_review_required"])
        self.assertEqual(set(screen["known_requests_sha256"]), set(review_run.TASKS))
        self.assertEqual(set(screen["development_sha256"]), {"public-500", *fresh.COMPANIONS})
        self.assertEqual(len(screen["public_indexes"]), 5)
        packets = []
        for i, method in enumerate(("id", "both"), 1):
            folder = self.lock / f"reader-{i}"
            self.assertEqual({p.name for p in folder.iterdir()}, {"assignment.json", "Reader.zip"})
            raw = (folder / "assignment.json").read_bytes()
            self.assertEqual(digest(raw), self.receipt["assignment_sha256"][folder.name])
            assignment = json.loads(raw)
            self.assertEqual(assignment["system"]["parameters"], {"method": method})
            self.assertNotIn("date", assignment["system"])
            packets.append((folder / "Reader.zip").read_bytes())
            with ZipFile(BytesIO(packets[-1])) as z:
                self.assertEqual(sorted(z.namelist()), ["Reader/TASK.txt", "Reader/packet.json", "Reader/requests.jsonl"])
                for line in z.read("Reader/requests.jsonl").splitlines():
                    record = json.loads(line)
                    self.assertEqual(set(record), {"id", "prompt", "prompt_sha256"})
                    question = json.loads(record["prompt"].splitlines()[-1])["questions"][0]
                    self.assertEqual(set(question), {"doc", "lang", "question", "id"})
        self.assertEqual(*packets)

    def test_reconstruct_both_reviews_and_pair_movement(self):
        args = ["--suite", self.suite, "--registration", self.lock, "--sha256", self.pin]
        self.assertIn("0 submissions", main("check", *args))
        output = main("score", *args, "--run", self.runs[0], "--run", self.runs[1], "--out", self.out,
                      "--html", "--compare-checks")
        self.assertIn("CHECKS.md", output)
        sensitivity = json.loads((self.out / "criteria/checks.json").read_bytes())
        self.assertEqual(sensitivity["all"]["exact"]["first_minus_second"], -8)
        self.assertEqual(sensitivity["all"]["total"], 18)
        self.assertIn("10/18 exact", output)
        self.assertIn("18/18 exact", output)
        data = json.loads((self.out / "study.json").read_bytes())
        self.assertEqual(data["registration_sha256"], self.pin)
        self.assertEqual(data["plan"]["sha256"], self.receipt["plan_sha256"])
        self.assertEqual((self.out / fresh.RECEIPT).read_bytes(), (self.lock / fresh.RECEIPT).read_bytes())
        self.assertEqual(data["changes"][0]["resolved_unsupported"], 8)
        for i in (1, 2):
            c = json.loads((self.out / f"evidence/reader-{i}/evidence.json").read_bytes())
            self.assertEqual(c["counts"]["passed"], data["runs"][i-1]["counts"]["passed"])
        self.assertTrue((self.out / "review.html").is_file())
        self.assertTrue((self.out / "changes.json").is_file())
        self.assertTrue((self.out / "junit.xml").is_file())

    def test_check_paired_screen_against_registered_runs_before_scoring(self):
        screen = self.tmp / "screen"
        agreement.run(self.lock / "reader-1/Reader.zip", *self.runs, screen)
        args = ["score", "--suite", self.suite, "--registration", self.lock, "--sha256", self.pin,
                "--run", self.runs[0], "--run", self.runs[1], "--agreement-screen", screen, "--out", self.out]
        self.assertIn("AGREEMENT.md", main(*args))
        data = json.loads((self.out / "agreement/agreement.json").read_bytes())
        self.assertEqual(data["screen_sha256"], digest((screen / "screen.json").read_bytes()))
        self.assertEqual(data["counts"]["both_correct"], 10)
        (screen / "screen.json").write_bytes(b"{}")
        self.assertIn("original screen", main(*args[:-1], self.tmp / "bad", expected=2))
        self.assertFalse((self.tmp / "bad").exists())

    def test_beroun_replay_only_accepts_the_exact_previously_frozen_plan(self):
        self.assertEqual(len(review_run.TASKS), 12)
        with self.assertRaisesRegex(ValueError, "original inputs"):
            fresh.reconstruct_beroun(self.suite, self.systems, self.out)
        self.assertFalse(self.out.exists())
        with self.assertRaisesRegex(ValueError, "original inputs"):
            fresh.verify(self.suite, self.lock, fresh.BEROUN_RECEIPT)
        with self.assertRaisesRegex(ValueError, "archived registration"):
            fresh.reconstruct_beroun(fresh._extra("beroun-576"), self.systems, self.out)
        self.assertFalse(self.out.exists())
        for name in ("beroun-576", "placement-768"):
            with self.assertRaisesRegex(ValueError, name):
                fresh.register(fresh._extra(name), self.systems, self.out)
            self.assertFalse(self.out.exists())

    def test_names_registration_scope_is_bound_to_the_source_references_and_two_readers(self):
        suite = fresh._extra("names-240")
        for path in (self.suite, fresh._extra("beroun-576")):
            with self.assertRaisesRegex(ValueError, "original inputs"):
                fresh.reconstruct_names(path, self.systems, self.out)
            self.assertFalse(self.out.exists())
        with self.assertRaisesRegex(ValueError, "archived registration"):
            fresh.reconstruct_names(suite, self.systems, self.out)
        self.assertFalse(self.out.exists())
        copied = build(self.tmp / "copy", TABLE.replace("XJ7,Dolní", "542199,Olešná · CZ020C"))
        with self.assertRaisesRegex(ValueError, "names-240.*identity"):
            fresh.register(copied, self.systems, self.out)
        self.assertFalse(self.out.exists())

    def test_disallow_reusing_an_entire_study_or_one_identity_in_a_different_table(self):
        for name in fresh.COMPANIONS:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, name):
                fresh.register(fresh._extra(name), self.systems, self.out)
            self.assertFalse(self.out.exists())
        copied = build(self.tmp / "one-row", TABLE.replace("XJ7,Dolní", "CZ0411,Cheb"))
        with self.assertRaisesRegex(ValueError, "districts-576.*identity"):
            fresh.register(copied, self.systems, self.out)
        self.assertFalse(self.out.exists())
        with self.assertRaisesRegex(ValueError, "overlap"):
            fresh.register(ROOT / "challenge", self.systems, self.out)
        self.assertFalse(self.out.exists())

    def test_question_text_overlap_even_when_identifiers_differ(self):
        other, _ = review_run.companion_inputs("signal-48")
        q = other.collection["custom"].questions[0]["question"]
        data = suites(str(self.suite))
        data["custom"].questions[0]["question"] = "   " + q.upper() + "   "
        with self.assertRaisesRegex(ValueError, "signal-48.*question text"):
            fresh._screen(Study.create(data), [])

    def test_file_edits_and_extra_keys_are_rejected_before_output(self):
        folder = self.tmp / "altered"
        shutil.copytree(self.lock, folder)
        for key in ("registration.json", "plan.json", "PLAN.md", "reader-1/assignment.json",
                    "reader-1/Reader.zip", "reader-2/gold.jsonl"):
            path = folder / key
            raw = path.read_bytes() if path.exists() else None
            path.write_bytes((raw or b"") + b" ")
            with self.subTest(key=key), self.assertRaises(ValueError):
                fresh.verify(self.suite, folder, self.pin, submissions=self.runs, out=self.out)
            if raw is None:
                path.unlink()
            else:
                path.write_bytes(raw)
            self.assertFalse(self.out.exists())

    def test_swapped_assignments_remain_wrong_after_recalculating_the_receipt(self):
        folder = self.tmp / "swapped"
        shutil.copytree(self.lock, folder)
        doc = json.loads((folder / fresh.RECEIPT).read_bytes())
        for new, old in ((1, 2), (2, 1)):
            data = (self.lock / f"reader-{old}/assignment.json").read_bytes()
            (folder / f"reader-{new}/assignment.json").write_bytes(data)
            doc["assignment_sha256"][f"reader-{new}"] = digest(data)
        raw = encoded(doc) + b"\n"
        (folder / fresh.RECEIPT).write_bytes(raw)
        with self.assertRaisesRegex(ValueError, "order"):
            fresh.verify(self.suite, folder, digest(raw))

    def test_extra_development_inputs_must_match_at_review(self):
        dev = build(self.tmp / "extra", "id,label,value,unit\nS1,Spring,12,km\nS2,Ford,0,km\nS3,Bridge,1,km\n")
        pin, receipt = fresh.register(self.suite, self.systems, self.out, extra=[dev])
        self.assertNotEqual(self.pin, pin)
        self.assertEqual(receipt, fresh.verify(self.suite, self.out, pin, extra=[dev]))
        with self.assertRaisesRegex(ValueError, "plan differs"):
            fresh.verify(self.suite, self.out, pin)
        with self.assertRaisesRegex(ValueError, "overlap"):
            fresh.register(self.suite, self.systems, self.tmp / "refuse", extra=[self.suite])

    def test_unseen_declaration_never_disables_a_screen(self):
        systems = [dict(system, exposure="unseen") for system in self.systems]
        pin, receipt = fresh.register(self.suite, systems, self.out)
        self.assertEqual(receipt["exposure"], "unseen")
        self.assertTrue(receipt["screening"]["human_review_required"])
        self.assertNotEqual(pin, self.pin)
        with self.assertRaisesRegex(ValueError, "districts-576"):
            fresh.register(fresh._extra("districts-576"), systems, self.tmp / "bad")
        with self.assertRaisesRegex(ValueError, "exposure"):
            fresh.verify(self.suite, self.out, pin, submissions=self.runs)

    def test_no_partial_registrations_when_second_export_fails(self):
        issue = fresh.assign.issue
        def second(*args, **kwargs):
            if args[3] == 2:
                raise ValueError("later assignment failed")
            return issue(*args, **kwargs)
        with patch.object(fresh.assign, "issue", side_effect=second), self.assertRaisesRegex(ValueError, "later"):
            fresh.register(self.suite, self.systems, self.out)
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_practice_command_and_planning_from_metadata_match(self):
        run1 = main("plan", "--suite", self.suite, "--practice", "--out", self.out)
        self.assertIn(self.pin, run1)
        args = []
        for n, system in enumerate(self.systems):
            file = self.tmp / f"system{n}.json"
            file.write_bytes(encoded({k: v for k, v in system.items() if k != "date"}))
            args.extend(["--system", file])
        run2 = main("plan", "--suite", self.suite, *args, "--out", self.tmp / "spec")
        self.assertEqual(run1, run2)
        main("plan", "--suite", self.suite, "--practice", "--out", self.out, expected=2)

    def test_wrong_digest_number_order_and_destinations(self):
        for args in (self.runs[:1], self.runs[::-1]):
            with self.assertRaises(ValueError):
                fresh.verify(self.suite, self.lock, self.pin, submissions=args, out=self.out)
        with self.assertRaisesRegex(ValueError, "recorded digest"):
            fresh.verify(self.suite, self.lock, "f" * 64)
        with self.assertRaisesRegex(ValueError, "outside"):
            fresh.register(self.suite, self.systems, self.suite / "written")
        with self.assertRaisesRegex(ValueError, "separate"):
            fresh.verify(self.suite, self.lock, self.pin, submissions=self.runs, out=self.lock / "scores")
        with self.assertRaisesRegex(ValueError, "separate"):
            fresh.verify(self.suite, self.lock, self.pin, submissions=[self.suite / "incoming"])
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
