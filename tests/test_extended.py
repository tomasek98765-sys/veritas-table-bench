"""Audit the recorded reading packets against the frozen dataset."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from examples.astra.convert import convert
from tools.reader_packets import BATCHES, export_batch
from tools.replay import comparison
from veritas.data import load_suite, read_jsonl

ROOT = Path(__file__).resolve().parents[1]
TRIAL = ROOT / "examples" / "astra" / "extended"


class ExtendedPilotTests(unittest.TestCase):
    def test_packets_and_raw_responses(self):
        manifest = json.loads((TRIAL / "packet-sha256.json").read_text(encoding="utf-8"))
        self.assertEqual(set(manifest), set(BATCHES))
        for name in BATCHES:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                export_batch(name, folder)
                answers = TRIAL / f"{name}.tsv"
                data = {p.relative_to(folder).as_posix(): p for p in folder.rglob("*") if p.is_file()}
                data["answers.tsv"] = answers
                hashes = {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in data.items()}
                self.assertEqual(hashes, manifest[name])
                questions = read_jsonl(folder / "questions.jsonl")
                responses = list(convert(answers.read_text(encoding="utf-8")))
                self.assertCountEqual([q["id"] for q in questions], [r["id"] for r in responses])
                self.assertTrue(all(set(q) == {"id", "doc", "lang", "question"} for q in questions))

    def test_questions_use_only_assigned_documents(self):
        for slug in ("stress", "reference"):
            s = load_suite(ROOT / slug)
            assignments = [doc for suite, docs in BATCHES.values() if suite == slug for doc in docs]
            self.assertCountEqual(assignments, s.documents.keys())
            runs = comparison(slug)["runs"]
            self.assertEqual(len(runs), 3)
            for run in runs:
                self.assertCountEqual(run["items"].keys(), [q["id"] for q in s.questions])
