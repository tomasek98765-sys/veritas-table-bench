"""Run the shipping zip application with only the Python standard library."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools.world.portable import PROGRAM, program
from veritas.protocol import digest, encoded
from veritas.world import trial, trial_cli
from tests.test_prompt_trial import complete
from tests.test_world_local import mock


class PortableTrials(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.work = Path(t.name) / "Veritas Ž"
        self.work.mkdir()
        (self.work / PROGRAM).write_bytes(program())

    def call(self, *args, status=0, **options):
        proc = subprocess.run([sys.executable, "-IBS", "-X", "utf8", PROGRAM, *map(str, args)],
                              cwd=self.work, capture_output=True, timeout=60, **options)
        self.assertEqual(proc.returncode, status, proc.stderr)
        return proc.stdout.decode("utf-8")

    @unittest.skipUnless(os.name == "posix", "requires POSIX file modes")
    def test_owner_only_inputs_journals_and_reports_with_permissive_mask(self):
        prior = self.work.stat().st_mode
        self.call("guide", "--demo", "--language", "cs", "--out", "guide", umask=0o022)
        self.call("trial", "--demo", "--language", "cs", "--out", "trial", umask=0)
        with mock() as server:
            self.call("run-local", "trial/test.json", "--engine", "ollama", "--model", "local",
                      "--port", server.server_port, "--out", "run", umask=0)
        self.call("diagnose", "run/result/test.json", "--out", "review", umask=0o022)
        self.assertEqual(self.work.stat().st_mode, prior)
        for folder in ("guide", "trial", "run", "review"):
            path = self.work / folder
            for entry in [path, *path.rglob("*")]:
                with self.subTest(path=entry.relative_to(self.work)):
                    self.assertEqual(entry.stat().st_mode & 0o777, 0o700 if entry.is_dir() else 0o600)

    def test_enter_recheck_and_repeat_from_fresh_storage(self):
        text = self.call("trial", "--demo", "--language", "cs", "--mode", "stress", "--out", "plan")
        entry = self.work / "plan/test.json"
        plan, _ = trial.restore(entry.read_bytes())
        self.assertIn(plan.pin, text)
        self.assertEqual(len(plan.base.cases), 12)
        runs = complete(plan, "")
        runs[1]["replies"][0]["output"] = "PRIVATE_STORAGE"
        for label, arm, run in zip("AB", plan.arms, runs, strict=True):
            self.assertEqual((self.work / f"plan/reader/{label}.jsonl").read_bytes(), arm.requests())
            (self.work / (label + ".jsonl")).write_bytes(b"".join(encoded(a) + b"\n" for a in run["replies"]))
        cmd = ["diagnose", entry, "--requests-sha256", plan.pin, "--out", "done", "--answers"]
        self.call(*cmd, "B.jsonl", "A.jsonl", status=2)
        self.assertFalse((self.work / "done").exists())
        self.assertNotIn("PRIVATE_STORAGE", self.call(*cmd, "A.jsonl", "B.jsonl"))
        raw = trial.save(plan, runs)
        for name, body in trial_cli.files(raw).items():
            self.assertEqual((self.work / "done" / name).read_bytes(), body)
        self.call("gate", "done/test.json", "--max-new-unsupported", 0, "--max-regressions", 0,
                  "--out", "checks", status=1)
        self.assertNotIn(b"PRIVATE_STORAGE", (self.work / "checks/junit.xml").read_bytes())
        self.call("trial", "--test", "done/test.json", "--failures", "B", "--compare", "--out", "repeat")
        retry = (self.work / "repeat/test.json").read_bytes()
        redo, _ = trial.restore(retry)
        self.assertEqual(redo.targets, [plan.base.cases[0]["id"]])
        self.assertEqual(redo.notes, plan.notes[::-1])
        self.assertNotIn(b"PRIVATE_STORAGE", retry)

    def test_local_command_resume_and_pinned_offline_replay(self):
        self.call("trial", "--demo", "--language", "en", "--out", "trial")
        test = "trial/test.json"
        for engine in ("ollama", "lm-studio"):
            with mock() as server:
                command = ["run-local", test, "--engine", engine, "--model", "local", "--port",
                           server.server_port, "--json-schema", "--out", engine]
                self.assertIn("6 planned calls", self.call(*command[:-2], "--check-only"))
                self.assertEqual(server.posts, [])
                self.assertFalse((self.work / engine).exists())
                self.call(*command, "--check-only", status=2)
                self.call(*command, "--limit", 1)
                self.assertEqual(len(server.posts), 1)
                self.call(*command, "--resume")
                self.assertEqual(len(server.posts), 6)
            dest = self.work / engine / "result"
            pin = digest((dest / "receipt.json").read_bytes())
            self.call("verify-local", test, engine, "--receipt-sha256", "9" * 64, status=2)
            self.assertIn(pin, self.call("verify-local", test, engine, "--receipt-sha256", pin))
            self.assertEqual([x["scores"]["invalid"] for x in json.loads(
                (dest / "metrics.json").read_bytes())["runs"]], [[3, 3], [3, 3]])
