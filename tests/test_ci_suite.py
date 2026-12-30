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

    def test_preview_mode_is_explicit_and_never_weakens_default_coverage(self):
        class Fixture(unittest.TestCase):
            archive_only = False

            def test_archived(self):
                self.assertTrue(type(self).archive_only)

            @ci_suite.needs_inference
            def test_model(self):
                self.fail("deferred test entered the preview")

        class ModelFixture(unittest.TestCase):
            needs_inference = True

            def test_fixture(self):
                self.fail("deferred fixture entered the preview")

        tests = [Fixture("test_archived"), Fixture("test_model"), ModelFixture("test_fixture")]
        self.assertEqual(ci_suite.selection(tests, False), (tests, []))
        selected, deferred = ci_suite.selection(tests, True)
        self.assertEqual(selected, tests[:1])
        self.assertEqual(deferred, tests[1:])
        with redirect_stderr(io.StringIO()):
            self.assertTrue(ci_suite.run_tests(selected, True).wasSuccessful())
        self.assertFalse(Fixture.archive_only)
        with patch.object(subprocess, "run") as call:
            ci_suite.run_worker(0, 1, "dummy", True)
            self.assertIn("--archive-only", call.call_args.args[0])
            ci_suite.run_worker(0, 1, "dummy")
            self.assertNotIn("--archive-only", call.call_args.args[0])

    def test_model_dependent_fixtures_are_declared_before_setup(self):
        loader = unittest.TestLoader()
        names = ["tests.test_learned_readers", "experiments.signal48.test_models", "tests.test_registered_tables",
                 "tests.test_territories", "tests.test_study_record", "tests.test_portable"]
        tests = list(ci_suite.flatten(loader.loadTestsFromNames(names)))
        self.assertFalse(loader.errors)
        selected, deferred = ci_suite.selection(tests, True)
        self.assertCountEqual(tests, selected + deferred)
        self.assertEqual({type(t).__name__ for t in deferred},
                         {"LearnedReaderTests", "Models", "RegisteredTableTests",
                          "TerritoryPilotTests", "StudyRecordTests"})
        self.assertFalse(any(t.id().startswith(tuple(names[:2])) for t in selected))
        # A parent preview worker can already have enabled archive mode on some
        # of these classes. Check that our preview restores the exact entry values.
        fixtures = {type(t) for t in selected if t.id().startswith(
            ("tests.test_study_record.", "tests.test_registered_tables.", "tests.test_portable."))}
        before = {cls: cls.archive_only for cls in fixtures}
        self.assertTrue(fixtures and all(type(value) is bool for value in before.values()))
        with patch.object(unittest.TextTestRunner, "run") as run:
            def assert_mode(_suite):
                self.assertTrue(all(cls.archive_only is True for cls in fixtures))
            run.side_effect = assert_mode
            ci_suite.run_tests(selected, True)
            run.assert_called_once()
        self.assertEqual({cls: cls.archive_only for cls in fixtures}, before)
