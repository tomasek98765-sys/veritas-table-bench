"""Differential checks against the Python evaluator and actual exported packets."""

import base64
import csv
import io
import json
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import tempfile
import unittest
from zipfile import ZipFile

from tools.replay import PANELS, comparison
from veritas.dashboard import _reader_zip, render
from veritas.data import load_suite, read_jsonl
from veritas.packets import verify_export
from veritas.report import build_report
from veritas.scoring import evaluate
from veritas.summary import aggregate

ROOT = Path(__file__).resolve().parents[1]
NODE = os.environ.get("VERITAS_NODE") or shutil.which("node")


def lines(rows):
    return "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)


class BrowserPacketTests(unittest.TestCase):
    def test_bundled_downloads_are_key_free_and_match_the_cli(self):
        reports = [comparison(slug) for slug in PANELS]
        page = render(*reports)
        encodings = re.search(r'data-zips="([^"]+)"', page)[1].split(",")
        self.assertEqual(len(encodings), len(reports))
        for slug, report, encoded in zip(PANELS, reports, encodings, strict=True):
            with self.subTest(suite=slug), tempfile.TemporaryDirectory() as work:
                self.assertEqual(encoded, _reader_zip(report))
                with ZipFile(io.BytesIO(base64.b64decode(encoded, validate=True))) as z:
                    self.assertIsNone(z.testzip())
                    self.assertTrue(all(info.create_system == 0 for info in z.infolist()))
                    self.assertEqual(set(z.namelist()), {"questions.jsonl", "TASK.txt"} |
                                     {f"documents/{name}.csv" for name in report["documents"]})
                    z.extractall(work)
                verify_export(Path(work), load_suite(ROOT / slug), "text", None)

    def test_projection_excludes_unexpected_fields_and_unnamed_documents(self):
        report = comparison("challenge")
        for case in report["cases"]:
            case["query"]["extra"] = "PRIVATE"
            case["notes"] = "PRIVATE"
        report["documents"]["extra"] = [{"notes": "PRIVATE"}]
        report["documents"]["gauges"][0]["notes"] = "PRIVATE"
        report["track"] = "structured"
        with ZipFile(io.BytesIO(base64.b64decode(_reader_zip(report)))) as z:
            self.assertNotIn("documents/extra.csv", z.namelist())
            self.assertNotIn(b"PRIVATE", b"".join(z.read(name) for name in z.namelist()))
            first = json.loads(z.read("questions.jsonl").splitlines()[0])
            self.assertEqual(set(first["query"]), {"id", "label"})
            self.assertEqual(set(first), {"id", "doc", "lang", "question", "query"})
            self.assertEqual(next(csv.reader(io.StringIO(z.read("documents/gauges.csv").decode()))),
                             ["id", "label", "value", "unit"])
        report["cases"][0]["doc"] = "../extra"
        with self.assertRaisesRegex(ValueError, "document ID"):
            _reader_zip(report)

    def test_no_csv_substitution_or_large_embedded_duplicates(self):
        report = comparison("benchmark")
        for changed in ({"source": "pdf"}, {"track": "external"}, {"cases": report["cases"] * 42}):
            self.assertEqual(_reader_zip(dict(report, **changed)), "")


