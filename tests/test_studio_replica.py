"""Exercise the repeat-study operator on throwaway fixtures, without any inference."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from experiments.bench20 import replica as r
from veritas.studio.contracts import Invalid, digest, read
from veritas.studio import sessions


class Compatibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.data = r.build()

    def setUp(self):
        cache = patch.object(r, "build", side_effect=lambda: (deepcopy(self.plan), self.data))
        cache.start()
        self.addCleanup(cache.stop)
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name) / "replication"
        self.pin = r.prepare(self.root)

    def test_isolated_new_plan(self):
        saved = read(self.root / "plan.json", r.PLAN)
        self.assertEqual(self.pin, digest(saved))
        self.assertNotEqual(saved["studio"], self.data["tasks"][0]["runs"]["small"]["studio"])
        self.assertEqual(saved["arms"], r.frozen.checked_plan()["arms"])
        self.assertEqual(saved["assignments"], r.frozen.checked_plan()["assignments"])
        self.assertEqual(saved["reference_sha256"], digest(self.data))
        with self.assertRaises((ValueError, FileExistsError)):
            r.prepare(self.root)
        with self.assertRaisesRegex(Invalid, "incomplete"):
            r.verify(self.root)
        with patch.object(r, "GGUFChat") as adapter:
            with self.assertRaisesRegex(Invalid, "previous arms"):
                r.collect(self.root, "large", self.root)
            adapter.assert_not_called()
        with patch.object(r, "environment", return_value=dict(r.environment(), python="changed")):
            with self.assertRaisesRegex(Invalid, "environment"):
                r.collect(self.root, "small", self.root)
            self.assertEqual(r.inspect(self.root)[0], saved)
        with patch.dict(self.plan["code_sha256"], {"sessions": "0"*64}):
            with self.assertRaisesRegex(Invalid, "wrong tool"):
                r.inspect(self.root)

    def test_no_retry_of_incomplete_or_unexpected_results(self):
        partial = self.root / "small" / "read-02"
        partial.mkdir()
        with self.assertRaisesRegex(Invalid, "out-of-order"):
            r.inspect(self.root)
        partial.rename(self.root / "small" / "read-01")
        with patch.object(r, "GGUFChat") as adapter:
            with self.assertRaises(Invalid):
                r.collect(self.root, "small", self.root)
            adapter.assert_not_called()
        self.assertEqual(list((self.root / "small" / "read-01").iterdir()), [])

    def test_verify_all_three_arms_replaying_only_saved_outputs(self):
        # The mocked transport returns a captured response, never a new model result.
        # These temporary journals are destroyed after the test.
        with patch.object(r, "GGUFChat") as adapter, patch("builtins.print"):
            adapter.runtime_name.return_value = r.frozen.RUNTIME
            stub = adapter.return_value.__enter__.return_value
            for arm in r.ARMS:
                stub.side_effect = [turn["output"] for row in self.data["tasks"]
                                    for turn in row["runs"][arm]["turns"]]
                r.collect(self.root, arm, self.root)
                r.collect(self.root, arm, self.root)
            self.assertEqual(adapter.call_count, 3)
            self.assertEqual(stub.call_count, 108)
            first = (self.root / "small" / "read-01" / "attempt-001" / "reply-01.json")
            actual = r.verify(self.root)
            self.assertEqual((actual["attempts"], actual["unique_known_cases"]), (90, 30))
            for arm, passed in zip(r.ARMS, (3, 5, 0)):
                self.assertEqual(actual["arms"][arm]["changed"], {})
                self.assertEqual(actual["arms"][arm]["identical_results"], 30)
                self.assertEqual(actual["arms"][arm]["metrics"]["counts"]["pass"], passed)
            first.unlink()
            with self.assertRaises(Invalid):
                r.collect(self.root, "small", self.root)
            self.assertFalse(first.exists())
            self.assertEqual(adapter.call_count, 3)

    def test_differences_include_every_tool_turn_but_ignore_speed(self):
        sample = next(row["runs"]["large"] for row in self.data["tasks"] if row["item"]["task"]["id"] == "act-05")
        changed = deepcopy(sample)
        changed["turns"][0]["output"]["elapsed_ms"] = 0
        changed["started_utc"] = "1970-01-01T00:00:00+00:00"
        self.assertEqual(r.difference(sample, changed), [])
        changed["turns"][-1]["output"]["content"] += " "
        self.assertEqual(r.difference(sample, changed), ["replies"])
        changed["turns"][0]["tool"] = None
        changed["turns"][1]["messages_sha256"] = "0"*64
        self.assertEqual(r.difference(sample, changed), ["requests", "replies", "tools"])

    def test_reject_alternate_settings_or_old_studio(self):
        row = self.data["tasks"][0]
        task = row["item"]["task"]
        settings = dict(self.plan["arms"]["small"], seed=81)
        folder = self.root / "small" / task["id"]
        r.journal(task, settings, lambda *_: sessions.completion("{}", settings["model"]), folder)
        with self.assertRaisesRegex(Invalid, "differs from"):
            r.inspect(self.root)
        with patch.object(r, "__version__", "2.0.0a1"):
            with self.assertRaisesRegex(Invalid, "differs from"):
                r._record(self.root, "small", self.plan["assignments"][0], settings)


if __name__ == "__main__":
    unittest.main()
