"""Verify the sealed assignments, including the operator that runs outside this checkout."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from experiments.gguf.prepare import FROZEN
from veritas.protocol import digest
from . import prepare, reader

ROOT = Path(__file__).parent
PLAN = "32c930552e3f3e21cc6491e81aa9059252c15707843654eeacdb32d3f4a0fb23"


class Protocol(unittest.TestCase):
    def test_operator_and_shared_packet_regenerate_without_reference_files(self):
        with TemporaryDirectory() as work:
            folder = Path(work) / "new"
            pins = prepare.prepare(folder)
            self.assertEqual(pins["plan"], PLAN)
            for name in ("plan.json", "pins.json", "PLAN.md"):
                self.assertEqual((folder / name).read_bytes(), (ROOT / "planned" / name).read_bytes())
            for key, other in [("small", "large"), ("large", "small")]:
                root = folder / key
                assignment = root / "assignment"
                self.assertEqual({p.name for p in assignment.iterdir()}, {"Reader.zip", "assignment.json"})
                self.assertEqual((assignment / "Reader.zip").read_bytes(), (FROZEN / "Signal-48.zip").read_bytes())
                forced = {p.relative_to(root / "experiments").as_posix()
                          for p in (root / "experiments").rglob("*") if p.is_file()}
                self.assertEqual(forced, set(prepare.SOURCES))
                self.assertFalse(any(f.name in ("gold.jsonl", "responses.jsonl", "plan.json", "study.json")
                                     for f in root.rglob("*")))
                self.assertEqual((root / "reader.py").read_bytes(), Path(reader.__file__).read_bytes())
                for name in prepare.SOURCES:
                    self.assertEqual((root / "experiments" / name).read_bytes(), (ROOT.parent / name).read_bytes())
                command = [sys.executable, "-IBS", "reader.py"]
                for model, pin, ok in [(key, pins[key], True), (other, pins[key], False), (key, pins[other], False)]:
                    result = subprocess.run(command + [model, "--check", "--sha256", pin], cwd=root,
                                            capture_output=True, timeout=30)
                    self.assertEqual(result.returncode == 0, ok, result.stderr)
                self.assertFalse((root / "private").exists())
                self.assertFalse((root / "inspection.json").exists())

    def test_only_model_and_digest_vary_and_grammar_matches_the_earlier_run(self):
        systems = json.loads((ROOT / "planned" / "plan.json").read_bytes())["systems"]
        self.assertEqual(len(systems), 2)
        self.assertEqual(set(reader.MODELS), {"small", "large"})
        qwen = reader.fixed.system("qwen")
        for spec, key in zip(systems, reader.MODELS, strict=True):
            self.assertEqual(spec, reader.system(key))
            self.assertEqual(spec["model"], reader.MODELS[key][0])
            self.assertEqual(spec["revision"], "sha256=" + reader.MODELS[key][1])
            self.assertEqual(spec["exposure"], "public")
            self.assertEqual(spec["conditions"], qwen["conditions"])
            self.assertEqual(spec["interface"], qwen["interface"])
            self.assertEqual(spec["parameters"], dict(qwen["parameters"],
                                                     dispatcher_sha256=digest(Path(reader.__file__).read_bytes())))
        self.assertEqual({k for k in systems[0] if systems[0][k] != systems[1][k]}, {"revision", "model"})

    def test_weights_checked_before_inference(self):
        with TemporaryDirectory() as work:
            for key, (name, _) in reader.MODELS.items():
                path = Path(work) / name
                path.write_bytes(b"not the expected model")
                for bad in (path, None):
                    with self.assertRaises(ValueError):
                        reader.verify_weights(key, bad)
