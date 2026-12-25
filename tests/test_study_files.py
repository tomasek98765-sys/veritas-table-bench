"""Collect actual rule outputs after interruption. Preserve imperfect attempts verbatim."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import file_reader
from veritas.cli import main
from veritas.protocol import Study, encoded, suites
from veritas.study import example
from veritas.study_files import inspect_workspace, split
from veritas.study_metrics import score
from veritas.submission import Submission, validate_system


class FileStudyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.study = Study.create(suites("challenge"))
        self.packet = self.study.packet
        self.rule = example(self.packet, "both")
        self.ids = list(self.rule.responses)
        self.source = self.root / "packet"
        self.source.mkdir()
        self.packet.write(self.source)
        self.work = self.root / "workspace"
        self.prompts = self.work / "prompts"
        self.replies = self.work / "replies"
        self.system = self.root / "system.json"
        self.system.write_bytes(encoded(self.rule.system))
        self.out = self.root / "submission"
        self.command("split", "--out", self.work)

    def command(self, action, *args, status=0):
        log = io.StringIO()
        with redirect_stdout(log), redirect_stderr(log), patch(
                "veritas.protocol.load_suite", side_effect=AssertionError("no access to gold")):
            result = main(["study", action, "--packet", str(self.source), *map(str, args)])
        self.assertEqual(result, status, log.getvalue())
        return log.getvalue()

    def progress(self, status=1):
        return json.loads(self.command("progress", "--workspace", self.work, "--json", status=status))

    def collect(self, status=0):
        return self.command("collect", "--workspace", self.work, "--system", self.system,
                            "--out", self.out, status=status)

    def reply(self, uid):
        with (self.replies / (uid + ".txt")).open("xb") as f:
            f.write(self.rule.responses[uid]["output"].encode())

    def test_interrupted_attempt_is_distinct_from_a_missing_request(self):
        self.assertEqual(self.progress()["missing"], self.ids)
        for request in self.packet.records:
            actual = (self.prompts / (request["id"] + ".txt")).read_bytes()
            self.assertEqual(actual, request["prompt"].encode("utf-8"))
            self.assertTrue(actual.endswith(b"\n"))
        for uid in self.ids[:7]:
            self.reply(uid)
        active = self.replies / (self.ids[7] + ".pending")
        active.touch()
        before = {p.name: p.read_bytes() for p in self.replies.iterdir()}
        info = self.progress()
        self.assertEqual(info["requests_sha256"], self.packet.sha256)
        self.assertEqual(info["recorded"], 7)
        self.assertEqual(info["pending"], self.ids[7:8])
        self.assertEqual(info["missing"], self.ids[8:])
        self.assertIn("12 missing and 1 pending", self.collect(status=2))
        self.assertFalse(self.out.exists())
        self.assertEqual({p.name: p.read_bytes() for p in self.replies.iterdir()}, before)
        # The pending attempt returns. No earlier attempt is repeated.
        active.write_bytes(self.rule.responses[self.ids[7]]["output"].encode("utf-8"))
        active.rename(active.with_suffix(".txt"))
        for uid in reversed(self.ids[8:]):
            self.reply(uid)
        self.assertEqual(self.progress(status=0)["recorded"], 20)
        self.collect()
        restored = Submission.load(self.packet, self.out)
        self.assertEqual(restored.bytes(), self.rule.bytes())
        self.assertEqual(restored.system, self.rule.system)
        self.assertEqual(score(self.study, [restored]), score(self.study, [self.rule]))

    def test_no_grades_or_raw_text_in_progress_and_no_loss_of_failed_attempts(self):
        states = ("timeout", "context_limit", "refusal", "transport_error")
        for uid, state in zip(self.ids, states):
            (self.replies / f"{uid}.{state}").touch()
        text = b"  \r\nPrivate reply\r\n" + "žádná odpověď\n".encode("utf-8")
        (self.replies / (self.ids[4] + ".txt")).write_bytes(text)
        (self.replies / (self.ids[5] + ".txt")).touch()
        for uid in self.ids[6:]:
            self.reply(uid)
        info = self.progress(status=0)
        self.assertEqual(info["outcomes"], {"response": 16, **{k: 1 for k in states}})
        self.assertNotIn("Private reply", json.dumps(info))
        self.assertNotIn("passed", info)
        self.collect()
        run = Submission.load(self.packet, self.out)
        self.assertEqual(run.responses[self.ids[4]]["output"].encode(), text)
        record, cases = score(self.study, [run])
        self.assertEqual(len(cases), 20)
        self.assertEqual(record["runs"][0]["failed_outputs"],
                         {"invalid_format": 1, "empty": 1, **{k: 1 for k in states}})

    def test_detects_edited_or_extra_prompts_before_collecting(self):
        p = self.prompts / (self.ids[0] + ".txt")
        original = p.read_bytes()
        p.write_bytes(original.removesuffix(b"\n"))
        self.assertIn("prompt differs", self.collect(status=2))
        p.write_bytes(original)
        (self.prompts / "key.txt").touch()
        self.assertIn("inventory", self.collect(status=2))
        self.assertFalse(self.out.exists())

    def test_ambiguous_outcome_and_unknown_or_nonempty_marker_fail(self):
        uid = self.ids[0]
        marker = self.replies / (uid + ".timeout")
        marker.write_bytes(b"x")
        self.assertIn("must be empty", self.collect(status=2))
        marker.write_bytes(b"")
        self.reply(uid)
        self.assertIn("more than one", self.collect(status=2))
        marker.unlink()
        for name in ("extra.txt", uid + ".json", uid.upper() + ".timeout", "answers.py"):
            with self.subTest(name=name):
                p = self.replies / name
                p.touch()
                self.assertIn("unexpected reply file", self.collect(status=2))
                p.unlink()
        self.assertFalse(self.out.exists())

    def test_rejects_wrong_file_types_links_and_nested_output(self):
        name = self.replies / (self.ids[0] + ".txt")
        name.mkdir()
        self.assertIn("regular file", self.collect(status=2))
        name.rmdir()
        self.command("collect", "--workspace", self.work, "--system", self.system, "--out",
                     self.replies / "nested", status=2)
        self.assertFalse((self.replies / "nested").exists())
        self.command("split", "--out", self.work, status=2)
        self.assertEqual(self.progress()["total"], 20)
        try:
            name.symlink_to(self.system)
        except (OSError, NotImplementedError):
            self.skipTest("requires local symlinks")
        self.assertIn("regular file", self.collect(status=2))
        self.assertFalse(self.out.exists())

    def test_response_byte_limit_includes_canonical_encoding(self):
        for uid in self.ids:
            self.reply(uid)
        length = len(self.rule.bytes())
        with patch("veritas.study_files.MAX_BYTES", length):
            self.assertEqual(inspect_workspace(self.packet, self.work).complete(),
                             list(self.rule.responses.values()))
        with patch("veritas.study_files.MAX_BYTES", length - 1):
            self.assertIn("size limit", self.collect(status=2))
        self.assertFalse(self.out.exists())

    def test_no_path_traversal_even_with_in_memory_records(self):
        self.packet.records[0]["id"] = "../../escape"
        folder = self.root / "test"
        folder.mkdir()
        with self.assertRaisesRegex(ValueError, "request ID"):
            split(self.packet, folder)
        self.assertFalse((self.root / "escape.txt").exists())

    def test_invalid_source_choices_and_system_placeholders(self):
        for opts in ({}, {"responses_path": self.system, "workspace": self.work}):
            with self.assertRaisesRegex(ValueError, "exactly one"):
                Submission.collect(self.packet, self.system, **opts)
        for key in ("provider", "model", "interface"):
            with self.assertRaisesRegex(ValueError, key):
                validate_system(dict(self.rule.system, **{key: "REPLACE " + key.upper()}))

    def test_file_reader_resumes_with_consistent_metadata_and_stops_on_crash(self):
        metadata = self.root / "rule.json"

        def read(limit=None):
            with patch("veritas.protocol.load_suite", side_effect=AssertionError("no access to gold")):
                return file_reader.read(self.source, self.work, metadata, limit)

        with self.assertRaisesRegex(ValueError, "positive"):
            read(0)
        self.assertEqual(read(9), 9)
        self.assertEqual(self.progress()["recorded"], 9)
        original = metadata.read_bytes()
        metadata.write_bytes(encoded(dict(self.rule.system, revision="older")))
        with self.assertRaisesRegex(ValueError, "version"):
            read()
        metadata.write_bytes(original)
        with patch.object(file_reader, "predict", side_effect=RuntimeError("interrupted")):
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                read()
        with self.assertRaisesRegex(ValueError, "pending"):
            read()
        info = self.progress()
        self.assertEqual(info["recorded"], 9)
        self.assertEqual(info["pending"], self.ids[9:10])
        self.assertEqual(info["missing"], self.ids[10:])
        marker = self.replies / (self.ids[9] + ".pending")
        marker.rename(marker.with_suffix(".transport_error"))
        self.assertEqual(read(), 10)
        self.assertEqual(read(), 0)
        self.assertEqual(metadata.read_bytes(), original)
        self.assertEqual(self.progress(status=0)["outcomes"]["transport_error"], 1)
        run = Submission.collect(self.packet, metadata, workspace=self.work)
        for uid in self.ids[:9] + self.ids[10:]:
            self.assertEqual(run.responses[uid], self.rule.responses[uid])

    def test_rule_cannot_overwrite_metadata_or_place_it_in_inputs(self):
        for path in (self.source / "meta", self.replies / "meta"):
            with self.assertRaisesRegex(ValueError, "outside"):
                file_reader.read(self.source, self.work, path, None)
            self.assertFalse(path.exists())
        with self.assertRaises(FileExistsError):
            file_reader.read(self.source, self.work, self.system, None)
        self.assertEqual(self.progress()["recorded"], 0)
