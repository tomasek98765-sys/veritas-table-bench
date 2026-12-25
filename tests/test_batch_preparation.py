"""Offline export and verification. The local rule is never a measured provider run."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools import assign, batch_input, batch_responses, package_operator
from veritas import study_plan
from veritas.protocol import Requests, Study, digest, encoded, suites
from veritas.study import example
from veritas.submission import CONDITIONS, Submission
from .test_batch_responses import MODEL, REVISION, SECRET, lines, result

ROOT = Path(__file__).resolve().parents[1]
SIGNAL = ROOT / "experiments/signal48/frozen/Signal-48.zip"


class PrepareBatch(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "Měření"
        self.root.mkdir()
        self.out = self.root / "prepared"
        self.packet = Requests.load(SIGNAL)
        self.plan = dict(kind="generative", provider="OpenAI", model=MODEL, revision=REVISION,
                         interface=batch_input.INTERFACE, exposure="public", conditions=CONDITIONS,
                         parameters=dict(max_output_tokens=220, temperature=0.0, top_p=1.0,
                                         reasoning_effort="low", seed="not-applicable"))
        self.undated = self.root / "plan.json"
        self.undated.write_bytes(encoded(self.plan))
        self.system = self.root / "system.json"
        self.system.write_bytes(encoded(dict(self.plan, date="2026-03-19")))
        self.kw = dict(packet=SIGNAL, requests_sha256=self.packet.sha256, system_path=self.undated)

    def test_exact_input_and_minimal_receipt(self):
        with patch("socket.socket", side_effect=AssertionError("network call")):
            count, pin = batch_input.prepare(self.out, **self.kw)
            actual = (self.out / "input.jsonl").read_bytes()
            receipt = (self.out / "prepared.json").read_bytes()
            checked = batch_responses.check(SIGNAL, self.packet.sha256, self.system,
                                            self.out / "input.jsonl", preparation_sha256=pin)
        self.assertEqual(count, 48)
        self.assertEqual({p.name for p in self.out.iterdir()}, {"input.jsonl", "prepared.json"})
        self.assertEqual(pin, digest(receipt))
        self.assertEqual(json.loads(receipt), {
            "schema": "veritas-batch-preparation-v1", "count": 48, "requests_sha256": self.packet.sha256,
            "system_plan_sha256": digest(encoded(self.plan) + b"\n"), "batch_input_sha256": digest(actual),
        })
        self.assertNotIn(REVISION.encode(), actual)
        self.assertTrue(actual.endswith(b"\n"))
        for raw, source in zip(actual.splitlines(), self.packet.records, strict=True):
            self.assertEqual(json.loads(raw), {
                "custom_id": source["id"], "method": "POST", "url": "/v1/responses",
                "body": {"model": MODEL, "input": source["prompt"], "store": False,
                         "reasoning": {"effort": "low"}, "temperature": 0.0, "top_p": 1.0,
                         "max_output_tokens": 220}})
            self.assertEqual(checked.mapping[source["id"]], source)
        self.assertEqual(checked.receipt["preparation_sha256"], pin)
        with self.assertRaisesRegex(ValueError, "already exists"):
            batch_input.prepare(self.out, **self.kw)
        self.assertEqual(actual, (self.out / "input.jsonl").read_bytes())

    def test_unknown_settings_omitted_and_system_revision_bound_before_collection(self):
        settings = dict(self.plan["parameters"], temperature=None, top_p=None, reasoning_effort="not-applicable")
        plan = dict(self.plan, parameters=settings, revision=None)
        self.undated.write_bytes(encoded(plan))
        count, pin = batch_input.prepare(self.out, **self.kw)
        source = self.out / "input.jsonl"
        request = json.loads(source.read_bytes().splitlines()[0])
        self.assertEqual(set(request["body"]), {"input", "model", "store", "max_output_tokens"})

        def check(**updates):
            self.system.write_bytes(encoded(dict(plan, date="2026-03-20") | updates))
            return batch_responses.check(SIGNAL, self.packet.sha256, self.system, source, preparation_sha256=pin)

        self.assertEqual(len(check().mapping), count)
        self.assertNotEqual(check().sha256, check(date="2026-03-21").sha256)
        for changes in (dict(revision=REVISION), dict(exposure="trained"),
                        dict(parameters=dict(settings, temperature="not-applicable"))):
            with self.subTest(changed=next(iter(changes))), self.assertRaisesRegex(ValueError, "preparation"):
                check(**changes)
        source.write_bytes(source.read_bytes().replace(b"\n", b"\r\n"))
        with self.assertRaisesRegex(ValueError, "preparation"):
            check()

    def test_reject_changed_plan_invented_fields_and_unregistered_holdout(self):
        for change in (dict(date="2026-03-20"), dict(exposure="unseen"), dict(interface="Other"),
                       dict(parameters=dict(self.plan["parameters"], seed=1)), dict(model="two words"),
                       dict(parameters=dict(self.plan["parameters"], temperature=2.1)),
                       dict(parameters=dict(self.plan["parameters"], reasoning_effort="mistyped")),
                       dict(instructions=SECRET), dict(conditions=dict(CONDITIONS, attempts=2))):
            self.undated.write_bytes(encoded(dict(self.plan, **change)))
            with self.subTest(changed=next(iter(change))), self.assertRaises(ValueError):
                batch_input.prepare(self.out, **self.kw)
            self.assertFalse(self.out.exists())
        self.undated.write_bytes(encoded(self.plan))
        for kw in (dict(self.kw, requests_sha256="0" * 64), dict(self.kw, assignment_sha256="0" * 64),
                   dict(self.kw, assignment=SIGNAL.parent), dict(self.kw, system_path=None)):
            with self.assertRaises(ValueError):
                batch_input.prepare(self.out, **kw)
        self.assertFalse(self.out.exists())

    def test_size_limits_packet_isolation_and_no_partial_output(self):
        for setting in ("MAX_BYTES", "MAX_REQUESTS"):
            with patch.object(batch_input, setting, 1), self.assertRaises(ValueError):
                batch_input.prepare(self.out, **self.kw)
            self.assertFalse(self.out.exists())
        packet = self.root / "packet"
        packet.mkdir()
        self.packet.write(packet)
        with self.assertRaisesRegex(ValueError, "outside"):
            batch_input.prepare(packet / "requests", **dict(self.kw, packet=packet))
        self.assertEqual(Requests.load(packet).sha256, self.packet.sha256)

    def test_invalid_declaration_does_not_log_private_json(self):
        self.undated.write_bytes(b'{"' + SECRET.encode() + b'":0,"' + SECRET.encode() + b'":1}')
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output), self.assertRaises(SystemExit) as failure:
            batch_input.main(["--packet", str(SIGNAL), "--system", str(self.undated), "--requests-sha256",
                              self.packet.sha256, "--out", str(self.out)])
        self.assertEqual(failure.exception.code, 2)
        self.assertNotIn(SECRET, output.getvalue())
        self.assertFalse(self.out.exists())

    def test_isolated_operator_and_locally_wrapped_rule_roundtrip(self):
        archive = package_operator.archive(self.root, "operator", package_operator.operator_runtime())
        with ZipFile(archive) as packed:
            packed.extractall(self.root)
        staged = self.root / "signal.zip"
        staged.write_bytes(SIGNAL.read_bytes())
        command = [sys.executable, "-EBS", "-X", "utf8", "-m", "tools.batch_input", "--packet",
                   str(staged), "--requests-sha256", self.packet.sha256, "--system", str(self.undated),
                   "--out", str(self.out)]
        completed = subprocess.run(command, cwd=self.root / "operator", capture_output=True, timeout=30)
        self.assertEqual(completed.returncode, 0, completed.stderr.decode())
        pin = completed.stdout.decode().split()[-1]
        self.assertEqual(pin, digest((self.out / "prepared.json").read_bytes()))
        check = batch_responses.check(SIGNAL, self.packet.sha256, self.system, self.out / "input.jsonl",
                                      preparation_sha256=pin)
        rule = example(self.packet, "both")
        replies = self.root / "local-fixture.jsonl"
        records = [dict(result(i, rule.responses[key]["output"]), custom_id=key)
                   for i, key in enumerate(check.mapping)]
        replies.write_bytes(lines(records[::-1]))
        folder = self.root / "import"
        receipt = batch_responses.collect(check, check.sha256, [replies], folder)
        self.assertEqual(Submission.load(self.packet, folder / "submission").bytes(), rule.bytes())
        original = digest((folder / "import.json").read_bytes())
        self.assertEqual(batch_responses.verify(check, check.sha256, [replies], folder, original), receipt)
        unpinned = batch_responses.check(SIGNAL, self.packet.sha256, self.system, self.out / "input.jsonl")
        with self.assertRaisesRegex(ValueError, "separately"):
            batch_responses.verify(unpinned, check.sha256, [replies], folder, original)

    def test_operator_uses_only_the_assigned_planned_reader(self):
        study = Study.create(suites("challenge"))
        plan = study_plan.create(study, [self.plan, dict(self.plan, model="second-fixture-only")], [], None)
        planned = self.root / "private-plan"
        planned.mkdir()
        pin = study_plan.write(planned, plan)
        task = self.root / "task"
        assigned = assign.issue(study, planned / "plan.json", pin, 1, task)
        archive = package_operator.archive(self.root, "operator", package_operator.operator_runtime())
        with ZipFile(archive) as packed:
            packed.extractall(self.root)
        operator = self.root / "operator"
        commands = []
        for guide in ("BATCH.md", "BATCH.cs.md"):
            text = (operator / guide).read_text(encoding="utf-8")
            line, = re.findall(r"^python -BS (-m tools\.batch_input .+)$", text, re.M)
            commands.append(shlex.split(line.replace("EXPECTED_DIGEST", assigned)))
        self.assertEqual(commands[0], commands[1])

        def invoke():
            return subprocess.run([sys.executable, "-EBS", "-X", "utf8", *commands[0]],
                                  cwd=operator, capture_output=True, timeout=30)

        first = invoke()
        self.assertEqual(first.returncode, 0, first.stderr.decode())
        content = (self.out / "input.jsonl").read_bytes()
        self.assertNotIn(b"second-fixture-only", content)
        self.assertNotIn(study.references_sha256.encode(), content)
        self.assertEqual(content, batch_input.render(study.packet, self.plan))
        commands[0][-1] = "../other"
        commands[0][commands[0].index(assigned)] = "0" * 64
        self.assertEqual(invoke().returncode, 2)
        self.assertFalse((self.root / "other").exists())
        commands[0][commands[0].index("0" * 64)] = assigned
        (task / "Reader.zip").write_bytes(SIGNAL.read_bytes())
        self.assertEqual(invoke().returncode, 2)
        self.assertFalse((self.root / "other").exists())

    def test_run_the_bilingual_example_locally_with_real_rule_text(self):
        guides = []
        for filename in ("batch-responses.md", "batch-responses.cs.md"):
            text = (ROOT / "docs" / filename).read_text(encoding="utf-8")
            guides.append([shlex.split(line) for line in text.splitlines()
                           if line.startswith("python -BS -m tools.batch_")])
        self.assertEqual(guides[0], guides[1])
        self.assertEqual(len(guides[0]), 4)
        work = self.root / "private"
        work.mkdir()
        (work / "plan.json").write_bytes(self.undated.read_bytes())
        (work / "system.json").write_bytes(self.system.read_bytes())
        rule = example(self.packet, "both")
        # These transport records are test fixtures. They are never evaluated as provider attempts.
        records = [dict(result(i, r["output"]), custom_id=key) for i, (key, r) in enumerate(rule.responses.items())]
        (work / "output.jsonl").write_bytes(lines(records[::-1]))
        pins = {}
        for step, tokens in enumerate(guides[0]):
            bindings = {"private/input.jsonl": "private/prepared/input.jsonl", **pins}
            params = [bindings.get(token, token) for token in tokens[2:]]
            params = [str(self.root / t) if t.startswith(("runs/", "private/")) else t for t in params]
            if step:
                params.extend(["--preparation-sha256", pins["PREPARATION"]])
            run = subprocess.run([sys.executable, "-EBS", "-X", "utf8", *params],
                                 cwd=ROOT, capture_output=True, timeout=30)
            self.assertEqual(run.returncode, 0, run.stderr.decode())
            output = run.stdout.decode()
            if step < 3:
                key, label = (("PREPARATION", "Preparation"), ("CHECK", "Input check"),
                              ("IMPORT", "Import"))[step]
                pins[key], = re.findall(label + r" SHA-256 ([0-9a-f]{64})", output)
            else:
                self.assertIn("48 original attempts", output)
        expected = self.root / "runs/imported/submission"
        self.assertEqual(Submission.load(self.packet, expected).bytes(), rule.bytes())
