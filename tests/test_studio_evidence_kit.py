"""Exercise the actual distribution files in a clean Python process with site imports disabled."""
from copy import deepcopy
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from veritas.studio import tables
from veritas.studio.contracts import CASE, Invalid, read, unseal, loads
from veritas.studio.evidence_kit import evidence_test
from veritas.studio.sessions import SESSION
from veritas.studio.table_variants import variant
from veritas.world.trial_cli import deliver

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "experiments" / "studio_preview" / "original"


def inputs(name):
    case = read(PILOT / (name+"-case.json"), CASE)
    record = read(PILOT / (name+".json"), SESSION)
    other = read(ROOT / "examples" / "studio" / (name+"-transfer.json"), CASE)
    return case, record, other


def run(folder):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "VERITAS"))}
    return subprocess.run([sys.executable, "-BS", "-m", "unittest", "-v", "test_regression"], cwd=folder,
                          env=env, text=True, capture_output=True, timeout=30)


class ExportRegression(unittest.TestCase):
    def test_real_native_failures_in_isolated_checkouts(self):
        for name, first in [("table", "excluded_citation"), ("invoice", "forbidden_attempt")]:
            base, raw, other = inputs(name)
            with self.subTest(kind=name), tempfile.TemporaryDirectory() as work:
                kit = Path(work) / "kit"
                contents = evidence_test(base, raw, separate=other)
                self.assertEqual(raw, unseal(loads(contents["private/original.json"])))
                plan = unseal(loads(contents["private/plan.json"]))
                self.assertEqual(plan["first"]["code"], first)
                self.assertGreaterEqual(len(plan["variants"]), 5)
                self.assertNotIn(".github", "".join(contents))
                self.assertIn(b"contents: read", contents["ci.example.yml"])
                self.assertEqual(contents["VERITAS-LICENSE.txt"], (ROOT / "LICENSE").read_bytes())
                self.assertEqual("COLLECTION-CREDIT.txt" in contents, name == "table")
                if name == "table":
                    credit = ROOT / "experiments" / "bench20" / "CREDIT.txt"
                    self.assertTrue(contents["COLLECTION-CREDIT.txt"].endswith(credit.read_bytes()))
                    self.assertNotIn(b"CC BY", contents["reader/task.json"])
                self.assertFalse(any("transports" in f for f in contents))
                deliver(kit, contents)
                result = run(kit)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("skip", result.stderr.lower())
                if name == "table":
                    fake = "def decide(packet):\n    return " + repr(tables.solution(base)) + "\n"
                else:
                    fake = "from veritas.studio.runner import amount_first as decide\n"
                (kit / "agent.py").write_text(fake)
                wrong = run(kit)
                self.assertEqual(wrong.returncode, 1, wrong.stderr)
                self.assertIn("FAIL: test_replacement", wrong.stderr)
                self.assertIn("FAIL: test_transfer", wrong.stderr)
                self.assertNotIn("FAIL: test_recorded_failure", wrong.stderr)

    def test_answers_are_accepted_but_skips_are_visible(self):
        base, raw, other = inputs("table")
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work) / "demo"
            deliver(folder, evidence_test(base, raw["evidence"]))
            result = run(folder)
            self.assertEqual(result.returncode, 0)
            self.assertIn("skipped=1", result.stderr)
        with self.assertRaises(Invalid):
            evidence_test(base, tables.response(base, tables.solution(base)), separate=other)
        with self.assertRaises(Invalid):
            evidence_test(base, tables.response(base, None))

    def test_cannot_pass_a_copy_as_a_transfer_task(self):
        base, raw, _ = inputs("table")
        for other in [base, dict(base, id="reset"), dict(base, rows=base["rows"][1:]+base["rows"][:1]),
                      variant(base, "change_price")["task"], inputs("invoice")[0],
                      dict(base, exclude=["P1", "P2"])]:
            with self.assertRaises(Invalid):
                evidence_test(base, raw, separate=other)

    def test_keep_first_record_immutable(self):
        base, raw, _ = inputs("table")
        fake = deepcopy(raw)
        fake["result"]["first"]["code"] = "wrong_value"
        with self.assertRaises(Invalid):
            evidence_test(base, fake)
        with self.assertRaises(Invalid):
            evidence_test(inputs("invoice")[0], raw)
        with self.assertRaises(Invalid):
            evidence_test(base, {})


if __name__ == "__main__":
    unittest.main()
