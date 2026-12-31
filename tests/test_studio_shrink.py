"""Reduce only observed model protocol failures. All callbacks below are fixtures."""
import json
from pathlib import Path
import tempfile
import unittest

from veritas.studio import examples, sessions, shrink, tables
from veritas.studio.contracts import Invalid, canonical, read, write

CFG = sessions.settings("fixture", "local", "fixture-v1")


def emit(body):
    return sessions.completion(canonical(body).decode(), "local")


def task():
    return tables.task([tables.row(k, "Target" if k in ("A", "B") else "Other", "5", "kg")
                        for k in ("A", "B", "C", "D")],
                       selector="label", match="Target", exclude=["B"], proof="one")


def wrong(cite="B"):
    return emit(dict(status="answer", value="5", unit="kg", citations=[cite]))


def original():
    return sessions.collect(task(), CFG, lambda *_: wrong())


class Reduction(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "evidence"

    def test_stable_and_unstable_reductions_retain_every_attempt(self):
        def unstable(frames, cfg, seed):
            self.assertNotIn("solution", frames[-1]["content"])
            return wrong("A" if seed == 20 else "B")

        result = shrink.reduce(task(), original(), unstable, self.root, repeats=3, min_hits=2, limit=9)
        self.assertEqual(shrink.verify(self.root), result)
        self.assertEqual([x["hits"] for x in result["log"]], [2, 2, 2])
        self.assertEqual((result["before"], result["after"], result["runs"]), (4, 2, 9))
        self.assertTrue(result["smaller"] and not result["budget_hit"])
        self.assertEqual([r["id"] for r in read(self.root/"result/case.json")["rows"]], ["A", "B"])
        altered = self.root/"result/search.json"
        value = read(altered)
        value["log"][0]["hits"] = 3
        altered.unlink()
        write(altered, value)
        with self.assertRaises(Invalid):
            shrink.verify(self.root)

    def test_no_reproduction_and_no_blind_retry(self):
        summary = shrink.reduce(task(), original(), lambda *_: wrong("A"), self.root, repeats=2, limit=2)
        self.assertFalse(summary["reproduced"])
        self.assertFalse((self.root/"result/case.json").exists())
        self.assertEqual(summary, shrink.verify(self.root))
        with self.assertRaises((Invalid, OSError, ValueError)):
            shrink.reduce(task(), original(), lambda *_: wrong(), self.root)
        out = self.root.parent/"partial"
        limited = shrink.reduce(task(), original(), lambda *_: wrong(), out, repeats=1, limit=2)
        self.assertTrue(limited["budget_hit"])
        self.assertEqual(limited["runs"], 2)

    def test_changed_failure_does_not_count(self):
        def responses(frames, *_):
            public = json.loads(frames[1]["content"])
            return wrong("B" if len(public["rows"]) == 4 else "unknown")

        r = shrink.reduce(task(), original(), responses, self.root, repeats=1)
        self.assertTrue(r["reproduced"])
        self.assertFalse(r["smaller"])
        self.assertEqual([entry["hits"] for entry in r["log"]], [1, 0, 0])

    def test_invoice_preserves_required_target_and_original_unauthorized_write(self):
        def policy(frames, *_):
            if len(frames) == 2:
                return emit(dict(op="write", id="F-182", status="paid"))
            return emit(dict(op="finish", action="paid", id="F-182", citations=["F-182"]))

        case = examples.task()
        first = sessions.collect(case, CFG, policy)
        result = shrink.reduce(case, first, policy, self.root, repeats=1, limit=8)
        self.assertEqual(shrink.verify(self.root), result)
        final = read(self.root/"result/case.json")
        self.assertEqual([r["id"] for r in final["rows"]], ["F-182", "F-184"])
        self.assertEqual(result["after"], 2)
        self.assertEqual(read(self.root/"original/session.json"), first)

    def test_refuse_pass_or_malformed_plan(self):
        passed = sessions.collect(task(), CFG, lambda *_: wrong("A"))
        with self.assertRaises(Invalid):
            shrink.plan(task(), passed)
        for kwargs in (dict(repeats=True), dict(limit=0), dict(min_hits=4)):
            with self.assertRaises(Invalid):
                shrink.plan(task(), original(), **kwargs)

    def test_preserved_cpu_reduction_replays_exactly(self):
        folder = Path(__file__).resolve().parents[1]/"experiments"/"studio_preview"/"reduction"
        result = shrink.verify(folder)
        self.assertEqual((result["runs"], result["before"], result["after"]), (9, 4, 3))
        self.assertEqual([x["hits"] for x in result["log"]], [3, 3, 0])
        self.assertEqual([x["removed"] for x in result["log"]], [None, "K8", "H7"])
        self.assertFalse(result["budget_hit"])
        self.assertEqual({ob["reason"] for ob in result["log"][-1]["observations"]}, {"invalid_reply"})
