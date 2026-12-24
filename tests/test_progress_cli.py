"""Verify reply coverage from an exported packet without scoring the replies."""

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from veritas.cli import main
from veritas.data import read_jsonl, write_jsonl

ROOT = Path(__file__).resolve().parents[1]


class ProgressCLITests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.packet = self.root / "export"
        self.replies = self.root / "reader replies"
        self.replies.mkdir()
        self.cli("export", "--suite", "benchmark", "--batch-size", 25, "--out", self.packet)
        self.answers = read_jsonl(ROOT / "examples" / "astra" / "predictions.jsonl")
        self.files = [self.replies / f"batch-{i:05d}.jsonl" for i in range(1, 6)]

    def cli(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(map(str, args)))
        self.assertEqual(code, status, out.getvalue() + err.getvalue())
        if status == 2:
            self.assertTrue(err.getvalue().strip())
            self.assertEqual(out.getvalue(), "")
        else:
            self.assertEqual(err.getvalue(), "")
        return out.getvalue()

    def progress(self, status, *, packet=None, plain=False):
        flags = [] if plain else ["--json"]
        output = self.cli("progress", "--packet", packet or self.packet,
                          "--answers", self.replies, *flags, status=status)
        return output if plain or status == 2 else json.loads(output)

    def write_all(self):
        for i, path in enumerate(self.files):
            write_jsonl(path, reversed(self.answers[25 * i:25 * (i + 1)]))

    def test_empty_directory_lists_every_batch_and_id(self):
        pending = []
        for i, path in enumerate(self.files):
            ids = [row["id"] for row in self.answers[25 * i:25 * (i + 1)]]
            pending.append({"file": path.name, "missing_ids": ids})
        self.assertEqual(self.progress(1), {
            "total": 120, "received": 0, "total_batches": 5, "complete_batches": 0,
            "pending": pending,
        })
        self.assertIn("120", self.progress(1, plain=True))

    def test_missing_and_partial_files_can_arrive_out_of_order(self):
        write_jsonl(self.files[4], self.answers[100:])
        write_jsonl(self.files[3], reversed(self.answers[76:99]))
        write_jsonl(self.files[1], self.answers[25:50])
        self.assertEqual(self.progress(1), {
            "total": 120, "received": 68, "total_batches": 5, "complete_batches": 2,
            "pending": [
                {"file": "batch-00001.jsonl", "missing_ids": [f"v{i:03d}" for i in range(1, 26)]},
                {"file": "batch-00003.jsonl", "missing_ids": [f"v{i:03d}" for i in range(51, 76)]},
                {"file": "batch-00004.jsonl", "missing_ids": ["v076", "v100"]},
            ],
        })

    def test_packet_batches_alone_define_ids_and_order(self):
        packet = self.root / "standalone"
        batches = packet / "batches"
        batches.mkdir(parents=True)
        name = self.files[0].name
        questions = read_jsonl(self.packet / "batches" / name)
        ids = ["Z9", "B7", "A2"]
        write_jsonl(batches / name, [dict(q, id=uid) for q, uid in zip(questions, ids)])
        write_jsonl(self.files[0], [dict(self.answers[0], id="B7")])
        self.assertEqual(self.progress(1, packet=packet), {
            "total": 3, "received": 1, "total_batches": 1, "complete_batches": 0,
            "pending": [{"file": name, "missing_ids": ["Z9", "A2"]}],
        })

    def test_complete_even_with_wrong_value_and_abstention(self):
        self.answers[0].update(value="123456789", unit="PRIVATE_UNIT", citations=["PRIVATE_ROW"])
        self.answers[1].update(status="abstain", value=None, unit=None, citations=[])
        self.write_all()
        self.assertEqual(self.progress(0), {
            "total": 120, "received": 120, "total_batches": 5, "complete_batches": 5,
            "pending": [],
        })
        plain = self.progress(0, plain=True)
        self.assertIn("120", plain)
        self.assertNotIn("PRIVATE", plain)
        self.assertNotIn("123456789", plain)

    def test_swapped_ids_rejected_even_when_all_ids_are_present(self):
        self.answers[0], self.answers[100] = self.answers[100], self.answers[0]
        self.write_all()
        self.progress(2)

    def test_structured_packet_is_valid_but_mixed_tracks_are_not(self):
        packet = self.root / "structured"
        self.cli("export", "--track", "structured", "--batch-size", 25, "--out", packet)
        self.write_all()
        self.assertEqual(self.progress(0, packet=packet)["complete_batches"], 5)
        batch = packet / "batches" / self.files[1].name
        questions = read_jsonl(batch)
        del questions[0]["query"]
        write_jsonl(batch, questions)
        self.progress(2, packet=packet)

    def test_invalid_predictions_and_duplicate_ids_rejected(self):
        valid = self.answers[0]
        for problem, records in (
            ("empty file", []),
            ("unknown id", [dict(valid, id="unknown")]),
            ("duplicate", [valid, valid]),
            ("missing fields", [{"id": valid["id"]}]),
            ("extra field", [dict(valid, notes="extra")]),
            ("numeric value", [dict(valid, value=490)]),
            ("invalid status", [dict(valid, status="invalid")]),
            ("duplicate citations", [dict(valid, citations=["A12", "A12"])]),
            ("invalid abstention", [dict(valid, status="abstain")]),
        ):
            with self.subTest(problem=problem):
                write_jsonl(self.files[0], records)
                self.progress(2)
        self.files[0].write_text('{"id":', encoding="utf-8")
        self.progress(2)

    def test_unknown_reply_files_are_invalid(self):
        for name in ("batch-00006.jsonl", "other.jsonl"):
            with self.subTest(name=name):
                path = self.replies / name
                write_jsonl(path, self.answers[:1])
                self.progress(2)
                path.unlink()

    def test_unbatched_packet_is_invalid(self):
        packet = self.root / "single"
        self.cli("export", "--suite", "benchmark", "--out", packet)
        self.progress(2, packet=packet)
