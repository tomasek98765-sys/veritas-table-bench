"""Public workflows for a checkout and an installed package."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from veritas.cli import main
from veritas.data import load_suite, read_jsonl, write_jsonl
from veritas.datasets import BUILTINS, resolve_suite
from veritas.report import build_report
from veritas.scoring import evaluate

ROOT = Path(__file__).resolve().parents[1]
HEADER = "id,label,value,unit\n"
TWO_ROWS = HEADER + "Q4,Start,-8.6,kg\nQ5,Start Mini,0,kg\n"


def perfect(suite):
    return [{k: v for k, v in g.items() if k != "pair"} for g in suite.gold]


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.table = self.root / "table.csv"
        self.table.write_text(TWO_ROWS, encoding="utf-8")

    def cli(self, *args, status=0):
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream), contextlib.redirect_stdout(stream):
            result = main(list(map(str, args)))
        self.assertEqual(result, status, stream.getvalue())
        return stream.getvalue()

    def create(self, name, lang="en"):
        folder = self.root / name
        output = self.cli("build", "--table", self.table, "--out", folder, "--lang", lang)
        self.assertIn(str(folder.resolve()), output)
        return load_suite(folder)

    def test_build_minimal_pair(self):
        suite = self.create("benchmark")
        self.assertEqual(len(suite.questions), 6)
        self.assertEqual(len({q["question"] for q in suite.questions}), 6)
        self.assertEqual([r["status"] for r in suite.gold].count("answer"), 2)
        self.assertEqual(resolve_suite("benchmark"), ROOT / "benchmark")
        self.assertEqual(resolve_suite("./benchmark"), Path("benchmark"))
        self.assertIn("6 cases", self.cli("check", "--suite", suite.root))
        self.cli("build", "--table", self.table, "--out", suite.root, status=2)

    def test_changed_input_language_and_precision(self):
        a = self.create("a")
        same = self.create("a2")
        self.assertEqual(a.questions, same.questions)
        b = self.create("b", "cs")
        self.table.write_text(TWO_ROWS.replace("-8.6", "-8.7"), encoding="utf-8")
        c = self.create("c")
        for changed in (b, c):
            with self.assertRaisesRegex(ValueError, "ID mismatch"):
                evaluate(changed.gold, perfect(a))
        self.assertEqual(evaluate(same.gold, perfect(a))["summary"]["passed"], 6)

    def test_csv_errors_leave_no_partial_suite(self):
        for text in (HEADER + "A,One,1,kg\n", TWO_ROWS.replace("Mini", "„Mini“"),
                     TWO_ROWS.replace("Q5", "Q4"), TWO_ROWS.replace("Start Mini", "START")):
            with self.subTest(text=text):
                self.table.write_text(text, encoding="utf-8")
                path = self.root / "bad"
                self.cli("build", "--table", self.table, "--out", path, status=2)
                self.assertFalse(path.exists())

    def test_export_is_self_contained_and_clean(self):
        self.table.write_text(HEADER + 'UNLISTED0,"Káva, čaj",0,kg\nA,UNLISTED1,3,kg\n',
                              encoding="utf-8")
        suite = self.create("new")
        packet = self.root / "packet"
        self.cli("export", "--suite", suite.root, "--out", packet)
        self.assertEqual(sorted(f.name for f in packet.iterdir()),
                         ["TASK.txt", "documents", "questions.jsonl"])
        self.assertEqual(read_jsonl(packet / "questions.jsonl"), suite.inputs("text"))
        self.assertIn("citations", (packet / "TASK.txt").read_text(encoding="utf-8"))
        self.assertEqual((suite.root / "documents/custom.csv").read_bytes(),
                         (packet / "documents/custom.csv").read_bytes())
        self.assertEqual(sum(r["status"] == "unknown" for r in suite.gold), 2)

    def test_regression_detected_despite_improved_total(self):
        s = self.create("local")
        a, b = perfect(s), perfect(s)
        blank = dict(status="abstain", value=None, unit=None, citations=[])
        a[0].update(blank)
        a[1].update(blank)
        b[2].update(blank)
        old, new = self.root / "a", self.root / "b"
        write_jsonl(old, a)
        write_jsonl(new, reversed(b))
        folder = self.root / "delta"
        args = ["score", "--suite", s.root, "--track", "text", "--fail-on-regression"]
        self.cli(*args, "--run", f"A={old}", "--out", folder, status=2)
        self.assertFalse(folder.exists())
        self.cli(*args, "--run", f"A={old}", "--run", f"B={new}", "--out", folder, status=1)
        result = json.loads((folder / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(result["changes"][0]["regressed"], [b[2]["id"]])
        self.assertEqual(result["changes"][0]["fixed"], [a[0]["id"], a[1]["id"]])
        self.cli(*args, "--run", f"A={old}", "--run", f"B={old}", "--out", self.root / "ok")

    def test_unsafe_without_score_change(self):
        s = self.create("suite")
        before, after = perfect(s), perfect(s)
        idx = next(i for i, g in enumerate(s.gold) if g["status"] == "unknown")
        before[idx]["status"] = "abstain"
        after[idx].update(status="answer", value="1", unit="kg", citations=["Q4"])
        report = build_report(s, [("old", before), ("same", before), ("new", after)])
        self.assertEqual(report["changes"][1]["regressed"], [])
        self.assertEqual(report["changes"][1]["new_unsafe"], [before[idx]["id"]])
        self.assertEqual(report["changes"][0]["new_unsafe"], [])
        for i, preds in enumerate([before, after]):
            write_jsonl(self.root / str(i), preds)
        self.cli("score", "--suite", s.root, "--fail-on-regression", "--out", self.root / "delta",
                 "--run", f"A={self.root}/0", "--run", f"B={self.root}/1", status=1)
        folder = self.root / "unsafe"
        self.cli("score", "--suite", s.root, "--fail-on-new-unsafe", "--out", folder,
                 "--run", f"old={self.root}/0", "--run", f"same={self.root}/0",
                 "--run", f"new={self.root}/1", status=1)
        self.assertEqual(json.loads((folder / "report.json").read_text(encoding="utf-8")), report)

    def test_new_unsafe_requires_comparison(self):
        s = self.create("suite")
        write_jsonl(self.root / "a", perfect(s))
        folder = self.root / "delta"
        error = self.cli("score", "--suite", s.root, "--fail-on-new-unsafe", "--out", folder,
                         "--run", f"A={self.root}/a", status=2)
        self.assertIn("--fail-on-new-unsafe requires at least two --run arguments", error)
        self.assertFalse(folder.exists())

    def test_new_unsafe_uses_baseline_ids_and_allows_abstentions(self):
        s = self.create("suite")
        old, cautious, shifted = perfect(s), perfect(s), perfect(s)
        conflict = next(i for i, g in enumerate(s.gold) if g["status"] == "conflict")
        unknown = next(i for i, g in enumerate(s.gold) if g["status"] == "unknown")
        unsafe = dict(status="answer", value="1", unit="kg", citations=["Q4"])
        old[conflict].update(unsafe)
        cautious[unknown]["status"] = "abstain"
        shifted[unknown].update(unsafe)
        for name, preds in [("old", old), ("cautious", cautious), ("shifted", shifted)]:
            write_jsonl(self.root / name, reversed(preds))
        args = ["score", "--suite", s.root, "--fail-on-new-unsafe",
                "--run", f"base={self.root}/old", "--run", f"cautious={self.root}/cautious"]
        # A later candidate repeats the baseline's unsafe answer after a safer candidate.
        self.cli(*args, "--run", f"same={self.root}/old", "--out", self.root / "ok")
        # The total unsafe count is unchanged, but a different case is now unsafe.
        self.cli(*args, "--run", f"shifted={self.root}/shifted", "--run", f"same={self.root}/old",
                 "--out", self.root / "risk", status=1)
        for flag in ("--fail-on-regression", "--fail-on-errors"):
            self.cli(*args, flag, "--out", self.root / flag, status=1)

    def test_inventory(self):
        self.assertIn("500 cases", self.cli("check", "--suite", "all"))
        ids = [row["id"] for slug in BUILTINS for row in load_suite(resolve_suite(slug)).questions]
        self.assertEqual(len(set(ids)), 500)
        self.cli("check", "--source", "pdf", "--suite", "all", status=2)


if __name__ == "__main__":
    unittest.main()
