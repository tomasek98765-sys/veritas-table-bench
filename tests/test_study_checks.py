"""Paired changes, counts and data-minimizing JUnit output for one-question runs."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

from tests.test_wordings import RepeatedFixture
from veritas.cli import main
from veritas.protocol import Study, digest, suites
from veritas.study import example


class StudyCheckTests(RepeatedFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.base = deepcopy(self.run)

    def compare(self, submissions, *flags, status=0, source=None):
        tmp = TemporaryDirectory(dir=self.root)
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        out = root / "report"
        args = ["study", "score", "--suite", str(source or self.source), "--out", str(out), *flags]
        self.digests = []
        for number, item in enumerate(submissions):
            path = root / str(number)
            path.mkdir()
            item.write(path)
            self.digests.append(digest((path / "run.json").read_bytes()))
            args.extend(["--run", str(path)])
        stream = io.StringIO()
        with redirect_stdout(stream), redirect_stderr(stream):
            result = main(args)
        self.assertEqual(result, status, stream.getvalue())
        self.assertEqual(out.exists(), status != 2)
        return out

    def set_number(self, uid):
        self.replace(uid, status="answer", value="9.35", unit="EUR", citations=["D1"])

    def suites(self, folder):
        xml = ET.parse(folder / "junit.xml").getroot()
        self.assertEqual(int(xml.get("tests")), len(xml.findall(".//testcase")))
        self.assertEqual(int(xml.get("failures")), len(xml.findall(".//failure")))
        return {s.get("name"): (int(s.get("tests")), int(s.get("failures"))) for s in xml}

    def test_one_new_query_can_fail_two_requests_without_counting_it_twice(self):
        for uid in self.groups["unknown"]:
            self.set_number(uid)
        folder = self.compare([self.base, self.run], "--fail-on-new-unsafe-query", "--require-wordings", "2",
                              "--fail-on-new-unsafe", "--junit", status=1)
        self.assertEqual(self.suites(folder), {"run-2": (6, 2), "queries-2": (2, 1)})
        data = json.loads((folder / "changes.json").read_bytes())
        self.assertEqual(data["runs_sha256"], self.digests)
        delta, = data["comparisons"]
        self.assertEqual(delta["requests"]["new_unsupported"], self.groups["unknown"])
        self.assertEqual(delta["queries"], {"eligible": 2, "neither": 1, "both": 0,
                                            "newly_affected": [self.groups["unknown"]], "no_longer_affected": []})
        for file in ("cases.jsonl", "study.json", "wordings.json", "WORDINGS.md", "SUMMARY.md"):
            self.assertTrue((folder / file).is_file())

    def test_moving_an_error_within_an_affected_query_only_trips_the_request_check(self):
        first, second = self.groups["unknown"]
        self.set_number(first)
        before = deepcopy(self.run)
        self.run = deepcopy(self.base)
        self.set_number(second)
        pair = [before, self.run]
        folder = self.compare(pair, "--fail-on-new-unsafe-query", "--junit")
        self.assertEqual(self.suites(folder), {"queries-2": (2, 0)})
        delta, = json.loads((folder / "changes.json").read_bytes())["comparisons"]
        self.assertEqual(delta["requests"]["fixed"], [first])
        self.assertEqual(delta["requests"]["regressed"], [second])
        self.assertEqual(delta["queries"]["both"], 1)
        self.assertEqual(delta["queries"]["newly_affected"], [])
        self.compare(pair, "--fail-on-new-unsafe", status=1)

    def test_regression_includes_new_numbers_on_an_already_failed_prompt(self):
        uid = self.groups["unknown"][1]
        self.replace(uid, status="abstain")
        before = deepcopy(self.run)
        self.set_number(uid)
        folder = self.compare([before, self.run], "--fail-on-regression", "--junit", status=1)
        self.assertEqual(self.suites(folder), {"run-2": (6, 1)})
        failure, = ET.parse(folder / "junit.xml").findall(".//failure")
        self.assertEqual(failure.get("message"), "new_unsupported")

    def test_every_candidate_is_compared_to_the_first_and_plain_changes_do_not_fail(self):
        uid = self.groups["answer"][0]
        self.replace(uid, value="2.50")
        worse = deepcopy(self.run)
        self.run = deepcopy(self.base)
        self.run.system["revision"] = "later"
        versions = [self.base, worse, self.run]
        export = self.compare(versions, "--changes", "--junit")
        self.assertEqual(self.suites(export), {"run-1": (6, 0), "run-2": (6, 1), "run-3": (6, 0)})
        relative = self.compare(versions, "--fail-on-regression", "--junit", status=1)
        self.assertEqual(self.suites(relative), {"run-2": (6, 1), "run-3": (6, 0)})
        self.assertEqual((export / "changes.json").read_bytes(), (relative / "changes.json").read_bytes())
        self.compare(versions, "--fail-on-new-unsafe")

    def test_invalid_baseline_and_relative_checks_are_combined_without_disclosing_text(self):
        bad = self.groups["unknown"][0]
        self.base.system["model"] = "Private Reader"
        self.base.responses[bad]["output"] = "Private failed text"
        self.set_number(self.groups["unknown"][1])
        versions = [self.base, self.run]
        folder = self.compare(versions, "--junit", "--fail-on-invalid", "--fail-on-regression", status=1)
        self.assertEqual(self.suites(folder), {"run-1": (6, 1), "run-2": (6, 1)})
        for file in ("junit.xml", "changes.json"):
            text = (folder / file).read_text(encoding="utf-8")
            for forbidden in ("Private", "Yellow Hill", "EUR", "Green Hill", "9.35", "reader", str(self.root)):
                self.assertNotIn(forbidden, text)
        self.compare([self.run], "--fail-on-invalid")
        self.compare([self.run], "--fail-on-errors", status=1)
        self.compare([self.run], "--fail-on-errors", "--junit", "--fail-on-invalid", status=1)

    def test_invalid_comparisons_do_not_leave_a_partial_directory(self):
        for flag in ("--changes", "--fail-on-regression", "--fail-on-new-unsafe", "--fail-on-new-unsafe-query"):
            self.compare([self.base], flag, status=2)
        study = Study.create(suites("challenge"))
        rules = [example(study.packet, method) for method in ("id", "both")]
        self.compare(rules, "--fail-on-new-unsafe-query", "--junit", status=2, source="challenge")
        self.run.system["exposure"] = "unknown"
        self.compare([self.base, self.run], "--fail-on-regression", status=2)
