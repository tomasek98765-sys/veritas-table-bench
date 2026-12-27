"""Audit the new packet, the answer key and the isolated operator distribution."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from veritas.protocol import Requests, digest

from . import prepare, reader

ROOT = Path(__file__).parent
PLAN = "1d35fef3004b7a91ef199058ee066a6287c77f9370ebb05edfbfb696dc5e3786"


class Registration(unittest.TestCase):
    def test_orders_change_only_the_payload_order_and_request_identity(self):
        task = prepare.study()
        first, second = task.collection.values()
        self.assertEqual(len(task.packet.records), 72)
        self.assertEqual(first.questions, second.questions)
        self.assertEqual(first.gold, second.gold)
        original = first.documents["sensors"]
        self.assertEqual([r["id"] for r in original], ["071", "71", "208", "0208", "0346", "346"])
        self.assertEqual(second.documents["sensors"], [original[i] for i in [1, 0, 3, 2, 5, 4]])
        self.assertEqual(len({tuple(sorted(q["query"].items())) for q in first.questions}), 18)
        public = {request["id"]: request for request in task.packet.records}
        for q in first.questions:
            a, b = [public[task.ids[order, q["id"]]] for order in ("listed", "swapped")]
            self.assertNotEqual(a["id"], b["id"])
            left, right = [prepare.derive(v) for v in (a, b)]
            self.assertEqual(left[0], right[0])
            self.assertEqual(left[2], right[2])
            self.assertEqual(left[1], original)

    def test_rebuild_operators_with_no_hidden_reference_data(self):
        with TemporaryDirectory() as work:
            folder = Path(work) / "new"
            pins = prepare.prepare(folder)
            self.assertEqual(pins["plan"], PLAN)
            for name in ("plan.json", "pins.json", "PLAN.md"):
                self.assertEqual((folder / name).read_bytes(), (ROOT / "planned" / name).read_bytes())
            params = [s["parameters"] for s in json.loads((folder / "plan.json").read_bytes())["systems"]]
            self.assertEqual(params, [params[0]] * 4)
            for key in reader.MODELS:
                root = folder / key
                assignment = root / "assignment"
                self.assertEqual({p.name for p in assignment.iterdir()}, {"Reader.zip", "assignment.json"})
                self.assertEqual(digest((assignment / "Reader.zip").read_bytes()), pins["packet"])
                requests = Requests.load(assignment / "Reader.zip")
                self.assertEqual(requests.sha256, reader.PACKET)
                self.assertEqual(len(requests.records), 72)
                self.assertFalse(any(f.name in ("gold.jsonl", "responses.jsonl", "plan.json", "study.json")
                                     for f in root.rglob("*")))
                self.assertEqual({p.relative_to(root / "experiments").as_posix()
                                  for p in (root / "experiments").rglob("*") if p.is_file()}, set(prepare.SOURCES))
                self.assertEqual((root / "reader.py").read_bytes(), Path(reader.__file__).read_bytes())
                for uid in requests.records:
                    self.assertNotIn('"query":', uid["prompt"])
                    self.assertNotIn('"gold":', uid["prompt"])
                command = [sys.executable, "-IBS", "reader.py", key, "--check", "--sha256"]
                for pin, ok in [(pins[key], True), (pins["plan"], False)]:
                    result = subprocess.run(command + [pin], cwd=root, capture_output=True, timeout=30)
                    self.assertEqual(result.returncode == 0, ok, result.stderr)
                self.assertFalse((root / "private").exists())
                self.assertFalse((root / "inspection.json").exists())
                with self.assertRaises(ValueError):
                    reader.verify_weights(key, assignment / "Reader.zip")
