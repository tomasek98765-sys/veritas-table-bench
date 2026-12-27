"""Check both issued assignments, grammar identity and transport without inference."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from experiments.gguf.prepare import FROZEN
from experiments.gguf.test_operator import Transport
from veritas.protocol import digest
from . import constrained as adapter, prepare

ROOT = Path(__file__).parent
PLAN = "767d9fb534e872202aef2b37b519a31e348f68a383cf9f1fd64f26b99d8a4a4a"


class ControlledProtocol(unittest.TestCase):
    def test_packets_are_unchanged_and_settings_are_matched(self):
        with TemporaryDirectory() as work:
            folder = Path(work) / "issued"
            pins = prepare.prepare(folder)
            self.assertEqual(pins["plan"], PLAN)
            for name in ("PLAN.md", "plan.json", "pins.json"):
                self.assertEqual((folder / name).read_bytes(), (ROOT / "planned" / name).read_bytes())
            task = (FROZEN / "Signal-48.zip").read_bytes()
            for model in adapter.cpu.MODELS:
                entry = folder / model
                self.assertEqual((entry / "assignment/Reader.zip").read_bytes(), task)
                self.assertEqual((entry / "reply.gbnf").read_bytes(), adapter.GRAMMAR.read_bytes())
                files = {f.name for f in (entry / "assignment").iterdir()}
                self.assertEqual(files, {"Reader.zip", "assignment.json"})
                args = [sys.executable, "-IBS", "constrained.py", model, "--check", "--sha256", pins[model]]
                subprocess.run(args, cwd=entry, capture_output=True, check=True, timeout=30)
                self.assertFalse((entry / "private").exists())
            a, b = json.loads((folder / "plan.json").read_bytes())["systems"]
            for field in ("interface", "conditions", "parameters", "exposure"):
                self.assertEqual(a[field], b[field])
            self.assertEqual(a["exposure"], "public")
            self.assertEqual(a["parameters"]["grammar_sha256"], digest(adapter.GRAMMAR.read_bytes()))
            self.assertEqual(a["parameters"]["adapter_sha256"], digest(Path(adapter.__file__).read_bytes()))

    def test_grammar_is_fixed_and_output_is_not_rewritten(self):
        model = Transport()
        model.frames = []
        grammar = object()
        reply = adapter.one(model, "input\n", grammar)
        self.assertEqual(reply, " \t\n")
        (frame, kwargs), = model.frames
        self.assertEqual(frame, tuple(adapter.cpu.frame(model, "input\n")))
        self.assertIs(kwargs.pop("grammar"), grammar)
        self.assertEqual(kwargs, dict(max_tokens=256, temperature=0.0, top_p=1.0, top_k=0, min_p=0.0,
                                      repeat_penalty=1.0, seed=1701, stop=[], echo=False, stream=False))
        self.assertNotIn("q-", adapter.GRAMMAR.read_text(encoding="utf-8"))