@unittest.skipUnless(NODE, "Node.js required for browser parity tests")
class BrowserScoreTests(unittest.TestCase):
    def score_js(self, cases, files):
        result = subprocess.run([NODE, str(ROOT / "tests/browser_score.cjs")],
                                input=json.dumps({"cases": cases, "files": files}).encode(),
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace")[:2000])
        return json.loads(result.stdout)

    def test_all_recorded_and_local_predictions(self):
        for slug in PANELS:
            report = comparison(slug)
            files = [lines(reversed([item["prediction"] for item in run["items"].values()]))
                     for run in report["runs"]]
            results = self.score_js(report["cases"], files)
            for original, scored in zip(report["runs"], results, strict=True):
                with self.subTest(suite=slug, name=original["name"]):
                    self.assertEqual(scored["summary"], original["summary"])
                    self.assertEqual(scored["items"], original["items"])

    def test_browser_download_matches_python_counts(self):
        reports = [comparison(slug) for slug in PANELS]
        data = subprocess.check_output([NODE, str(ROOT / "tests/browser_score.cjs")],
                                       input=json.dumps({"reports": reports}).encode(), timeout=20)
        self.assertEqual(json.loads(data), [aggregate(r) for r in reports])

    def test_seeded_mutations_match_on_every_case_and_metric(self):
        rng = random.Random(81238)
        suite = load_suite(ROOT / "challenge")
        submissions = []
        for _ in range(120):
            trial = []
            for g in suite.gold:
                status = rng.choice([g["status"], "answer", "conflict", "abstain", "unknown"])
                p = dict(id=g["id"], status=status, value=None, unit=None, citations=[])
                if status in ("answer", "conflict"):
                    p["citations"] = rng.choice([[], g["citations"], g["citations"][::-1], ["made up"],
                                                 g["citations"][:1], ['a"b:c', "X"]])
                if status == "answer":
                    p["value"] = rng.choice(["+000.00", "−10,005", "0", " -1.0 ", "0."+"9"*200,
                                             g["value"] or "0"])
                    p["unit"] = rng.choice([g["unit"] or "kg", "Kč", " m ", "č.", 'a":b', "\tm\n"])
                trial.append(p)
            rng.shuffle(trial)
            submissions.append(trial)
        expected = [build_report(suite, [("Reader", trial)])["runs"][0] for trial in submissions]
        cases = [dict(id=g["id"], gold=g) for g in suite.gold]
        actual = self.score_js(cases, [lines(trial) for trial in submissions])
        for i, (a, b) in enumerate(zip(expected, actual, strict=True)):
            with self.subTest(trial=i):
                self.assertEqual(a, b)

    def test_selecting_multiple_files_joins_by_id_and_rejects_bad_parts(self):
        report = comparison("benchmark")
        entry = report["runs"][0]
        rows = [item["prediction"] for item in entry["items"].values()]
        parts = ["\ufeff" + lines(rows[i:i+25]).rstrip("\n") for i in range(0, 120, 25)]
        valid, dup, empty, missing = self.score_js(report["cases"], [
            parts[::-1], parts + [parts[2]], parts + [""], parts[:-1]])
        self.assertEqual(valid["items"], entry["items"])
        self.assertEqual(dup, {"error": "duplicate", "line": 1})
        self.assertEqual(empty, {"error": "json", "line": 1})
        self.assertEqual(missing["error"], "missing")

    def test_exact_digits_zero_and_prototype_named_cases(self):
        for value, proposed in (("-0", "+000,00"), ("-1.700", "−001,70"),
                                ("9007199254740993", "9007199254740992"),
                                ("1."+"3"*200, "1."+"3"*199+"2")):
            gold = [dict(id="__proto__", status="answer", value=value, unit="m", citations=["X"], pair="p"),
                    dict(id="constructor", status="conflict", value=None, unit=None, citations=["X", "Y"], pair="p")]
            records = [{k: v for k, v in g.items() if k != "pair"} for g in gold]
            records[0]["value"] = proposed
            text = "\ufeff"+lines(records).replace("\n", "\r\n")
            cases = [dict(id=g["id"], gold=g) for g in gold]
            actual, = self.score_js(cases, [text])
            self.assertEqual(actual["summary"], evaluate(gold, records)["summary"])
            self.assertEqual(actual["items"]["__proto__"]["prediction"], records[0])

    def test_ambiguous_malformed_or_incomplete_files_fail_atomically(self):
        suite = load_suite(ROOT / "challenge")
        good = [{k: v for k, v in g.items() if k != "pair"} for g in suite.gold]
        first, rest = json.dumps(good[0]), lines(good[1:])
        files = ["", lines(good[:-1]), lines(good)*2, "\n"+lines(good), lines(good)+"\n",
                 first.replace("{", r'{"\u0069d":"a",', 1)+"\n"+rest, "[]\n"+rest, "{}\n"+rest,
                 '{"id":NaN}\n'+rest, "garbage\n"+rest, "null\n"+rest]
        for edit in [{"status": "invalid"}, {"id": 5}, {"value": 2}, {"unit": "\u202e"},
                     {"citations": ["X", "X"]}, {"citations": [None]}, {"id": "different"},
                     {"extra": "ignored"}, {"status": "unknown", "citations": ["X"]},
                     {"status": "answer", "value": "3e2", "unit": "kg"},
                     {"id": "a\n"}, {"id": "\ud800"}, {"citations": [["X"]]}]:
            files.append(json.dumps(dict(good[0], **edit))+"\n"+rest)
        cases = [dict(id=g["id"], gold=g) for g in suite.gold]
        errors = self.score_js(cases, files)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "answers.jsonl"
            for i, (content, result) in enumerate(zip(files, errors, strict=True)):
                path.write_bytes(content.encode())
                with self.subTest(index=i):
                    with self.assertRaises(ValueError):
                        evaluate(suite.gold, read_jsonl(path))
                    self.assertIn("error", result)
        self.assertEqual(errors[5], {"error": "duplicateKey", "line": 1})
        self.assertEqual(errors[2]["line"], 21)
