"""A researcher can reproduce a displayed grade from one exact public prompt and one first reply."""
from __future__ import annotations

from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools.world import recording, replay_case
from tools.world.portable import ROOT
from veritas.protocol import digest, encoded
from veritas.world.engine import MAX_OUTPUT


class OneReply(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = recording.build()
        cls.samples = cls.data["cases"]

    def invoke(self, *args, status=0, stdin=b""):
        proc = subprocess.run([sys.executable, "-BS", "-m", "tools.world.replay_case", *args],
                              cwd=ROOT, input=stdin, capture_output=True, timeout=30)
        self.assertEqual(proc.returncode, status, proc.stderr[:500])
        if status == 2:
            self.assertFalse(proc.stdout)
            self.assertNotIn(b"Traceback", proc.stderr)
        else:
            self.assertEqual(proc.stderr, b"")
        return proc.stdout

    def test_exact_reader_bytes_including_the_final_line_break(self):
        sample = self.samples["s01"]
        raw = self.invoke("prompt", "s01")
        self.assertEqual(raw, sample["request"]["prompt"].encode())
        self.assertEqual(digest(raw), sample["request"]["prompt_sha256"])
        self.assertTrue(raw.endswith(b"\n"))
        self.assertEqual(set(json.loads(raw.splitlines()[-1])), {"document", "questions", "rows"})
        self.assertNotIn(b'"query":', raw)
        self.assertNotIn(b'"gold":', raw)
        with TemporaryDirectory() as work:
            path = Path(work) / "reader.txt"
            self.assertEqual(self.invoke("prompt", "s01", "--out", path), b"")
            self.assertEqual(path.read_bytes(), raw)
            self.invoke("first", "s01", "qwen", "--out", path, status=2)
            self.assertEqual(path.read_bytes(), raw)

    def test_exact_raw_output_and_gate(self):
        with TemporaryDirectory() as work:
            path = Path(work) / "first.txt"
            self.invoke("first", "s09", "qwen", "--out", path)
            self.assertEqual(path.read_bytes(), self.samples["s09"]["replies"]["qwen"]["output"].encode())
            failed = self.invoke("score", "s09", path, "--require-pass", status=1)
            self.assertEqual(failed, self.invoke("score", "s09", "-", stdin=path.read_bytes()))
            self.assertEqual(json.loads(failed)["errors"], ["missing_citations", "bad_citations"])
            self.assertEqual(json.loads(failed)["expected"]["citations"], ["SVP-861"])
        answer = self.invoke("first", "s10", "qwen")
        self.assertTrue(json.loads(self.invoke("score", "s10", "-", "--require-pass", stdin=answer))["passed"])
        self.assertEqual(json.loads(self.invoke("score", "s09", "-", stdin=answer))["failure"], "wrong_id")

    def test_reject_oversized_and_unreadable_input_without_printing_a_reply(self):
        self.invoke("prompt", "s49", status=2)
        self.invoke("first", "s09", "own", status=2)
        self.invoke("score", "s09", "-", status=2, stdin=b"x" * (MAX_OUTPUT + 1))
        self.invoke("score", "s09", "-", status=2, stdin=b"PRIVATE\xff")
        self.invoke("score", "s09", ROOT, status=2)
        bad = self.invoke("score", "s09", "-", stdin=b"PRIVATE_INVALID")
        self.assertNotIn(b"PRIVATE", bad)
        self.assertEqual(json.loads(bad)["failure"], "invalid_format")

    def test_limit_is_the_reply_itself_in_utf8_bytes(self):
        sample = self.samples["s01"]
        record = encoded({k: v for k, v in sample["item"]["gold"].items() if k != "pair"})
        padded = record.ljust(MAX_OUTPUT, b" ")
        self.assertTrue(json.loads(self.invoke("score", "s01", "-", stdin=padded))["passed"])
        self.invoke("score", "s01", "-", status=2, stdin=padded + b" ")
        with TemporaryDirectory() as work:
            path = Path(work) / "reply.txt"
            accents = "č".encode() * (MAX_OUTPUT // 2)
            path.write_bytes(accents)
            self.assertEqual(json.loads(self.invoke("score", "s01", path))["failure"], "invalid_format")
            path.write_bytes(accents + b" ")
            self.invoke("score", "s01", path, status=2)

    def test_no_submitted_text_is_echoed_even_for_a_valid_but_wrong_reply(self):
        sample = self.samples["s09"]
        reply = {k: v for k, v in sample["item"]["gold"].items() if k != "pair"}
        reply.update(citations=["PRIVATE_SOURCE"], value="987654.0", unit="PRIVATE_UNIT")
        report = encoded(replay_case.grade(sample, encoded(reply).decode()))
        for term in (b"PRIVATE", b"987654.0"):
            self.assertNotIn(term, report)
        self.assertEqual(json.loads(report)["errors"],
                         ["wrong_value", "wrong_unit", "missing_citations", "bad_citations"])

    def test_every_archived_grade_matches_without_backfilling_failures(self):
        for case, sample in self.samples.items():
            for reply in sample["replies"].values():
                row = replay_case.grade(sample, reply["output"])
                self.assertEqual(row["case"], case)
                self.assertEqual(row["prompt_sha256"], sample["request"]["prompt_sha256"])
                for key in ("failure", "errors", "passed"):
                    self.assertEqual(row[key], reply[key])
            valid = {k: v for k, v in sample["item"]["gold"].items() if k != "pair"}
            self.assertTrue(replay_case.grade(sample, encoded(valid).decode())["passed"])
            for bad in ("{}", " ", "\ufeff" + encoded(valid).decode(), "[]", "[]\n{}", "[" * 2000 + "]" * 2000):
                self.assertFalse(replay_case.grade(sample, bad)["passed"])


    def test_pinned_public_evidence_does_not_trust_a_rewritten_local_manifest(self):
        from tools.verify_release import check_replay, inventory

        roots = (ROOT / "experiments" / "signal48" / "frozen" / "suite",
                 ROOT / "experiments" / "size_pair" / "planned",
                 ROOT / "experiments" / "size_pair" / "interrupted", *(
            ROOT / "experiments" / study / folder for study in ("constrained", "matched")
            for folder in ("planned", "original", "results")))
        names = [path for group in roots for path in group.rglob("*") if path.is_file()]
        names += [ROOT / "experiments" / relative for relative in (
            "signal48/frozen/Signal-48.zip", "gguf/local_reader.py", "constrained/reply.gbnf",
            "constrained/constrained.py", "matched/reader.py", "size_pair/reader.py")]
        source = {p.relative_to(ROOT).as_posix(): p.read_bytes() for p in names}
        check_replay(source)
        self.assertEqual(len(source), 43)
        for key in source:
            with self.subTest(key=key):
                omitted = {name: data for name, data in source.items() if name != key}
                omitted["SHA256SUMS"] = inventory(omitted)
                with self.assertRaisesRegex(ValueError, "Signal-48"):
                    check_replay(omitted)
                rewritten = {**source, key: source[key] + b" "}
                rewritten["SHA256SUMS"] = inventory(rewritten)
                with self.assertRaisesRegex(ValueError, "Signal-48"):
                    check_replay(rewritten)
        extra = "experiments/matched/original/large/second.jsonl"
        with self.assertRaisesRegex(ValueError, "Signal-48"):
            check_replay({**source, extra: b"another attempt"})

    def test_each_recording_points_to_its_own_study_and_exact_raw_output(self):
        from tools.world.board import ARCHIVE, SIZE_ARCHIVE
        from tools.world.recording import JOURNALS
        self.assertEqual(set(JOURNALS), {"qwen", "smol", "small", "large"})
        self.assertNotEqual(ARCHIVE, SIZE_ARCHIVE)
        for key, system in self.data["models"].items():
            study, revision = (("matched", SIZE_ARCHIVE) if key in ("small", "large")
                               else ("constrained", ARCHIVE))
            self.assertEqual((system["study"], system["commit"]), (study, revision))
            path = ROOT / "experiments" / study / "original" / key
            self.assertEqual(system["date"], json.loads((path / "run.json").read_bytes())["system"]["date"])
            reply = self.invoke("first", "s15", key)
            self.assertEqual(reply, self.samples["s15"]["replies"][key]["output"].encode())
            self.assertEqual(digest((path / "responses.jsonl").read_bytes()), JOURNALS[key])


if __name__ == "__main__":
    unittest.main()
