import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from . import register, collect


class RegistrationTests(unittest.TestCase):
    def test_frozen_bytes_and_blind_operators(self):
        for name, body in register.files().items():
            self.assertEqual(body, (register.HOME / name).read_bytes())
        with TemporaryDirectory() as d:
            folder = Path(d) / "readers"
            register.prepare(folder)
            for letter in "ABCDE":
                root = folder / letter
                self.assertEqual({p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()},
                                 set(register.FILES) | {"requests.jsonl", "plan.json"})

    def test_pairs_change_only_the_declared_instruction(self):
        notes = json.loads((register.HOME / "notes.json").read_bytes())
        matched = {}
        for r, k in register.frozen():
            self.assertEqual(set(r), {"id", "prompt_sha256", "prompt"})
            self.assertEqual(r["id"], "a-" + register.digest(r["prompt"].encode())[:32])
            first, body = r["prompt"].rstrip("\n").rsplit("\n", 1)
            item = json.loads(body)["questions"][0]
            self.assertEqual(item["id"], k["case"])
            matched.setdefault(k["case"], {})[k["arm"]] = (first, body, k)
        self.assertEqual(len(matched), 72)
        for uid, pair in matched.items():
            a, b = pair["A"], pair["B"]
            self.assertEqual(b[1], a[1])
            self.assertEqual(b[2]["expected"], a[2]["expected"])
            self.assertEqual(b[0], a[0] + "\n" + notes[a[2]["language"]].replace("{qid}", uid))

    def test_resume_rejects_pending_repeated_and_edited_attempts(self):
        requests = [r for r, _ in register.frozen()]
        key = requests[0]
        a = collect.line(dict(begin=key["id"], pin=key["prompt_sha256"], at="t"))
        b = collect.line(dict(end=key["id"], output="raw", at="t"))
        self.assertEqual(collect.prefix(a + b, requests), 1)
        for bad in (a, a + b + a, a + b + a + b, b + a, a + b.rstrip(), a + a):
            with self.assertRaises(ValueError):
                collect.prefix(bad, requests)
