"""The interruption must remain visible and can never turn into a model prediction."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from veritas.protocol import digest

from . import collect, interrupted, receipts, verify
from .test_audit import controls


class Interruption(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.projects, cls.requests, cls.routing = receipts.frozen(initial=True)

    def test_scored_replies_and_unobserved_slots_are_disjoint(self):
        for n in (1, 39, 85, 143):
            for pending in (False, True):
                with self.subTest(n=n, pending=pending):
                    items = list(interrupted.attempts("C", self.projects, self.routing,
                                                      controls(self.routing)[:n], pending))
                    self.assertEqual(len(items), 144)
                    for i, row in enumerate(items, 1):
                        self.assertEqual(row["routing"], self.requests[i-1]["id"])
                        if i <= n:
                            self.assertEqual(row["state"], "observed")
                            self.assertTrue(row["grade"]["exact"])
                            self.assertEqual(row["journal_line"], i*2)
                        elif i == n + 1 and pending:
                            self.assertEqual(row["state"], "unresolved")
                            self.assertIsNone(row["grade"])
                            self.assertEqual(row["journal_line"], i*2-1)
                        else:
                            self.assertEqual(row["state"], "unstarted")
                            self.assertIsNone(row["grade"])
                            self.assertIsNone(row["journal_line"])

    def test_incomplete_prefix_and_attempt_cannot_be_extended_or_repaired(self):
        at = "2026-12-29T03:12:34+00:00"
        _, file, sha = collect.MODELS["C"]
        receipt = collect.line(dict(model="C", file=file, sha256=sha, plan=receipts.register.INITIAL,
                                    runtime=collect.RUNTIME, count=len(self.requests)))

        def begin(i):
            req = self.requests[i]
            return collect.line(dict(begin=req["id"], pin=req["prompt_sha256"], at=at))

        def finish(i):
            return collect.line(dict(end=self.requests[i]["id"], output="control", at=at))

        raw = begin(0) + finish(0) + begin(1)
        prefix = dict(bytes=len(raw), sha256=digest(raw), complete=1, pending=True)
        checkpoint = receipts.time_utc(at)

        def check(data):
            return interrupted.partial("C", self.requests, receipt, data, prefix, checkpoint)

        self.assertEqual(check(raw)[:2], (["control"], True))
        for bad in (raw[:-1], raw + finish(1), begin(0) + finish(0), raw.replace(b"control", b"changed")):
            with self.assertRaises(ValueError):
                check(bad)
        prefix.update(bytes=len(begin(0) + finish(0)), sha256=digest(begin(0) + finish(0)), pending=False)
        with self.assertRaisesRegex(ValueError, "unmatched start"):
            check(begin(0) + finish(0) + begin(2))

    def test_registered_inputs_cannot_cross_between_series(self):
        _, main, routing = receipts.frozen()
        self.assertTrue(set(self.routing).isdisjoint(routing))
        self.assertTrue({r["prompt_sha256"] for r in main}.isdisjoint(r["prompt_sha256"] for r in self.requests))
        self.assertNotEqual(receipts.FIRST_RUN["head_sha"], receipts.REGISTRATION)

    def test_reconstruct_published_ledger_and_first_prefixes(self):
        root = interrupted.HOME / "original"
        summary = interrupted.checked()
        body = (interrupted.HOME / "attempts.jsonl").read_bytes()
        rows = [json.loads(v) for v in body.splitlines()]
        self.assertEqual((len(rows), digest(body)), (720, summary["attempts_sha256"]))
        self.assertEqual(summary["paired_analysis"], "withheld")
        self.assertNotIn("decision", summary)
        self.assertNotIn("total", summary)
        self.assertNotIn("exact", summary["coverage"])
        stopped = [r for r in rows if r["model"] == "C"]
        self.assertEqual((stopped[85]["state"], stopped[85]["journal_line"]), ("unresolved", 171))
        self.assertEqual(len((root / "C/journal.jsonl").read_bytes().splitlines()), 171)
        self.assertEqual(Counter(row["state"] for row in stopped),
                         {"observed": 85, "unresolved": 1, "unstarted": 58})
        for letter in receipts.MODELS:
            current = [r for r in rows if r["model"] == letter]
            self.assertEqual([r["attempt"] for r in current], list(range(1, 145)))
            journal = [json.loads(v) for v in (root / letter / "journal.jsonl").read_bytes().splitlines()]
            self.assertEqual(len(journal) // 2, summary["by_model"][letter]["completed"])
            for row in current:
                self.assertEqual(row["grade"] is not None, row["state"] == "observed")
                if row["journal_line"]:
                    record = journal[row["journal_line"] - 1]
                    self.assertEqual(record.get("end", record.get("begin")), row["routing"])
        with self.assertRaises(ValueError):
            verify.derive(root)
        with TemporaryDirectory() as work:
            folder = Path(work) / "original"
            shutil.copytree(root, folder)
            path = folder / "C/journal.jsonl"
            path.write_bytes(b"".join(path.read_bytes().splitlines(keepends=True)[:-1]))
            with self.assertRaisesRegex(ValueError, "published prefix"):
                interrupted.derive(folder)
