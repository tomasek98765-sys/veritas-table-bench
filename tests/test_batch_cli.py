"""Export an offline packet in batches and score the returned JSONL files."""

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from veritas.cli import main
from veritas.data import load_suite, read_jsonl, write_jsonl

ROOT = Path(__file__).resolve().parents[1]
ASTRA = ROOT / "examples" / "astra" / "predictions.jsonl"


class BatchCLITests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, command, *args, track="text", status=0):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            try:
                result = main([command, "--suite", "benchmark", "--track", track, *map(str, args)])
            except SystemExit as exc:  # argparse rejects malformed options before main returns.
                result = exc.code
        self.assertEqual(result, status, output.getvalue())

    def test_export_preserves_order_and_shares_one_copy_of_each_table(self):
        suite = load_suite(ROOT / "benchmark")
        for track, size in (("text", 25), ("structured", 40), ("text", 1), ("text", 121)):
            with self.subTest(track=track, size=size):
                packet = self.root / str(size)
                self.cli("export", "--batch-size", size, "--out", packet, track=track)
                records = suite.inputs(track)
                expected = {"TASK.txt"}
                for slug in suite.documents:
                    name = f"documents/{slug}.csv"
                    expected.add(name)
                    self.assertEqual((packet / name).read_bytes(), (suite.root / name).read_bytes())
                for number, start in enumerate(range(0, len(records), size), 1):
                    name = f"batches/batch-{number:05d}.jsonl"
                    expected.add(name)
                    self.assertEqual(read_jsonl(packet / name), records[start:start + size])
                actual = {f.relative_to(packet).as_posix() for f in packet.rglob("*") if f.is_file()}
                self.assertEqual(actual, expected)
                guide = (packet / "TASK.txt").read_text(encoding="utf-8")
                self.assertIn("batches/", guide)
                self.assertNotIn("questions.jsonl", guide)

    def test_batch_size_must_be_a_positive_integer(self):
        for command in ("export", "demo"):
            for size in ("0", "-1", "2.5", "many"):
                with self.subTest(command=command, size=size):
                    target = self.root / size
                    self.cli(command, "--batch-size", size, "--out", target, status=2)
                    self.assertFalse(target.exists())

    def test_returned_batches_match_single_file_outputs_byte_for_byte(self):
        packet, replies = self.root / "input", self.root / "reader replies"
        self.cli("export", "--batch-size", 25, "--out", packet)
        replies.mkdir()
        answers = {row["id"]: row for row in read_jsonl(ASTRA)}
        # Readers can finish out of order and return lines in a different order.
        for batch in sorted((packet / "batches").iterdir(), reverse=True):
            questions = read_jsonl(batch)
            write_jsonl(replies / batch.name, (answers[q["id"]] for q in reversed(questions)))

        single, combined = self.root / "single", self.root / "combined"
        for source, target in ((ASTRA, single), (replies, combined)):
            self.cli("score", "--run", f"reader={source}", "--out", target,
                     "--breakdown", "lang", "--junit", "--fail-on-errors")
        files = {"report.json", "report.html", "predictions-1.jsonl", "breakdown.json", "junit.xml"}
        self.assertEqual({f.name for f in combined.iterdir()}, files)
        for name in files:
            self.assertEqual((single / name).read_bytes(), (combined / name).read_bytes(), name)

    def test_demo_outputs_can_be_scored_as_two_batch_directories(self):
        demo, out = self.root / "demo", self.root / "rescored"
        self.cli("demo", "--batch-size", 25, "--out", demo)
        for number in (1, 2):
            name = f"predictions-{number}"
            batches = sorted((demo / name).iterdir())
            self.assertEqual(len(batches), 5)
            self.assertEqual(b"".join(batch.read_bytes() for batch in batches),
                             (demo / f"{name}.jsonl").read_bytes())
        self.cli("score", "--run", f"id={demo / 'predictions-1'}",
                 "--run", f"both={demo / 'predictions-2'}", "--out", out)
        report = json.loads((out / "report.json").read_text(encoding="utf-8"))
        self.assertEqual([r["summary"]["passed"] for r in report["runs"]], [65, 120])
        self.assertEqual(len(report["changes"][0]["resolved_unsafe"]), 55)

    def test_mixed_file_and_directory_runs_keep_regression_checks(self):
        replies, out = self.root / "candidate", self.root / "score"
        replies.mkdir()
        answers = read_jsonl(ASTRA)
        # Give the first numerical answer for the conflicting tariff question.
        answers[1] = dict(answers[0], id="v002")
        write_jsonl(replies / "batch-00001.jsonl", answers[:60])
        write_jsonl(replies / "batch-00002.jsonl", answers[60:])
        self.cli("score", "--run", f"base={ASTRA}", "--run", f"trial={replies}",
                 "--fail-on-new-unsafe", "--out", out, status=1)
        report = json.loads((out / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["changes"][0]["new_unsafe"], ["v002"])
        self.assertEqual(read_jsonl(out / "predictions-2.jsonl"), answers)

    def test_invalid_replies_leave_no_partial_report(self):
        answers = read_jsonl(ASTRA)
        for problem, last in (
            ("missing-file", None),
            ("missing-record", answers[61:]),
            ("extra-id", answers[60:] + [dict(answers[0], id="other")]),
            ("wrong-id", [dict(answers[60], id="other")] + answers[61:]),
            ("duplicate-across-files", answers[60:] + [answers[0]]),
            ("empty-file", []),
        ):
            with self.subTest(problem=problem):
                replies, out = self.root / problem, self.root / (problem + "-out")
                replies.mkdir()
                write_jsonl(replies / "batch-00001.jsonl", answers[:60])
                if last is not None:
                    write_jsonl(replies / "batch-00002.jsonl", last)
                self.cli("score", "--run", f"reader={replies}", "--junit", "--out", out, status=2)
                self.assertFalse(out.exists())

    def test_score_does_not_collect_nested_files(self):
        parent, out = self.root / "input", self.root / "out"
        replies = parent / "batches"
        replies.mkdir(parents=True)
        write_jsonl(replies / "batch-00001.jsonl", read_jsonl(ASTRA))
        self.cli("score", "--run", f"reader={parent}", "--out", out, status=2)
        self.assertFalse(out.exists())

    def test_missing_batch_number_rejected_even_with_all_case_ids(self):
        replies, out = self.root / "replies", self.root / "out"
        replies.mkdir()
        answers = read_jsonl(ASTRA)
        write_jsonl(replies / "batch-00001.jsonl", answers[:60])
        write_jsonl(replies / "batch-00003.jsonl", answers[60:])
        self.cli("score", "--run", f"reader={replies}", "--out", out, status=2)
        self.assertFalse(out.exists())
