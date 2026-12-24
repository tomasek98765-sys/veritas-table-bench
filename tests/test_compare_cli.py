"""End-to-end regression gates, replay compatibility and atomic CI outputs."""

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from veritas.cli import main


class CompareCLITests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.demo = self.root / "two rules"
        self.call("demo", "--suite", "stress", "--out", self.demo)

    def call(self, *args, status=0):
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream), contextlib.redirect_stdout(stream):
            result = main(list(map(str, args)))
        self.assertEqual(result, status, stream.getvalue())
        return stream.getvalue()

    def compare(self, *flags, out="compared", status=0):
        path = self.root / out
        result = self.call("compare", self.demo, self.demo / "report.json", "--suite", "stress",
                           "--base-run", "ID i název", "--candidate-run", "Pouze ID",
                           "--out", path, *flags, status=status)
        return path, result

    def test_accuracy_can_rise_even_when_new_unsafe_gate_fails(self):
        path, summary = self.compare("--junit", "--fail-on-new-unsafe", status=1)
        report = json.loads((path / "report.json").read_text(encoding="utf-8"))
        self.assertEqual([r["summary"]["passed"] for r in report["runs"]], [52, 72])
        delta, = report["changes"]
        self.assertEqual([len(delta[k]) for k in ("fixed", "regressed", "new_unsafe")],
                         [47, 27, 90])
        self.assertIn("90 newly unsafe", summary)
        self.assertIn(delta["new_unsafe"][0], summary)
        self.assertNotIn(delta["new_unsafe"][5], summary.split("Newly unsafe: ")[1].splitlines()[0])
        root = ET.parse(path / "junit.xml").getroot()
        self.assertEqual(root.get("tests"), "320")
        failures = [item.get("name") for item in root.findall(".//testcase[failure]")]
        self.assertEqual(failures, delta["new_unsafe"])
        self.assertTrue((path / "report.html").is_file())
        self.assertEqual((path / "predictions-1.jsonl").read_bytes(),
                         (self.demo / "predictions-2.jsonl").read_bytes())

    def test_absolute_and_comparative_checks_use_their_own_denominators(self):
        for i, (flags, count, status) in enumerate([
            ([], 516, 0), (["--fail-on-errors"], 516, 1),
            (["--fail-on-regression", "--fail-on-errors"], 516, 1),
            (["--fail-on-regression"], None, 1),
        ]):
            path, _ = self.compare("--junit", *flags, status=status, out=str(i))
            xml = ET.parse(path / "junit.xml").getroot()
            if count is None:
                report = json.loads((path / "report.json").read_text(encoding="utf-8"))
                diff, = report["changes"]
                count = len(set(diff["new_unsafe"]) | set(diff["regressed"]))
                self.assertEqual(xml.get("tests"), "320")
            else:
                self.assertEqual(xml.get("tests"), "640")
            self.assertEqual(xml.get("failures"), str(count))

    def test_single_run_archives_with_same_name_and_legacy_version(self):
        paths = []
        for i in (1, 2):
            dest = self.root / str(i)
            self.call("score", "--suite", "stress", "--run", f"reader={self.demo}/predictions-{i}.jsonl",
                      "--out", dest, "--junit", "--track", "text")
            self.assertEqual(ET.parse(dest / "junit.xml").getroot().get("tests"), "320")
            paths.append(dest / "report.json")
        old = json.loads(paths[0].read_text(encoding="utf-8"))
        old["version"] = "0.2.0"
        old["runs"][0]["summary"]["passed"] = 320
        paths[0].write_text(json.dumps(old), encoding="utf-8")
        saved = paths[0].read_bytes()
        dest = self.root / "result"
        self.call("compare", *paths, "--suite", "stress", "--out", dest,
                  "--fail-on-new-unsafe", "--junit")
        report = json.loads((dest / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["track"], "text")
        self.assertEqual([r["name"] for r in report["runs"]], ["1 · reader", "2 · reader"])
        self.assertEqual(report["runs"][0]["summary"]["passed"], 72)
        self.assertEqual(len(report["changes"][0]["resolved_unsafe"]), 90)
        self.assertEqual(ET.parse(dest / "junit.xml").getroot().get("failures"), "0")
        self.assertEqual(paths[0].read_bytes(), saved)
        self.call("compare", *paths, "--suite", "stress", "--out", dest, status=2)

    def test_invalid_or_incompatible_archives_leave_no_output(self):
        other = self.root / "structured"
        self.call("demo", "--suite", "stress", "--track", "structured", "--out", other)
        for source, options, expected in [
            (self.demo, [], "multiple runs"),
            (self.demo, ["--base-run", "absent"], "unknown run"),
            (other, ["--base-run", "Pouze ID", "--candidate-run", "Pouze ID"], "track"),
            (self.root / "missing", ["--base-run", "Pouze ID"], "missing"),
        ]:
            dest = self.root / "invalid"
            log = self.call("compare", self.demo, source, "--suite", "stress",
                            *options, "--out", dest, status=2)
            self.assertIn(expected, log)
            self.assertFalse(dest.exists())

    def test_xml_failure_never_publishes_a_partial_directory(self):
        with patch("veritas.junit.write_junit", side_effect=OSError("write failed")):
            path, message = self.compare("--junit", status=2)
        self.assertIn("write failed", message)
        self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
