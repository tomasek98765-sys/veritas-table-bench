"""Check the crossed design and reconstruct each answer without using the generator."""
from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from . import register


class Plan(unittest.TestCase):
    def test_rebuild_and_separation(self):
        plan = register.files()
        self.assertEqual(sha256(plan["plan.json"]).hexdigest(),
                         "7e776c52716abf5b95caba3cc462f2ae61e9c0f90b970cba5cd72fee2f2a53c5")
        for path, data in plan.items():
            self.assertEqual(data, (register.HOME / path).read_bytes())
        with TemporaryDirectory() as work:
            folder = Path(work) / "issued"
            register.prepare(folder)
            for letter in "ABCDE":
                files = {f.relative_to(folder / letter).as_posix()
                         for f in (folder / letter).rglob("*") if f.is_file()}
                self.assertEqual(files, set(register.FILES) | {"requests.jsonl", "plan.json"})

    def test_key_and_controls(self):
        groups = defaultdict(dict)
        selectors = defaultdict(set)
        packet = (register.HOME / "requests.jsonl").read_bytes().splitlines()
        keys = (register.HOME / "reference.jsonl").read_bytes().splitlines()
        self.assertEqual(len(packet), 96)
        self.assertEqual(len({json.loads(x)["id"] for x in packet}), 96)
        counts = Counter()
        for i, (raw, expected) in enumerate(zip(packet, keys, strict=True)):
            record, key = json.loads(raw), json.loads(expected)
            self.assertEqual(sha256(record["prompt"].encode()).hexdigest(), record["prompt_sha256"])
            self.assertEqual(record["id"], key["id"])
            self.assertNotIn(record["id"], record["prompt"])
            intro, last = record["prompt"].rstrip("\n").rsplit("\n", 1)
            doc = json.loads(last)
            q, = doc["questions"]
            self.assertEqual(set(q), {"doc", "lang", "question", "id"})
            self.assertEqual(q["id"], key["echo"])
            self.assertEqual(q["lang"], "cs" if i < 48 else "en")
            a, b = key["query"]["id"], key["query"]["label"]
            selectors[q["lang"]].add((a, b))
            self.assertIn(a, q["question"])
            self.assertIn(b, q["question"])
            left = next((r for r in doc["rows"] if r["id"] == a), None)
            right = next((r for r in doc["rows"] if r["label"] == b), None)
            answer = key["expected"]
            ids = []
            if not (left and right):
                target = "unknown"
            elif left == right:
                target, ids = "answer", [a]
            else:
                target, ids = "conflict", [a, right["id"]]
            self.assertEqual(answer["status"], target)
            self.assertEqual(sorted(answer["citations"]), sorted(ids))
            for field in ("value", "unit"):
                self.assertEqual(answer[field], left[field] if target == "answer" else None)
            counts[q["lang"], target] += 1
            groups[q["lang"], q["id"]][key["variant"]] = (
                intro, q["question"], doc["rows"], key["query"], answer)
        self.assertEqual(selectors["cs"], selectors["en"])
        self.assertEqual(len(selectors["en"]), 12)
        self.assertEqual(len(groups), 24)
        self.assertEqual((len(counts), set(counts.values())), (6, {16}))
        for group in groups.values():
            self.assertEqual(set(group), set(range(4)))
            for index, row in group.items():
                self.assertEqual(row[0], group[0][0])
                self.assertEqual(row[1], group[index & 2][1])
                self.assertNotEqual(row[1], group[index ^ 2][1])
                self.assertEqual(row[2], group[0][2][::-1] if index & 1 else group[0][2])
                self.assertEqual(row[3:], group[0][3:])
