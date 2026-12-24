"""End-to-end interrupted runs with no reference data in the reader workspace."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from veritas.cli import main
from veritas.data import read_jsonl, write_jsonl
from veritas.packets import Packet

ROOT = Path(__file__).resolve().parents[1]


def snapshot(folder):
    return {f.relative_to(folder).as_posix(): f.read_bytes()
            for f in folder.rglob("*") if f.is_file()}


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "česká zkouška"
        self.packet = self.root / "packet"
        self.old = self.root / "old"
        self.retry = self.root / "retry"
        self.new = self.root / "more"
        self.full = self.root / "full"
        self.merged = self.root / "merged"
        self.call("export", "--batch-size", 25, "--out", self.packet)

    def call(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(map(str, args)))
        self.assertEqual(code, status, out.getvalue() + err.getvalue())
        if status == 2:
            self.assertTrue(err.getvalue().startswith("veritas:"))
        else:
            self.assertEqual(err.getvalue(), "")
        return out.getvalue() + err.getvalue()

    def read(self, packet, output, *extra, status=0):
        return self.call("read", "--packet", packet, "--out", output, *extra, status=status)

    def prepare(self):
        self.read(self.packet, self.old, "--limit", 82)
        self.call("retry", "--packet", self.packet, "--answers", self.old, "--out", self.retry)

    def merge(self, status=0, output=None):
        return self.call("merge", "--packet", self.packet, "--answers", self.old,
                         "--retry-packet", self.retry, "--retry-answers", self.new,
                         "--out", output or self.merged, status=status)

    def test_interruption_restores_identical_output_without_key(self):
        with patch("veritas.cli.load_suite", side_effect=AssertionError("accessed the key")):
            self.read(self.packet, self.full)
            self.prepare()
            self.assertEqual(Packet.load(self.retry).total, 38)
            self.read(self.retry, self.new)
            before = snapshot(self.root)
            self.merge()
            self.assertEqual(snapshot(self.full), snapshot(self.merged))
            for path, data in before.items():
                self.assertEqual(data, (self.root / path).read_bytes())
        expected = self.root / "demo"
        self.call("demo", "--batch-size", 25, "--out", expected)
        self.assertEqual(snapshot(expected / "predictions-2"), snapshot(self.merged))
        for folder in (self.full, self.merged):
            self.call("score", "--track", "text", "--run", f"reader={folder}", "--junit",
                      "--breakdown", "lang", "--out", folder.with_suffix(".scored"))
        self.assertEqual(snapshot(self.full.with_suffix(".scored")),
                         snapshot(self.merged.with_suffix(".scored")))

    def test_retry_uses_only_needed_documents_and_questions(self):
        self.read(self.packet, self.old)
        last = self.old / "batch-00005.jsonl"
        missing, *rest = read_jsonl(last)
        write_jsonl(last, reversed(rest))
        question = read_jsonl(self.packet / "batches" / last.name)[0]
        self.assertEqual(missing["id"], question["id"])
        for path in ("gold.jsonl", "TASK.txt", "documents/private.csv", "batches/notes.txt"):
            (self.packet / path).write_text("PRIVATE", encoding="utf-8")
        self.call("retry", "--packet", self.packet, "--answers", self.old, "--out", self.retry)
        files = snapshot(self.retry)
        self.assertEqual(set(files), {"TASK.txt", f"documents/{question['doc']}.csv",
                                      "batches/batch-00001.jsonl"})
        self.assertEqual(json.loads(files["batches/batch-00001.jsonl"]), question)
        self.assertNotIn("query", question)
        self.assertNotIn(b"PRIVATE", b"".join(files.values()))
        self.read(self.retry, self.new)
        self.merge()
        self.assertEqual(read_jsonl(self.merged / last.name), [missing, *rest])

    def test_two_interruptions_restore_original_filenames(self):
        self.prepare()
        self.read(self.retry, self.new, "--limit", 7)
        stage = self.root / "stage"
        self.assertIn("89/120", self.merge(status=1, output=stage))
        info = self.call("progress", "--packet", self.packet, "--answers", stage,
                         "--json", status=1)
        self.assertEqual(json.loads(info)["received"], 89)
        rest, answers = self.root / "rest", self.root / "answers"
        self.call("retry", "--packet", self.packet, "--answers", stage, "--out", rest)
        self.read(rest, answers)
        self.call("merge", "--packet", self.packet, "--answers", stage, "--retry-packet",
                  rest, "--retry-answers", answers, "--out", self.merged)
        self.read(self.packet, self.full)
        self.assertEqual(snapshot(self.full), snapshot(self.merged))

    def test_missing_nonconsecutive_batches_and_preserved_wrong_answers(self):
        self.read(self.packet, self.full, "--method", "id")
        self.old.mkdir()
        for number in (1, 3, 5):
            name = f"batch-{number:05d}.jsonl"
            rows = read_jsonl(self.full / name)
            write_jsonl(self.old / name, reversed(rows))
        self.call("retry", "--packet", self.packet, "--answers", self.old, "--out", self.retry)
        self.read(self.retry, self.new, "--method", "id")
        self.merge()
        self.assertEqual(snapshot(self.merged), snapshot(self.full))
        self.assertIn("65/120", self.call("score", "--run", f"id={self.merged}", "--out",
                                          self.root / "result"))

    def test_empty_answers_and_complete_noop(self):
        self.old.mkdir()
        self.call("retry", "--packet", self.packet, "--answers", self.old, "--out", self.retry)
        self.assertEqual(snapshot(self.packet), snapshot(self.retry))
        self.read(self.retry, self.new)
        self.merge()
        unused = self.root / "unused"
        msg = self.call("retry", "--packet", self.packet, "--answers", self.merged, "--out", unused)
        self.assertIn("already", msg)
        self.assertFalse(unused.exists())
        self.read(self.packet, unused, "--limit", 0, status=2)
        self.assertFalse(unused.exists())

    def test_verify_export_catches_missing_tail_that_progress_cannot_see(self):
        self.call("check", "--packet", self.packet)
        self.call("check", "--packet", self.packet, "--batch-size", 25)
        self.call("check", "--packet", self.packet, "--batch-size", 26, status=2)
        self.read(self.packet, self.old, "--limit", 100)
        (self.packet / "batches/batch-00005.jsonl").unlink()
        self.assertIn("100/100", self.call("progress", "--packet", self.packet, "--answers", self.old))
        self.assertIn("expected 5 batches", self.call("check", "--packet", self.packet, status=2))

    def test_verify_export_rejects_extraneous_files_and_modified_inputs(self):
        for name in ("gold.jsonl", "documents/private.txt", "batches/private.txt"):
            path = self.packet / name
            path.write_bytes(b"PRIVATE")
            self.call("check", "--packet", self.packet, status=2)
            path.unlink()
        for path in (self.packet / "TASK.txt", next((self.packet / "documents").iterdir())):
            original = path.read_bytes()
            path.write_bytes(original + b"\n")
            self.call("check", "--packet", self.packet, status=2)
            path.write_bytes(original)
        path = self.packet / "batches/batch-00001.jsonl"
        write_jsonl(path, reversed(read_jsonl(path)))
        self.assertIn("order", self.call("check", "--packet", self.packet, status=2))

    def test_check_single_file_and_structured_track(self):
        out = self.root / "single"
        self.call("export", "--out", out, "--track", "structured")
        self.call("check", "--packet", out, status=2)
        self.call("check", "--packet", out, "--track", "structured")
        self.call("check", "--packet", out, "--suite", "all", status=2)
        self.call("check", "--batch-size", 50, status=2)
        rows = read_jsonl(out / "questions.jsonl")
        rows[0]["answer"] = "DANGER"
        write_jsonl(out / "questions.jsonl", rows)
        self.call("check", "--packet", out, "--track", "structured", status=2)

    def test_changed_question_order_or_document_refuses_merge(self):
        self.prepare()
        self.read(self.retry, self.new)
        first = self.retry / "batches" / "batch-00001.jsonl"
        rows = read_jsonl(first)
        for replacement in ([dict(rows[0], question="Changed?"), *rows[1:]], reversed(rows), rows[1:]):
            write_jsonl(first, replacement)
            self.assertIn("questions", self.merge(status=2))
            self.assertFalse(self.merged.exists())
        write_jsonl(first, rows)
        doc = next((self.retry / "documents").glob("*.csv"))
        doc.write_bytes(doc.read_bytes() + b"\n")
        self.assertIn("document contents", self.merge(status=2))
        self.assertFalse(self.merged.exists())

    def test_reject_stale_snapshot_misplaced_or_duplicate_replies(self):
        self.prepare()
        self.read(self.retry, self.new)
        old_file = self.old / "batch-00004.jsonl"
        old = read_jsonl(old_file)
        more = self.new / "batch-00001.jsonl"
        rows = read_jsonl(more)
        write_jsonl(old_file, old + rows[:1])
        self.assertIn("questions", self.merge(status=2))
        write_jsonl(old_file, old)
        wrong = read_jsonl(self.new / "batch-00002.jsonl")[0]
        for extra in (wrong, old[0], rows[0], {"id": "bad"}):
            write_jsonl(more, [*rows, extra])
            self.merge(status=2)
            self.assertFalse(self.merged.exists())

    def test_invalid_inputs_never_modify_source(self):
        self.prepare()
        before = snapshot(self.root)
        for output in (self.retry, self.old / "nested", self.packet / "batches" / "new"):
            self.call("retry", "--packet", self.packet, "--answers", self.old, "--out", output,
                      status=2)
        self.assertEqual(snapshot(self.root), before)
        self.assertFalse((self.old / "nested").exists())
        doc = next((self.retry / "documents").glob("*.csv"))
        other = doc.with_suffix(".pdf")
        other.write_bytes(b"ambiguous")
        self.read(self.retry, self.new, status=2)
        other.unlink()
        doc.unlink()
        self.read(self.retry, self.new, status=2)
        self.assertFalse(self.new.exists())

    def test_structured_packet_preserves_query_and_rule_output(self):
        packet, expected = self.root / "structured", self.root / "demo"
        args = ["--suite", "stress", "--track", "structured", "--batch-size", 37]
        self.call("export", *args, "--out", packet)
        self.call("demo", *args, "--out", expected)
        self.read(packet, self.old, "--limit", 4)
        self.call("retry", "--packet", packet, "--answers", self.old, "--out", self.retry)
        self.assertEqual(Packet.load(self.retry).track, "structured")
        self.read(self.retry, self.new)
        self.call("merge", "--packet", packet, "--answers", self.old, "--retry-packet",
                  self.retry, "--retry-answers", self.new, "--out", self.merged)
        self.assertEqual(snapshot(self.merged), snapshot(expected / "predictions-2"))

    @unittest.skipUnless(importlib.util.find_spec("pdfplumber"), "PDF extra required")
    def test_pdf_reader_uses_exported_evidence(self):
        packet = self.root / "pdf"
        self.call("export", "--source", "pdf", "--batch-size", 25, "--out", packet)
        self.read(packet, self.old, "--limit", 119)
        self.call("retry", "--packet", packet, "--answers", self.old, "--out", self.retry)
        self.assertEqual(Packet.load(self.retry).source, "pdf")
        self.read(self.retry, self.new)
        self.call("merge", "--packet", packet, "--answers", self.old, "--retry-packet",
                  self.retry, "--retry-answers", self.new, "--out", self.merged)
        self.read(self.packet, self.full)
        self.assertEqual(snapshot(self.merged), snapshot(self.full))
