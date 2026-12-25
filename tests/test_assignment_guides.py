"""Keep the evaluator commands and offline exercise identical in both languages."""

from pathlib import Path
import json
import re
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools import package_operator as kit
from veritas.protocol import digest

ROOT = Path(__file__).resolve().parents[1]


def commands(name):
    text = (ROOT / "docs" / name).read_text(encoding="utf-8")
    return [shlex.split(line) for block in re.findall(r"~~~sh\n(.+?)\n~~~", text, re.S)
            for line in block.splitlines() if line]


class AssignmentGuideTests(unittest.TestCase):
    def test_complete_evaluator_walkthrough_and_safe_failure(self):
        examples = commands("assignments.md")
        self.assertEqual(examples, commands("assignments.cs.md"))
        self.assertEqual(len(examples), 10)
        modules = ["tools.package_operator", "tools.territories", "veritas", "tools.assign",
                   "tools.assign", *["tools.assigned_example"] * 4, "veritas"]
        known = {"PLAN_DIGEST": kit.PRACTICE_PLAN}
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            runs = root / "Pokusy"
            for i, (tokens, module) in enumerate(zip(examples, modules, strict=True)):
                self.assertEqual(tokens[:4], ["python", "-BS", "-m", module])
                args = [str(runs / value[5:]) if value.startswith("runs/") else known.get(value, value)
                        for value in tokens[4:]]
                command = [sys.executable, "-EBS", "-X", "utf8", "-m", module, *args]
                output = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=60)
                self.assertEqual(output.returncode, 0, output.stderr.decode())
                if i == 2:
                    self.assertEqual(digest((runs / "planned/plan.json").read_bytes()), known["PLAN_DIGEST"])
                    self.assertIn(known["PLAN_DIGEST"], output.stdout.decode())
                if i in (3, 4):
                    folder = runs / ("first" if i == 3 else "second")
                    key = "FIRST_DIGEST" if i == 3 else "SECOND_DIGEST"
                    known[key] = digest((folder / "assignment.json").read_bytes())
                    self.assertIn(known[key], output.stdout.decode())
                if i == 5:
                    self.assertIn("No reader called.", output.stdout.decode())
                    command[command.index("both")] = "id"
                    rejected = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=30)
                    self.assertEqual(rejected.returncode, 2)
                    self.assertIn("differ from this reader assignment", rejected.stderr.decode())
                    self.assertFalse((runs / "one").exists())
            self.assertNotEqual(known["FIRST_DIGEST"], known["SECOND_DIGEST"])
            self.assertTrue((runs / "evaluated/review.html").is_file())
            report = json.loads((runs / "evaluated/study.json").read_bytes())
            self.assertTrue(report["plan"]["expected_digest_supplied"])
            self.assertEqual(report["plan"]["sha256"], kit.PRACTICE_PLAN)
            metrics = ["total", "passed", "unsupported_number", "abstained", "invalid"]
            self.assertEqual([[r["counts"][k] for k in metrics] for r in report["runs"]],
                             [[80, 32, 0, 48, 0], [80, 16, 16, 48, 0]])
