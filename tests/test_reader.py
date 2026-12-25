"""Verify exactly what reaches a Python reader, including interruption and recovery."""

from copy import deepcopy
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from examples import reader as demo
from veritas import reader
from veritas.protocol import OUTCOMES, Study, digest, suites
from veritas.reader import NoReply, PendingAttempt, finish_pending, inspect_run, run_reader
from veritas.study import example
from veritas.study_metrics import score
from veritas.submission import Submission, parse_reply


class PythonReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = Study.create(suites("challenge"))
        cls.packet = cls.study.packet
        cls.rows = cls.packet.records
        cls.prompts = [r["prompt"] for r in cls.rows]
        cls.source = example(cls.packet, "both")

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.task = self.root / "Příklady pro čtečku.zip"
        self.packet.write_zip(self.task)
        self.work = self.root / "Můj čtenář"
        self.system = deepcopy(self.source.system)
        self.seen = []

    def respond(self, text):
        self.seen.append(text)
        return demo.respond(text)

    def collect(self, callback=None, **kwargs):
        return run_reader(self.task, self.work, self.respond if callback is None else callback,
                          system=self.system, **kwargs)

    def inspect(self):
        return inspect_run(self.task, self.work, system=self.system)

    def test_partial_resume_and_completed_run_roundtrip(self):
        first = self.collect(limit=3, expected_sha256=self.packet.sha256)
        self.assertEqual((first.added, first.recorded, first.total), (3, 3, 20))
        self.assertIsNone(first.submission)
        self.assertIsNone(first.pending)
        self.assertFalse((self.work / "submission").exists())
        self.assertEqual(self.seen, self.prompts[:3])
        self.assertTrue(all(text.endswith("\n") for text in self.seen))
        self.assertEqual(self.inspect().recorded, 3)
        self.assertEqual(self.inspect().added, 0)
        done = self.collect(resume=True)
        self.assertEqual((done.added, done.recorded), (17, 20))
        self.assertEqual(done.submission, self.work / "submission")
        self.assertEqual(self.seen, self.prompts)
        self.assertEqual(set(f.name for f in done.submission.iterdir()), {"responses.jsonl", "run.json"})
        self.assertEqual((done.submission / "responses.jsonl").read_bytes(), self.source.bytes())
        self.assertEqual(Submission.load(self.packet, done.submission).system, self.system)
        self.assertEqual(self.collect(resume=True).added, 0)
        self.assertEqual(self.seen, self.prompts)
        self.assertEqual(self.inspect().submission, done.submission)

    def test_neither_reference_files_nor_paths_are_given_to_the_reader(self):
        folder = self.root / "reader"
        folder.mkdir()
        self.packet.write(folder)
        self.task = folder
        with patch("veritas.protocol.load_suite", side_effect=AssertionError("references read")), \
                patch("veritas.study_metrics.score", side_effect=AssertionError("graded")):
            done = self.collect()
        self.assertEqual(self.seen, self.prompts)
        self.assertTrue(all(type(x) is str for x in self.seen))
        self.assertEqual(done.requests_sha256, digest((folder / "requests.jsonl").read_bytes()))
        self.assertEqual((self.work / "TASK.txt").read_bytes(), self.packet.instructions())

    def test_whitespace_and_malformed_output_preserved(self):
        samples = ["  {invalid}\r\n", "", "\r\n", "```json\n{}\n```", "Příliš žluťoučký\n\u2028\t", "timeout"]
        raw = (samples * 4)[:20]
        iterator = iter(raw)
        result = self.collect(lambda prompt: next(iterator))
        run = Submission.load(self.packet, result.submission)
        self.assertEqual([row["output"] for row in run.responses.values()], raw)
        self.assertTrue(all(row["outcome"] == "response" for row in run.responses.values()))
        report, _ = score(self.study, [run])
        self.assertEqual(report["runs"][0]["counts"]["invalid"], 20)

    def test_no_reply_variants_keep_every_denominator(self):
        self.assertEqual({missing.value for missing in NoReply}, set(OUTCOMES) - {"response"})
        results = list(NoReply) * 5
        iterator = iter(results)
        result = self.collect(lambda prompt: next(iterator))
        run = Submission.load(self.packet, result.submission)
        for row, item in zip(run.responses.values(), results, strict=True):
            self.assertEqual((row["outcome"], row["output"]), (item.value, None))
            self.assertEqual(parse_reply(row), (None, item.value))
        c = score(self.study, [run])[0]["runs"][0]["counts"]
        self.assertEqual((c["invalid"], c["abstained"], c["total"]), (20, 0, 20))

    def test_exception_after_a_call_never_becomes_a_retry_or_inferred_failure(self):
        def crash(text):
            value = self.respond(text)
            if len(self.seen) == 7:
                raise TimeoutError("test service details")
            return value

        with self.assertRaises(TimeoutError):
            self.collect(crash)
        uid = self.rows[6]["id"]
        progress = self.inspect()
        self.assertEqual((progress.pending, progress.recorded), (uid, 6))
        with self.assertRaises(PendingAttempt) as ctx:
            self.collect(resume=True)
        self.assertEqual(ctx.exception.request_id, uid)
        self.assertEqual(self.seen, self.prompts[:7])
        with self.assertRaisesRegex(ValueError, "no matching"):
            finish_pending(self.task, self.work, self.rows[7]["id"], NoReply.TIMEOUT, system=self.system)
        self.assertEqual(self.inspect(), progress)
        verified = self.source.responses[uid]["output"]
        recovery = finish_pending(self.task, self.work, uid, verified, system=self.system)
        self.assertEqual((recovery.added, recovery.recorded, recovery.pending), (1, 7, None))
        with self.assertRaisesRegex(ValueError, "no matching"):
            finish_pending(self.task, self.work, uid, NoReply.TIMEOUT, system=self.system)
        done = self.collect(resume=True)
        self.assertEqual(self.seen, self.prompts)
        self.assertEqual((done.submission / "responses.jsonl").read_bytes(), self.source.bytes())
        for file in self.work.rglob("*"):
            if file.is_file():
                self.assertNotIn(b"test service details", file.read_bytes())

    def test_keyboard_interrupt_on_final_call_and_explicit_no_reply(self):
        self.collect(limit=19)
        with self.assertRaises(KeyboardInterrupt):
            self.collect(lambda text: (_ for _ in ()).throw(KeyboardInterrupt()), resume=True)
        last = self.rows[-1]["id"]
        self.assertEqual(self.inspect().pending, last)
        final = finish_pending(self.task, self.work, last, NoReply.TRANSPORT_ERROR, system=self.system,
                               expected_sha256=self.packet.sha256)
        run = Submission.load(self.packet, final.submission)
        self.assertEqual(run.responses[last]["outcome"], "transport_error")
        self.assertIsNone(final.pending)
        self.assertEqual(self.collect(resume=True).added, 0)

    def test_callback_returning_an_object_cannot_be_autocorrected(self):
        with self.assertRaisesRegex(TypeError, "NoReply"):
            self.collect(lambda text: json.loads(self.respond(text)))
        self.assertEqual(self.seen, self.prompts[:1])
        self.assertIsNotNone(self.inspect().pending)
        with self.assertRaises(PendingAttempt):
            self.collect(resume=True)
        self.assertEqual(self.seen, self.prompts[:1])

    def test_resume_is_explicit_and_never_starts_a_missing_run(self):
        with self.assertRaises(ValueError):
            self.collect(resume=True)
        self.assertFalse(self.work.exists())
        self.collect(limit=1)
        with self.assertRaisesRegex(ValueError, "resume=True"):
            self.collect()
        self.assertEqual(self.seen, self.prompts[:1])

    def test_refuses_invalid_parameters_before_writing_or_attempting(self):
        async def asynchronous(_):
            return "text"
        for args in (dict(limit=0), dict(limit=-1), dict(limit=True), dict(limit=1.5), dict(resume=1),
                     dict(callback=asynchronous), dict(callback=0), dict(expected_sha256="0"*64)):
            with self.subTest(args=args), self.assertRaises((TypeError, ValueError)):
                self.collect(**args)
            self.assertFalse(self.work.exists())
        self.assertEqual(self.seen, [])

    def test_no_credential_field_or_forged_conditions(self):
        for change in ({"parameters": {"api_key": "test"}}, {"conditions": {"attempts": 2}}):
            self.system = dict(self.source.system, **change)
            with self.assertRaises(ValueError):
                self.collect()
            self.assertFalse(self.work.exists())
        self.assertEqual(self.seen, [])

    def test_replaced_packet_or_model_configuration_blocks_further_calls(self):
        self.collect(limit=2)
        supplied = self.system
        for field, value in (("revision", "changed"), ("parameters", {"method": "id"}),
                             ("exposure", "unknown"), ("date", "2001-01-01")):
            self.system = dict(supplied, **{field: value})
            with self.assertRaisesRegex(ValueError, "settings differ"):
                self.collect(resume=True)
        self.system = supplied
        self.task = self.root / "another.zip"
        Study.create(suites("reference")).packet.write_zip(self.task)
        with self.assertRaisesRegex(ValueError, "task or settings differ"):
            self.collect(resume=True)
        self.assertEqual(self.seen, self.prompts[:2])

    def test_cannot_start_inside_a_packet_folder(self):
        folder = self.root / "input"
        folder.mkdir()
        self.packet.write(folder)
        self.task = folder
        self.work = folder / "output"
        with self.assertRaisesRegex(ValueError, "outside"):
            self.collect()
        self.assertEqual(self.seen, [])

    def test_rejects_changed_content_gaps_and_missing_tail_before_next_invocation(self):
        self.collect(limit=4)
        original = self.work
        uid, second, _, last = [row["id"] for row in self.rows[:4]]
        for index, changes in enumerate((
                {"session.json": b"{}"}, {"latest": b"-"}, {"TASK.txt": b""},
                {"attempts/" + uid + ".reply": b"modified"}, {"attempts/" + second + ".start": b"replaced"},
                {"attempts/" + second + ".reply": None}, {"attempts/extra": b"not expected"},
                {"attempts/" + last + ".start": None, "attempts/" + last + ".reply": None},
                {"attempts/" + last + ".reply": None}, {"unexpected": b"extra"})):
            self.work = self.root / f"copy-{index}"
            shutil.copytree(original, self.work)
            for name, data in changes.items():
                path = self.work / name
                if data is None:
                    path.unlink()
                else:
                    path.write_bytes(data)
            with self.subTest(changed=changes), self.assertRaises(ValueError):
                self.collect(resume=True)
            self.assertFalse((self.work / "submission").exists())
        self.assertEqual(self.seen, self.prompts[:4])

    def test_symlink_in_a_saved_run_is_refused(self):
        self.collect(limit=2)
        folder = self.work / "attempts"
        link = folder / (self.rows[0]["id"] + ".reply")
        other = link.rename(self.root / "copy")
        try:
            link.symlink_to(other)
        except OSError:
            self.skipTest("platform does not allow symbolic links")
        with self.assertRaisesRegex(ValueError, "regular file"):
            self.collect(resume=True)
        self.assertEqual(self.seen, self.prompts[:2])

    def test_completed_submission_checked_on_every_open_and_never_overwritten(self):
        folder = self.collect().submission
        blob = (folder / "run.json").read_bytes()
        (folder / "run.json").write_bytes(blob + b" ")
        with self.assertRaises(ValueError):
            self.collect(resume=True)
        with self.assertRaises(ValueError):
            self.inspect()
        self.assertEqual(self.seen, self.prompts)
        self.assertEqual((folder / "run.json").read_bytes(), blob + b" ")

    def test_restart_after_an_export_interruption_never_calls_a_reader_again(self):
        with patch.object(Submission, "write", side_effect=OSError("out of space")):
            with self.assertRaises(OSError):
                self.collect()
        progress = self.inspect()
        self.assertEqual(progress.recorded, 20)
        self.assertIsNone(progress.submission)
        done = self.collect(resume=True)
        self.assertEqual(done.added, 0)
        self.assertEqual(self.seen, self.prompts)
        self.assertEqual((done.submission / "responses.jsonl").read_bytes(), self.source.bytes())

    def test_reentrant_worker_sees_the_first_call_pending(self):
        def second_worker(prompt):
            with self.assertRaises(PendingAttempt):
                self.collect(resume=True)
            return self.respond(prompt)
        self.collect(second_worker, limit=3)
        self.assertEqual(self.seen, self.prompts[:3])
        self.assertEqual(self.inspect().recorded, 3)

    def test_start_marker_durable_before_call_and_malformed_result_cannot_reach_submission(self):
        def interrupted(prompt):
            uid = self.rows[0]["id"]
            self.assertEqual(self.inspect().pending, uid)
            path = self.work / "attempts" / (uid + ".reply")
            path.write_bytes(b"partial")
            return self.respond(prompt)
        with self.assertRaises(FileExistsError):
            self.collect(interrupted)
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.collect(resume=True)
        self.assertEqual(len(self.seen), 1)
        self.assertFalse((self.work / "submission").exists())

    def test_oversized_reply_never_becomes_an_automatic_retry(self):
        with patch.object(reader, "MAX_BYTES", 1024):
            with self.assertRaisesRegex(ValueError, "size limit"):
                self.collect(lambda text: "x" * 1500)
        with self.assertRaises(PendingAttempt):
            self.collect(resume=True)
        self.assertEqual(self.seen, [])
        self.assertEqual(self.inspect().pending, self.rows[0]["id"])

    def test_demo_runs_across_two_invocations(self):
        output = io.StringIO()
        args = ["examples.reader", "--packet", str(self.task), "--work", str(self.work),
                "--requests-sha256", self.packet.sha256]
        with patch.object(sys, "argv", args + ["--limit", "7"]), redirect_stdout(output):
            demo.main()
        self.assertIn("7/20 recorded", output.getvalue())
        with patch.object(sys, "argv", args), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            demo.main()
        with patch.object(sys, "argv", args + ["--resume"]), redirect_stdout(output):
            demo.main()
        self.assertIn("13 new attempts", output.getvalue())
        self.assertEqual((self.work / "submission/responses.jsonl").read_bytes(), self.source.bytes())
