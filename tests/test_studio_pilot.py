"""Captured experiments are immutable inputs to both Studio implementations."""
from copy import deepcopy
import shutil
import unittest

from experiments.bench20 import results as p
from veritas.studio import comparison as cp, sessions
from veritas.studio.contracts import Invalid, digest, read
from tests.test_studio_browser_sessions import run_node

PILOT_DIGEST = "dbae5ccbfc6961c9d88dbde1c43cb4a58a6c76ebed7a3ca97d1cc6a4d79a8be0"


class Captures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(p.ASSET, p.CAPTURE)

    def test_exact_frozen_study(self):
        self.assertEqual(digest(self.data), PILOT_DIGEST)
        actual = p.analyze(self.data)
        self.assertEqual(read(p.SUMMARY, p.REPORT), actual)
        for arm, passed, errors, count in zip(p.ARMS, (3, 5, 0), (12, 1, 23), (2, 6, 0)):
            r = actual["arms"][arm]
            self.assertEqual((r["assigned"], r["graded"], r["numeric_assigned"]), (30, 30, 18))
            self.assertEqual((r["counts"]["pass"], r["invalid_replies"], r["correct_value_unit_bad_citation"]),
                             (passed, errors, count))
            self.assertEqual(sum(r["first_issues"].values()), 30-passed)
            self.assertEqual(sum(d["pass"] for d in r["domains"].values()), passed)
            self.assertEqual(sum(d["total"] for d in r["domains"].values()), 30)
        self.assertEqual(actual["comparisons"]["model"]["paired"],
                         dict(both=0, left_only=3, right_only=5, neither=22, ungraded=0))
        self.assertEqual(actual["comparisons"]["instruction"]["difference"], "-3")
        with self.assertRaises(Invalid):
            cp.analyze(p.compare(self.data, "large", "reminder"))

    def test_transcribed_example(self):
        row = next(r for r in self.data["tasks"] if r["item"]["task"]["id"] == "cite-04")
        self.assertEqual(p.key(row["item"]), dict(status="answer", value="154", unit="people", groups=[["R1"]]))
        self.assertEqual(row["item"]["sources"]["R1"]["year"], 2024)
        self.assertEqual(row["item"]["sources"]["R2"]["year"], 2025)
        for a, ids in [("small", ["R3"]), ("large", ["R1", "R2"])]:
            run = row["runs"][a]
            self.assertEqual(run["evidence"]["answer"],
                             dict(status="answer", value="154", unit="people", citations=ids))
            self.assertFalse(sessions.replay(row["item"]["task"], run)["citations_ok"])

    def test_no_dropped_or_substituted_results(self):
        for mutate in [lambda d: d["tasks"].pop(), lambda d: d["tasks"].reverse(),
                       lambda d: d["tasks"][0]["runs"].pop("large"),
                       lambda d: d["tasks"][0]["item"]["sources"]["R1"].update(page=12),
                       lambda d: d["tasks"][0]["runs"].update(small=d["tasks"][0]["runs"]["large"]),
                       lambda d: d["tasks"][0]["runs"]["small"]["result"].update(status="pass"),
                       lambda d: d.update(credit="omitted")]:
            altered = deepcopy(self.data)
            mutate(altered)
            with self.assertRaises(Invalid):
                p.audit(altered)

    @unittest.skipUnless(shutil.which("node"), "JavaScript parity requires Node.js")
    def test_independent_replay(self):
        items = [dict(task=row["item"]["task"], record=row["runs"][arm])
                 for row in self.data["tasks"] for arm in p.ARMS]
        self.assertEqual(len(items), 90)
        self.assertEqual(run_node(items), [sessions.replay(v["task"], v["record"]) for v in items])
        studies = [p.compare(self.data, "small", b) for b in ("large", "reminder")]
        self.assertEqual(run_node([dict(pair=d) for d in studies]), [cp.analyze(d) for d in studies])


if __name__ == "__main__":
    unittest.main()
