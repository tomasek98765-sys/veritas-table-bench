"""Check both input sets and the pause boundary without weights or inference."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from veritas.protocol import digest

from .. import collect, register as first
from . import bounded, register


class SeparateSample(unittest.TestCase):
    def test_registration_and_operator_scope(self):
        for name, body in register.files().items():
            self.assertEqual(body, (register.HOME / name).read_bytes())
        initial = json.loads(first.files()["plan.json"])
        current = json.loads(register.files()["plan.json"])
        for key in ("models", "runtime_sha256", "decoding", "primary", "secondary", "source", "cases"):
            self.assertEqual(current[key], initial[key])
        self.assertEqual(current["inputs"]["notes.json"], initial["inputs"]["notes.json"])
        self.assertEqual({k: current["operator"][k] for k in initial["operator"]}, initial["operator"])
        self.assertEqual(current["initial_plan_sha256"], digest(first.files()["plan.json"]))
        with TemporaryDirectory() as d:
            folder = Path(d) / "readers"
            register.prepare(folder)
            for letter in "ABCDE":
                root = folder / letter
                self.assertEqual({p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()},
                                 set(register.FILES) | {"requests.jsonl", "plan.json"})

    def test_same_reminder_on_disjoint_matched_prompts(self):
        notes = json.loads(register.INPUTS["notes.json"].read_bytes())
        old = list(first.frozen())
        excluded = {r["prompt_sha256"] for r, k in old}
        excluded_ids = {k["case"] for r, k in old}
        seen = {}
        for r, k in register.frozen():
            self.assertEqual(set(r), {"id", "prompt", "prompt_sha256"})
            self.assertEqual(r["prompt_sha256"], digest(r["prompt"].encode()))
            self.assertNotIn(r["prompt_sha256"], excluded)
            self.assertNotIn(k["case"], excluded_ids)
            prefix, body = r["prompt"].removesuffix("\n").rsplit("\n", 1)
            self.assertEqual(json.loads(body)["questions"][0]["id"], k["case"])
            seen.setdefault(k["case"], {})[k["arm"]] = (prefix, body, k["expected"], k["language"])
        self.assertEqual(len(seen), 72)
        for uid, pair in seen.items():
            a, b = pair["A"], pair["B"]
            self.assertEqual(a[1:], b[1:])
            self.assertEqual(b[0], a[0] + "\n" + notes[a[3]].replace("{qid}", uid))

    def test_only_the_next_uncollected_range_is_available(self):
        items = [json.loads(v) for v in register.files()["requests.jsonl"].splitlines()]
        records = []
        for r in items:
            a = collect.line(dict(begin=r["id"], pin=r["prompt_sha256"], at="t"))
            b = collect.line(dict(end=r["id"], output="control", at="t"))
            records.append((a, b))
        first_line, end = records[0]
        self.assertEqual(list(bounded.window(first_line + end, items, 4)), [1, 2, 3])
        full = b"".join(a + b for a, b in records)
        ready = b"".join(a + b for a, b in records[:4])
        self.assertEqual(list(bounded.window(ready, items, len(items))), list(range(4, 144)))
        for bad in (b"", ready + records[4][0], ready + first_line + end, full, full[:-1]):
            with self.assertRaises(ValueError):
                bounded.window(bad, items, 144)
        for stop in (0, 3, 4, 145, True, 6.0):
            with self.assertRaises(ValueError):
                bounded.window(ready, items, stop)
