"""The quicker command must preserve the discovered suite and fail closed."""
import io
import subprocess
from contextlib import redirect_stdout, redirect_stderr
import unittest
from unittest.mock import patch

from tools import ci_suite


def cases():
    result = []
    for module, count in (("experiments.example", 3), ("tests.test_recheck", 2),
                          ("tests.test_fresh_study", 4), ("tests.future", 1)):
        cls = type("Example", (unittest.TestCase,), {"__module__": module})
        for i in range(count):
            setattr(cls, f"test_{i}", lambda self: None)
            result.append(cls(f"test_{i}"))
    return result


class Distribution(unittest.TestCase):
    def test_exact_disjoint_coverage_including_future_modules(self):
        tests = cases()
        self.assertEqual(list(ci_suite.flatten(unittest.TestSuite([unittest.TestSuite(tests)]))), tests)
        for jobs in range(1, 5):
            groups = ci_suite.split(tests, jobs)
            self.assertEqual(len(groups), jobs)
            self.assertTrue(all(groups))
            self.assertCountEqual([c.id() for g in groups for c in g], [c.id() for c in tests])
            for name in {type(t).__module__ for t in tests}:
                self.assertEqual(sum(any(type(t).__module__ == name for t in group) for group in groups), 1)
            self.assertEqual(ci_suite.identity(groups), ci_suite.identity(ci_suite.split(cases(), jobs)))
            self.assertNotEqual(ci_suite.identity(groups), ci_suite.identity(ci_suite.split(tests[:-1], jobs)))

    def test_empty_or_duplicate_tests_stop_before_launch(self):
        tests = cases()
        for bad in ([], tests + tests[:1]):
            with self.assertRaises(ValueError):
                ci_suite.split(bad, 2)

    def test_changed_discovery_or_failed_child_cannot_turn_green(self):
        with patch.object(unittest.TestLoader, "discover", return_value=unittest.TestSuite(cases())), \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as exc:
                ci_suite.main(["--worker", "0", "--expect", "wrong"])
            self.assertEqual(exc.exception.code, 2)
            with patch.object(ci_suite, "run_worker", side_effect=lambda n, *_:
                              subprocess.CompletedProcess([], n, b"example")) as worker:
                self.assertEqual(ci_suite.main(["--workers", "2"]), 1)
                self.assertEqual(worker.call_count, 2)
