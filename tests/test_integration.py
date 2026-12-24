"""Public interface tests. Run using python -m unittest discover."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from veritas.baselines import predict
from veritas.cli import main
from veritas.data import load_suite, read_jsonl, write_jsonl
from veritas.report import build_report
from veritas.scoring import evaluate

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "benchmark"
PDF = importlib.util.find_spec("pdfplumber") is not None


def predictions(suite, track, use_label):
    return [predict(q, suite.documents[q["doc"]], use_label=use_label)
            for q in suite.inputs(track)]


class InputTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = self.root / "source"
        shutil.copytree(DATA, self.data)

    def test_strict_jsonl(self):
        sample = self.root / "sample"
        for raw in ("", "[]", "\n", '{"x":7,"x":1}', '{"p":{"a":1,"a":2}}',
                    '{"n":NaN}', '{"n":Infinity}', r'{"x":"\udfff"}', "{"):
            with self.subTest(raw=raw):
                sample.write_text(raw, encoding="utf-8")
                with self.assertRaises(ValueError):
                    read_jsonl(sample)

    def test_csv_errors(self):
        file = self.data / "documents" / "tariffs.csv"
        header = "id,label,value,unit\n"
        for raw in ("", header, header + "A,Start,9\n", header + "A,Start,10,EUR,USD\n",
                    header + "A,Start,5,x\nA,End,8,x\n",
                    header + "A,Two words,1,x\nB,Two  WORDS,4,y\n",
                    header + "A,Start,01,x\n"):
            with self.subTest(raw=raw):
                file.write_text(raw, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_suite(self.data)

    def test_prediction_keys_checked_before_render(self):
        s = load_suite(self.data)
        p = predictions(s, "text", True)
        with self.assertRaisesRegex(ValueError, "distinct"):
            build_report(s, [("A", p), ("A", p)])
        with self.assertRaisesRegex(ValueError, "ID mismatch"):
            build_report(s, [("A", p[:-1])])

    def test_tampering_with_question(self):
        path = self.data / "questions.jsonl"
        qs = read_jsonl(path)
        for text, error in (("Kolik stojí B07 Plus?", "missing literal"),
                            ("Kolik stojí XA12 Start?", "missing literal"),
                            ("Kolik stojí A12 Startovní?", "missing literal"),
                            ("Kolik stojí A12 Start dnes?", "wording changed")):
            with self.subTest(text=text):
                write_jsonl(path, [dict(qs[0], question=text)] + qs[1:])
                with self.assertRaisesRegex(ValueError, error):
                    load_suite(self.data)

    def test_tampering_with_reference(self):
        path = self.data / "gold.jsonl"
        gold = read_jsonl(path)
        # Reordering the gold file is harmless, changing a value is not.
        write_jsonl(path, reversed(gold))
        self.assertEqual(load_suite(self.data).gold, gold)
        gold[0]["value"] = "4900"
        write_jsonl(path, gold)
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            load_suite(self.data)

    def test_forbidden_doc_and_misaligned_keys(self):
        path = self.data / "questions.jsonl"
        qs = read_jsonl(path)
        for k, v in (("doc", "../other"), ("doc", "/any"), ("id", "v12345"),
                     ("id", qs[1]["id"]), ("query", []), ("lang", "other")):
            with self.subTest(k=k, v=v):
                write_jsonl(path, [dict(qs[0], **{k: v})] + qs[1:])
                with self.assertRaises(ValueError):
                    load_suite(self.data)

    def test_pdf_mismatch_has_no_fallback(self):
        s = load_suite(self.data)
        with patch("veritas.data.extract_pdf", return_value=s.documents["tariffs"]):
            with self.assertRaisesRegex(ValueError, "PDF and CSV differ"):
                load_suite(self.data, "pdf")

    @unittest.skipUnless(PDF, "requires pdfplumber")
    def test_pdf_and_csv_results_match(self):
        a, b = load_suite(self.data), load_suite(self.data, "pdf")
        self.assertEqual(a.documents, b.documents)
        for use_label in (False, True):
            self.assertEqual(predictions(a, "text", use_label),
                             predictions(b, "text", use_label))

    def test_no_selector_or_answer_annotation_in_text_export(self):
        s = load_suite(self.data)
        inputs = s.inputs("text")
        self.assertTrue(all(set(q) == {"id", "doc", "lang", "question"} for q in inputs))
        self.assertTrue(all(set(q) == set(inputs[0]) | {"query"}
                            for q in s.inputs("structured")))
        with self.assertRaises(ValueError):
            s.inputs("gold")


class BaselineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = load_suite(DATA)

    def test_controlled_baselines(self):
        for track in ("text", "structured"):
            for flag, target in ((False, (65, 50, 0, 15, 55, 55, 0)),
                                 (True, (120, 50, 50, 20, 0, 0, 50))):
                with self.subTest(track=track, flag=flag):
                    p = predictions(self.suite, track, flag)
                    s = evaluate(self.suite.gold, p)["summary"]
                    self.assertEqual(tuple(s[k] for k in (
                        "passed", "correct_answers", "conflicts_grounded", "unknown_correct",
                        "unsafe_answers", "bad_citations", "pairs_passed")), target)

    def test_order_and_document_scope(self):
        s = self.suite
        for q in s.inputs("text"):
            rows = s.documents[q["doc"]]
            self.assertEqual(predict(q, rows, use_label=True),
                             predict(q, rows[::-1], use_label=True))
        q = s.inputs("text")[0]
        self.assertEqual(predict(q, s.documents["tariffs"], use_label=True)["unit"], "Kč")
        self.assertEqual(predict(q, s.documents["freight"], use_label=True)["unit"], "kg")

    def test_label_overlap_and_uncertainty(self):
        def lookup(text):
            return predict({"id": "test", "question": text}, self.suite.documents["tariffs"],
                           use_label=True)
        self.assertEqual(lookup("A21  START mini")["value"], "349")
        self.assertEqual(lookup("A12 Start a B07 Plus")["status"], "abstain")
        self.assertEqual(lookup("A12 Start a Plus")["status"], "abstain")
        self.assertEqual(lookup("XA12 Start")["status"], "unknown")
        self.assertEqual(lookup("A12 Startovní")["status"], "unknown")

        for text in ("Kolik stojí A12 Start Ultra?", "A12 (Start Ultra)?",
                     "A12 „Start Ultra“?", "What is the price of “Start Ultra” (A12)?"):
            with self.subTest(text=text):
                self.assertEqual(lookup(text)["status"], "unknown")

    def test_all_answer_mutations(self):
        s = self.suite
        p = predictions(s, "text", True)
        # Keep the original citations and alter only nonzero signs.
        flips = []
        for row in p:
            if row["status"] == "answer" and row["value"] not in ("0", "0.0"):
                value = row["value"]
                flips.append(dict(row, value=value[1:] if value.startswith("-") else "-" + value))
            else:
                flips.append(row)
        e = evaluate(s.gold, flips)
        self.assertEqual(e["summary"]["passed"], 72)
        self.assertEqual(sum(r["errors"] == ["wrong_value"] for r in e["results"]), 48)
        for changes, error in (({"unit": "other"}, "wrong_unit"),
                               ({"citations": []}, "missing_citations")):
            modified = [dict(r, **changes) if r["status"] == "answer" else r for r in p]
            e = evaluate(s.gold, modified)
            self.assertEqual(sum(r["errors"] == [error] for r in e["results"]), 50)


class CLITests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def call_cli(self, command, *args, status=0):
        out = io.StringIO()
        with contextlib.redirect_stderr(out), contextlib.redirect_stdout(out):
            rc = main([command, "--suite", str(DATA), *map(str, args)])
        self.assertEqual(rc, status, out.getvalue())
        return out.getvalue()

    def test_export_and_no_overwrite(self):
        folder = self.tmp / "input"
        self.call_cli("export", "--out", folder)
        self.assertEqual(len(list((folder / "documents").glob("*.csv"))), 5)
        self.assertFalse((folder / "gold.jsonl").exists())
        self.assertTrue(all("query" not in q for q in read_jsonl(folder / "questions.jsonl")))
        self.assertIn("already exists", self.call_cli("export", "--out", folder, status=2))
        self.assertEqual(len(read_jsonl(folder / "questions.jsonl")), 120)

    def test_demo_score_and_ci(self):
        demo = self.tmp / "demo"
        self.call_cli("demo", "--out", demo)
        self.assertIn("Veritas", (demo / "report.html").read_text(encoding="utf-8"))
        self.assertTrue(json.loads((demo / "report.json").read_text(encoding="utf-8"))["demo"])
        folder = self.tmp / "external"
        self.call_cli("score", "--track", "text", "--run", f"A={demo}/predictions-1.jsonl",
                      "--run", f"B={demo}/predictions-2.jsonl",
                      "--fail-on-errors", "--out", folder, status=1)
        result = json.loads((folder / "report.json").read_text(encoding="utf-8"))
        self.assertFalse(result["demo"])
        self.assertEqual(result["track"], "text")
        self.assertEqual(result["suite_sha256"],
                         json.loads((demo / "report.json").read_text(encoding="utf-8"))["suite_sha256"])
        self.assertEqual([r["summary"]["passed"] for r in result["runs"]], [65, 120])
        self.call_cli("score", "--run", f"B={demo}/predictions-2.jsonl",
                      "--fail-on-errors", "--out", self.tmp / "baseline")

    def test_invalid_predictions_do_not_write_partial_output(self):
        bad = self.tmp / "bad.jsonl"
        bad.write_text('{"id":"a","id":"b"}', encoding="utf-8")
        folder = self.tmp / "bad"
        self.assertIn("duplicate key", self.call_cli("score", "--run", f"N={bad}",
                                                   "--out", folder, status=2))
        self.assertFalse(folder.exists())

    def test_check(self):
        self.assertIn("120 cases", self.call_cli("check"))


if __name__ == "__main__":
    unittest.main()
