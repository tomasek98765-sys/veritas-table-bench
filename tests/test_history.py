"""The compatibility check must recover predictions and challenge the archived scores."""

import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import check_history, replay
from veritas.archive import REPORT_VERSIONS
from veritas.protocol import encoded


class HistoryTests(unittest.TestCase):
    def test_selection_inventory_and_versions(self):
        self.assertEqual(tuple(check_history.MANIFESTS), REPORT_VERSIONS[REPORT_VERSIONS.index("0.3.0"):-1])
        for bad in ([], ["../../tertiary"], ["0.9.0", "0.9.0"]):
            with self.assertRaisesRegex(ValueError, "select"):
                check_history.check(Path("."), bad)
        fixtures = [dict(version="0.9.0", cases=[{}] * n, runs=[{}] * m) for n, m in check_history.COUNTS]
        data = check_history.MARKER + encoded(fixtures) + b"</script>"
        self.assertEqual(check_history.reports(data, "0.9.0"), fixtures)
        for modified in (b"", data * 2, data[:-1], data.replace(b"0.9.0", b"2.0.0", 1),
                         check_history.MARKER + encoded(fixtures[:-1]) + b"</script>",
                         check_history.MARKER + b'[{"a":1,"a":2}]</script>'):
            with self.assertRaises(ValueError):
                check_history.reports(modified, "0.9.0")

    def test_changed_verdict_and_missing_prediction_do_not_pass_replay(self):
        report = dict(replay.comparison("challenge"), version="0.3.0")
        with TemporaryDirectory() as work:
            folder = Path(work)
            self.assertEqual(check_history.rescore(report, "challenge", folder), 60)
            for field in ("passed", "prediction"):
                modified = copy.deepcopy(report)
                item = next(iter(modified["runs"][0]["items"].values()))
                if field == "passed":
                    item["passed"] = not item["passed"]
                else:
                    del item["prediction"]
                with self.assertRaises(ValueError):
                    check_history.rescore(modified, "challenge", folder)
