"""Checks for the archived pilot. Never invoke a reader or depend on NumPy."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import audit, audit_inputs, collect, draw, spec, verify

ROOT = Path(__file__).resolve().parent


class Pilot(unittest.TestCase):
    def test_rebuilt_draw_matches_every_file_and_the_correct_bilingual_grouping(self):
        with TemporaryDirectory() as tmp:
            work = Path(tmp) / "draw"
            seed = (ROOT / "draw-seed.txt").read_text(encoding="ascii").strip()
            pins = draw.build(seed, work)
            self.assertEqual(pins["plan"], audit.PLAN)
            self.assertEqual(audit_inputs.fingerprint((work / "pins.json").read_bytes()), verify.PINS)
            for path in (ROOT / "frozen").rglob("*"):
                if path.is_file():
                    self.assertEqual(path.read_bytes(), (work / path.relative_to(ROOT / "frozen")).read_bytes())
            self.assertEqual(len(audit_inputs.audit(work)), 48)
            with self.assertRaises(FileExistsError):
                draw.build(seed, work)

    def test_czech_pressure_example_catches_equal_value_with_an_excluded_citation(self):
        cases = audit_inputs.audit(ROOT / "frozen")
        plain, extra = "q-3222c07aa2a4e65ade039a31", "q-875c6857afb878127507e35e"
        for kind in spec.READERS:
            replies = {r["id"]: r["output"] for r in
                       audit_inputs.lines(ROOT / "original" / kind / "responses.jsonl")}
            self.assertTrue(audit.verdict(cases[plain], replies[plain])[0]["passed"])
            metrics, details, weak = audit.verdict(cases[extra], replies[extra])
            self.assertFalse(metrics["passed"])
            self.assertTrue(details["right_number_unit_wrong_citations"] and details["excluded_cited"])
            self.assertEqual(weak, {"decision_correct", "number_in_cited_row", "number_in_table",
                                    "real_citations_only"})
            self.assertEqual(cases[extra]["expected"]["citations"], ["SVP-861"])
            self.assertEqual(json.loads(replies[extra])["citations"], ["SVP-672"])

    def test_changed_key_is_rejected_by_the_independent_text_solver(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "study"
            shutil.copytree(ROOT / "frozen", target)
            key = target / "suite/gold.jsonl"
            records = audit_inputs.lines(key)
            row = next(r for r in records if r["status"] == "answer" and r["citations"] == ["SVP-861"])
            row["citations"] = ["SVP-672"]
            key.write_bytes(b"".join(audit_inputs.canonical(r) + b"\n" for r in records))
            with self.assertRaisesRegex(ValueError, "reference disagrees"):
                audit_inputs.audit(target)

    def test_equal_totals_cannot_conceal_interchanged_verdicts(self):
        with TemporaryDirectory() as tmp:
            result = Path(tmp) / "scores"
            shutil.copytree(ROOT / "results", result)
            output = result / "cases.jsonl"
            rows = audit_inputs.lines(output)
            candidates = [r for r in rows if r["run"] == 1 and r["lang"] == "cs"
                          and not r["failure"] and not r["unsupported_number"]]
            positive = next(r for r in candidates if r["passed"])
            negative = next(r for r in candidates if not r["passed"])
            positive["passed"], negative["passed"] = False, True
            output.write_bytes(b"".join(audit_inputs.canonical(r) + b"\n" for r in rows))
            with self.assertRaisesRegex(ValueError, "changed verdict"):
                audit.analyze(result)

    def test_wrong_assignment_pin_never_launches_a_process(self):
        with TemporaryDirectory() as tmp, patch.object(collect, "launch") as launch:
            with self.assertRaisesRegex(ValueError, "different assignment"):
                collect.collect(ROOT / "frozen", "0" * 64, Path(tmp) / "work", check=False)
            launch.assert_not_called()

    def test_changed_raw_reply_and_session_chain_are_rejected(self):
        plan = json.loads((ROOT / "frozen/plan.json").read_bytes())
        cases = audit_inputs.audit(ROOT / "frozen")
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "study"
            for name in ("original", "frozen", "weights"):
                shutil.copytree(ROOT / name, target / name)
            shutil.copyfile(ROOT / "model.py", target / "model.py")
            receipt = target / "original/window-receipt.json"
            data = json.loads(receipt.read_bytes())
            data["last_start"] = "1" * 64
            receipt.write_bytes(audit_inputs.canonical(data))
            with patch.object(audit, "ROOT", target):
                with self.assertRaisesRegex(ValueError, "attempt sequence"):
                    audit.returned("window", cases, plan, 1)
                path = target / "original/gru/responses.jsonl"
                path.write_bytes(path.read_bytes().replace(b"SVP-672", b"SVP-861", 1))
                with self.assertRaisesRegex(ValueError, "submission mismatch"):
                    audit.returned("gru", cases, plan, 2)

    def test_archived_counts_and_failures_match_across_the_two_implementations(self):
        results = audit.analyze(ROOT / "results")
        self.assertEqual(audit_inputs.canonical(results) + b"\n", (ROOT / "results/recount.json").read_bytes())
        self.assertEqual(results["paired"], dict(both=23, neither=15, window_only=5, gru_only=5,
                                                new_unsupported=2, resolved_unsupported=2))
        self.assertEqual([results[k]["counts"]["invalid"] for k in spec.READERS], [1, 2])


if __name__ == "__main__":
    unittest.main()
