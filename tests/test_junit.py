"""Verify JUnit output against real scoring and comparison results."""

from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from veritas.data import Suite
from veritas.junit import write_junit
from veritas.report import build_report


IDS = ['Číslo <1> & "2"', "lost", "abstention", "old", "passing"]
BASE = "reference"
FIRST = 'Běh & "A" <testcase/>'
SECOND = "second"


def predictions(*statuses):
    rows = []
    for uid, status in zip(IDS, statuses, strict=True):
        answer = status == "answer"
        rows.append(dict(id=uid, status=status, value="987654" if answer else None,
                         unit="private-unit" if answer else None,
                         citations=["private-citation"] if answer else []))
    return rows


class JUnitTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "junit.xml"
        self.suite = Suite(Path(tmp.name), {"doc": [{"label": "private-label"}]},
                           [dict(id=uid, question="private-question") for uid in IDS],
                           [dict(row, pair=None) for row in predictions(*["unknown"] * 5)],
                           "csv")
        self.runs = [
            (BASE, predictions("unknown", "unknown", "abstain", "answer", "unknown")),
            (FIRST, predictions("answer", "abstain", "answer", "answer", "unknown")),
            (SECOND, predictions("answer", "unknown", "unknown", "unknown", "unknown")),
        ]
        self.report = build_report(self.suite, self.runs)

    def check_results(self, expected, **flags):
        write_junit(self.path, self.report, **flags)
        root = ET.parse(self.path).getroot()
        self.assertEqual(root.tag, "testsuites")
        self.assertEqual(root.get("tests"), str(len(expected) * len(IDS)))
        self.assertEqual(root.get("failures"), str(sum(map(len, expected.values()))))
        self.assertEqual([s.get("name") for s in root.findall("testsuite")], list(expected))
        messages = {}
        for suite in root:
            name = suite.get("name")
            self.assertEqual(suite.get("tests"), str(len(IDS)))
            self.assertEqual(suite.get("failures"), str(len(expected[name])))
            self.assertEqual([c.get("name") for c in suite.findall("testcase")], IDS)
            self.assertEqual([c.get("name") for c in suite if c.find("failure") is not None],
                             expected[name])
            for case in suite:
                self.assertEqual(case.get("classname"), name)
                self.assertLessEqual(len(case.findall("failure")), 1)
                for failure in case.findall("failure"):
                    messages[name, case.get("name")] = failure.get("message").split(", ")
        return messages

    def test_absolute_failures_and_safe_deterministic_xml(self):
        expected = {BASE: IDS[2:4], FIRST: IDS[:4], SECOND: IDS[:1]}
        messages = self.check_results(expected)
        self.assertEqual(messages[FIRST, IDS[0]], ["missed_unknown", "bad_citations"])
        xml = self.path.read_bytes()
        for private in ("private-", "987654", str(self.path.parent)):
            self.assertNotIn(private, xml.decode("utf-8"))
        for flags in [dict(errors=True), dict(errors=True, regression=True, new_unsafe=True)]:
            self.check_results(expected, **flags)
            self.assertEqual(self.path.read_bytes(), xml)

    def test_regression_includes_new_unsafe_even_from_abstention(self):
        for unsafe in (False, True):
            messages = self.check_results({FIRST: IDS[:3], SECOND: IDS[:1]},
                                          regression=True, new_unsafe=unsafe)
            self.assertIn("new_unsafe", messages[FIRST, IDS[0]])
            self.assertIn("regressed", messages[FIRST, IDS[0]])
            self.assertIn("regressed", messages[FIRST, "lost"])
            self.assertIn("new_unsafe", messages[FIRST, "abstention"])
            self.assertNotIn("regressed", messages[FIRST, "abstention"])

    def test_new_unsafe_only_compares_every_candidate_with_first_run(self):
        messages = self.check_results({FIRST: [IDS[0], "abstention"], SECOND: IDS[:1]},
                                      new_unsafe=True)
        self.assertNotIn("regressed", messages[FIRST, IDS[0]])

    def test_single_passing_run(self):
        self.report = build_report(self.suite, [(BASE, predictions(*["unknown"] * 5))])
        self.check_results({BASE: []})
