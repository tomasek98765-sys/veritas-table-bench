"""Offline invariants for the pending comparison. No inference or external files."""
from __future__ import annotations

import csv
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from veritas.protocol import digest
from . import collect, register, source


class PlacesPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = register.check()
        cls.pin = digest(cls.data["plan.json"])

    def test_exact_places_and_citations(self):
        with (register.HOME / "places.csv").open(newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(len(rows), 12)
        self.assertEqual(len({r["STATE"] + r["PLACE"] for r in rows}), 12)
        self.assertEqual([r["PLACE"] for r in rows[:2]], ["02872", "04672"])
        self.assertEqual([r["STATE"] for r in rows[8:]], ["08", "45", "45", "08"])
        for table, language, plan in register.projects():
            self.assertIn(language, ("en", "cs"))
            rows = {r["id"]: r for r in plan.base.rows}
            self.assertEqual(len(rows), 4)
            self.assertEqual(len({r["label"] for r in rows.values()}), 4)
            same = []
            for case in plan.base.cases:
                key = register.check_key(case, list(rows.values()))
                if key["status"] == "conflict":
                    a, b = [rows[k] for k in key["citations"]]
                    left, right = [row["label"].split(" (") for row in (a, b)]
                    self.assertEqual(sum(i != j for i, j in zip(left, right)), 1)
                    if a["value"] == b["value"]:
                        self.assertEqual(left[0], right[0])
                        same.append((key["citations"], a["value"]))
            self.assertEqual(same, [{
                "aurora": (["2702872", "4804672"], "1643"),
                "clayton": (["1913845", "2013675"], "45"),
                "ward": (["0882735", "4574590"], "124"),
            }[table]])

    def test_balance_and_only_reminder_changes(self):
        refs = [json.loads(v) for v in self.data["reference.jsonl"].splitlines()]
        self.assertEqual(len(refs), 144)
        self.assertEqual(len({r["group"] for r in refs}), 36)
        self.assertEqual(len({r["case"] for r in refs}), 72)
        self.assertEqual(len({r["id"] for r in refs}), 144)
        counts = Counter((r["language"], r["arm"], r["table"], r["expected"]["status"]) for r in refs)
        self.assertEqual((len(counts), set(counts.values())), (36, {4}))
        for _, _, plan in register.projects():
            a, b = plan.arms
            for x, y in zip(a.packet.records, b.packet.records, strict=True):
                extra = plan.notes[1].replace("{qid}", x["id"]) + "\n"
                self.assertEqual(y["prompt"].count(extra), 1)
                self.assertEqual(x["prompt"], y["prompt"].replace(extra, ""))
                self.assertEqual(x["id"], y["id"])
                self.assertNotEqual(x["prompt_sha256"], y["prompt_sha256"])

    def test_reader_folders_are_separate_and_reject_drift_without_inference(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work) / "readers"
            self.assertEqual(register.prepare(root), self.pin)
            self.assertEqual({p.name for p in root.iterdir()}, {"S", "M", "L"})
            for folder in root.iterdir():
                names = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
                self.assertEqual(names, {*collect.FILES, "plan.json", "requests.jsonl"})
                records = collect.inputs(folder, self.pin)
                self.assertEqual(len(records), 144)
                for req in records:
                    self.assertEqual(set(req), {"id", "prompt", "prompt_sha256"})
                    data = json.loads(req["prompt"].splitlines()[-1])
                    self.assertEqual(set(data), {"document", "rows", "questions"})
                    self.assertEqual(set(data["questions"][0]), {"doc", "lang", "question", "id"})
                result = subprocess.run([sys.executable, "-IBS", "collect.py", "--help"],
                                        cwd=folder, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse((folder / "journal.jsonl").exists())
                with self.assertRaises(ValueError):
                    collect.inputs(folder, "0" * 64)
                for path in ("requests.jsonl", "collect.py", "experiments/constrained/reply.gbnf"):
                    f = folder / path
                    original = f.read_bytes()
                    f.write_bytes(original + b" ")
                    with self.assertRaises(ValueError):
                        collect.inputs(folder, self.pin)
                    f.write_bytes(original)
            with self.assertRaises(FileExistsError):
                register.prepare(root)

    def test_reject_modified_source(self):
        data = (register.HOME / "places.csv").read_bytes()
        with self.assertRaises(ValueError):
            source.selected(data)
        for bad in (b"", data.replace(b"162,", b"040,"), data.replace(b",08,", b",8,"),
                    data.replace(b"Aurora city,", b""), data + b"\n"):
            with self.assertRaises(ValueError):
                list(source.tables(bad))

    def test_unresolved_attempt_is_never_retried(self):
        # A two-ticket journal parser fixture with no experimental question or model.
        req = [dict(id="fixture-a", prompt_sha256="0" * 64), dict(id="fixture-b", prompt_sha256="1" * 64)]
        utc = "2001-01-01T00:00:00+00:00"
        start = collect.line(dict(begin="fixture-a", at=utc, pin=req[0]["prompt_sha256"]))
        end = collect.line(dict(end="fixture-a", at=utc, output="", finish="stop", tokens=0))
        self.assertEqual(list(collect.window(None, req, 1)), [0])
        self.assertEqual(list(collect.window(start + end, req, 2)), [1])
        for bad in (start, end, end + start, start + end[:-1], start + end + start, start + end + start + end,
                    start + end.replace(b'"stop"', b'"length"'), start + end.replace(b'"tokens":0', b'"tokens":true'),
                    start + end.replace(b"2001-", b"2000-"), start + end.replace(b"fixture-a", b"fixture-c")):
            with self.assertRaises(ValueError):
                collect.window(bad, req, 2)
        for bad, n in [(None, 2), (b"", 1), (start + end, 1), (start + end, 3)]:
            with self.assertRaises(ValueError):
                collect.window(bad, req, n)
