"""Rehearse the operator workflow with synthetic review records and two declared software fixtures."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tests.test_key_review import decisions
from tools import assigned_reader, key_review, value_cases, value_probe, value_probe_demo
from veritas.protocol import Study, digest, encoded, suites

PRACTICE = ('id,label,value,unit\r\n"A)1","Zelený, černý",0.0007,kg\r\nA2,Oranžová,53,kg\r\n'
            'A3,Jedle,52.10,kg\r\nA4,Bříza,-4.3,kg\r\nA5,Zelí,52.1,kg\r\n').encode("utf-8-sig")


def cli(*args, expected=0, function=value_probe.main):
    out = StringIO()
    with redirect_stdout(out), redirect_stderr(out):
        try:
            code = function([str(a) for a in args])
        except SystemExit as exc:
            code = exc.code
    if code != expected:
        raise AssertionError(out.getvalue())
    return out.getvalue()


def scripted(prompt, copy):
    payload = json.loads(prompt.splitlines()[-1])
    question, = payload["questions"]
    prediction = value_probe_demo._answer(question, payload["rows"], copy)
    return encoded(prediction).decode()


class TableWorkflow(unittest.TestCase):
    def test_separate_practice_then_simulated_review_assignment_collection_and_ci_failure(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            dev = folder / "earlier"
            value_cases.build(PRACTICE, dev)
            table, prep = folder / "fictional.csv", folder / "prepared"
            table.write_bytes(value_probe_demo.TABLE)
            cli("prepare", "--table", table, "--lang", "cs", "--out", prep)
            suite = Study.create(suites(str(prep / "suite")))
            # This positive test simulates serialization. It is never a review by another person.
            fixture = folder / "simulated-review.json"
            fixture.write_bytes(encoded(decisions(suite)))
            cli("check", "--suite", prep / "suite", "--review", fixture, "--out", folder / "match",
                function=key_review.main)
            systems = value_probe_demo.systems()
            specs, plan = [], folder / "registration"
            for n, system in enumerate(systems):
                spec = folder / f"s{n}.json"
                spec.write_bytes(encoded({k: v for k, v in system.items() if k != "date"}))
                specs.extend(["--system", spec])
            common = ["--table", table, "--disjoint-from", dev]
            output = cli("plan", *common, *specs, "--key-review", fixture, "--out", plan)
            pin = digest((plan / "value-plan.json").read_bytes())
            self.assertIn(pin, output)
            detail = ["--plan", plan, "--sha256", pin]
            cli("check", *common, *detail)
            # Even a correct table cannot be scored under a different development declaration.
            cli("check", "--table", table, *detail, expected=2)
            submissions = []
            for n, system in enumerate(systems, 1):
                assignment = plan / "registration" / f"reader-{n}"
                expected = digest((assignment / "assignment.json").read_bytes())
                self.assertIn(expected, output)
                options = dict(system=system, expected_sha256=expected)
                ready = assigned_reader.preflight(assignment, **options)
                self.assertEqual((ready.reader, ready.count), (n, 96))
                logs = folder / f"private-{n}"
                seen = []

                def respond(prompt, copy=(n == 2)):
                    seen.append(digest(prompt.encode()))
                    return scripted(prompt, copy)

                partial = assigned_reader.run(assignment, logs, respond, limit=7, **options)
                self.assertEqual(partial.recorded, 7)
                complete = assigned_reader.run(assignment, logs, respond, resume=True, **options)
                self.assertEqual((complete.recorded, complete.added, complete.pending), (96, 89, None))
                self.assertEqual(len(seen), len(set(seen)))
                self.assertEqual(len(seen), 96)
                submissions.extend(["--run", logs / "collection/submission"])
            scored = folder / "scored"
            cli("score", *common, *detail, *submissions, "--out", scored, "--inspect", "en",
                "--fail-on-follow", expected=1)
            report = json.loads((scored / "value-check.json").read_bytes())
            self.assertEqual([row["strict_passed"] for row in report["readers"]], [96, 80])
            self.assertTrue(report["practice"])
            self.assertTrue((scored / "Inspect.html").exists())
            self.assertEqual(value_probe.gate(report, fail_on_unsupported=True), 0)
            self.assertEqual(value_probe.gate(report, require_exact=True), 1)
            self.assertEqual(value_probe.gate({"readers": [report["readers"][0]]}, require_exact=True), 0)
            self.assertTrue((plan / "registration/key-review.json").is_file())
            self.assertEqual({f.name for f in assignment.iterdir()}, {"assignment.json", "Reader.zip"})
