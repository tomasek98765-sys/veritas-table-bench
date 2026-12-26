"""Verify the assignment handoff with ordinary, malformed and substituted local submissions."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools import assign, lab_project, return_app, return_check
from veritas import study_plan
from veritas.protocol import Study, digest, encoded, suites
from veritas.study import example, example_system
from veritas.submission import Submission


class ReturnCheck(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        suite = lab_project._suite(self.root, lab_project.SAMPLE)
        study = Study.create(suites(str(suite)))
        self.packet = study.packet
        plan = study_plan.create(study, [example_system("id"), example_system("both")], [], None)
        fingerprint = study_plan.write(self.root, plan)
        self.assignment = self.root / "private"
        self.pin = assign.issue(study, self.root / "plan.json", fingerprint, 1, self.assignment)
        self.submit = self.root / "two-files"
        self.submit.mkdir()
        self.original = example(self.packet, "id")
        self.original.write(self.submit)

    def alternative(self, rows=None, method="id"):
        other = self.root / "alternative"
        other.mkdir()
        if rows is None:
            run = example(self.packet, method)
        else:
            run = Submission.create(self.packet, self.original.system, rows)
        run.write(other)
        return other

    def test_receipt_prior_to_scoring_never_contains_labels_or_attempt_text(self):
        folder = self.root / "check"
        pin, info = return_check.check(self.assignment, self.pin, self.submit, folder)
        raw = (folder / "return.json").read_bytes()
        self.assertEqual(digest(raw), pin)
        self.assertEqual(info, json.loads(raw))
        self.assertEqual(info["count"], 24)
        self.assertEqual(info["reader"], 1)
        self.assertEqual(info["outcomes"]["response"], 24)
        self.assertEqual(info["invalid"], 0)
        for key in ("run.json", "responses.jsonl"):
            self.assertEqual(info[key.split(".")[0] + "_sha256"], digest((self.submit / key).read_bytes()))
        for text in ("Olše", "K-22", "ID only", "private", "q-", "passed", "wrong", "citations", "12.5"):
            self.assertNotIn(text.encode(), raw)
        self.assertEqual(return_check.inspect(self.assignment, self.pin, self.submit, expected=pin), (pin, info))

    def test_otherwise_valid_replacement_including_whitespace_is_rejected(self):
        original, _ = return_check.inspect(self.assignment, self.pin, self.submit)
        rows = list(self.original.responses.values())
        rows[-1]["output"] += " "
        substitute = self.alternative(rows)
        new, record = return_check.inspect(self.assignment, self.pin, substitute)
        self.assertEqual(record["invalid"], 0)
        self.assertNotEqual(original, new)
        out = self.root / "rejected"
        with self.assertRaisesRegex(ValueError, "independently recorded"):
            return_check.check(self.assignment, self.pin, substitute, out, expected=original)
        self.assertFalse(out.exists())

    def test_assignment_identifies_position_and_actual_settings(self):
        with self.assertRaisesRegex(ValueError, "assignment differs"):
            return_check.inspect(self.assignment, "a" * 64, self.submit)
        other = self.alternative(method="both")
        with self.assertRaisesRegex(ValueError, "declared identity"):
            return_check.inspect(self.assignment, self.pin, other)
        pin, _ = return_check.inspect(self.assignment, self.pin, self.submit)
        path = self.assignment / "assignment.json"
        data = json.loads(path.read_bytes())
        data["reader"] = 2
        path.write_bytes(encoded(data) + b"\n")
        with self.assertRaisesRegex(ValueError, "return differs"):
            return_check.inspect(self.assignment, digest(path.read_bytes()), self.submit, expected=pin)

    def test_extra_file_or_unsafe_destination_refused(self):
        for folder in (self.assignment, self.submit):
            with self.assertRaisesRegex(ValueError, "outside"):
                return_check.check(self.assignment, self.pin, self.submit, folder / "wrong")
            self.assertFalse((folder / "wrong").exists())
            sidecar = folder / "details.json"
            sidecar.touch()
            with self.assertRaises(ValueError):
                return_check.inspect(self.assignment, self.pin, self.submit)
            sidecar.unlink()

    def test_standalone_program_preserves_failures_and_is_data_free(self):
        rows = list(self.original.responses.values())
        rows[0].update(output="private-output")
        rows[1].update(outcome="timeout", output=None)
        rows[2].update(output=encoded(dict(id=rows[2]["id"], status="abstain", value=None,
                                           unit=None, citations=[])).decode())
        rows[3].update(output=rows[4]["output"])
        rows[5].update(output="")
        folder = self.alternative(rows)
        actual = (folder / "responses.jsonl").read_bytes()
        kit = self.root / return_app.PROGRAM
        kit.write_bytes(return_app.build())
        self.assertEqual(kit.read_bytes(), return_app.build())
        with ZipFile(kit) as package:
            self.assertTrue(all(n == "LICENSE" or n.endswith(".py") for n in package.namelist()))
            self.assertFalse(any("lab" in n or "study_metrics" in n or "gold" in n for n in package.namelist()))
        args = [sys.executable, "-IBS", str(kit), "--assignment", str(self.assignment),
                "--assignment-sha256", self.pin, "--run", str(folder)]
        output = self.root / "receipt"
        check = subprocess.run([*args, "--out", str(output), "--fail-on-invalid"],
                               capture_output=True, cwd=self.root)
        self.assertEqual(check.returncode, 1, check.stderr)
        receipt = (output / "return.json").read_bytes()
        data = json.loads(receipt)
        self.assertEqual((data["count"], data["invalid"], data["abstained"]), (24, 4, 1))
        self.assertEqual(data["failures"], {"empty": 1, "invalid_format": 1, "timeout": 1, "wrong_id": 1})
        self.assertNotIn(b"private-output", check.stdout + check.stderr + receipt)
        self.assertIn(digest(receipt).encode(), check.stdout)
        self.assertEqual((folder / "responses.jsonl").read_bytes(), actual)
        other = subprocess.run([*args, "--sha256", digest(receipt)], capture_output=True, cwd=self.root)
        self.assertEqual(other.returncode, 0, other.stderr)
        cz = subprocess.run([sys.executable, "-BS", *args[2:], "--lang", "cs", "--sha256", digest(receipt)],
                            cwd=self.root, capture_output=True,
                            env={**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONPATH": ""})
        self.assertEqual((cz.returncode, cz.stderr), (0, b""))
        self.assertIn("pokusů 24", cz.stdout.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
