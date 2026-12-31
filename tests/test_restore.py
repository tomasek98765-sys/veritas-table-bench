"""Recheck the raw answers of every saved run, including portable CSV work."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

from tools.prices import generate
from tools.replay import PANELS, comparison
from veritas import CLASSIC_VERSION
from veritas.archive import REPORT_VERSIONS
from veritas.cli import main
from veritas.data import load_suite, read_jsonl
from veritas.scope import browser_index

ROOT = Path(__file__).resolve().parents[1]
NODE = os.environ.get("VERITAS_NODE") or shutil.which("node")


def corrupted_stats(source):
    changed = deepcopy(source)
    for run in changed["runs"]:
        run["summary"] = {"passed": 1000000000}
        for item in run["items"].values():
            item.update(passed=not item["passed"], errors=["incorrect"])
    changed["changes"] = []
    return changed


def read_in_browser(files, available=()):
    command = [NODE, str(ROOT / "tests/browser_archive.cjs")]
    data = {"files": files, "available": list(available), "versions": REPORT_VERSIONS}
    return json.loads(subprocess.check_output(command, input=json.dumps(data).encode(), timeout=45))


def invalid_files(report):
    text = json.dumps(report)
    yield text[:-1]
    yield '{"version": "0.2.0",' + text[1:]
    yield text.replace('"status":', r'"st\u0061tus":"abstain","status":', 1)
    yield r'{"metadata":"\udfff",' + text[1:]
    yield '{"metadata":1e9999,' + text[1:]
    yield '[]'
    yield '{"version":"0.3.0.dev6","source":"csv","track":"text","runs":[]}'
    for key, value in (("source", "word"), ("track", []), ("version", "99"),
                       ("suite_sha256", "0"*64), ("runs", []), ("documents", {"../outside": []}),
                       ("cases", report["cases"][:-1])):
        yield json.dumps(dict(report, **{key: value}))
    for field in ("gold", "query", "doc", "lang", "question"):
        changed = deepcopy(report)
        changed["cases"][0][field] = {}
        yield json.dumps(changed)
    for field, value in (("id", ""), ("label", "value\nx"), ("unit", "unit "), ("value", "3e9"),
                         ("value", "99.99"), ("note", "secret")):
        changed = deepcopy(report)
        next(iter(changed["documents"].values()))[0][field] = value
        yield json.dumps(changed)
    for field, value in (("name", report["runs"][0]["name"]), ("name", " x"), ("items", {})):
        changed = deepcopy(report)
        changed["runs"][1][field] = value
        yield json.dumps(changed)
    for field, value in (("status", "yes"), ("id", "mistyped"), ("citations", [1])):
        changed = deepcopy(report)
        next(iter(changed["runs"][1]["items"].values()))["prediction"][field] = value
        yield json.dumps(changed)


class RestoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.input = self.root / "private-results.json"
        self.folder = self.root / "months"
        self.report = generate(self.folder)

    def cli(self, *args, status=0):
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream), contextlib.redirect_stdout(stream):
            result = main(list(map(str, args)))
        self.assertEqual(result, status, stream.getvalue())
        return stream.getvalue()

    def save(self, data):
        self.input.write_bytes(json.dumps(data).encode("utf-8-sig"))

    def test_auto_identifies_existing_suites_and_restores_all_predictions(self):
        for name in PANELS:
            original = comparison(name)
            folder = self.root / name
            self.save(corrupted_stats(original))
            self.assertIn(f'--suite "{name}"', self.cli("restore", self.input, "--out", folder))
            self.assertFalse((folder / "suite").exists())
            result = json.loads((folder / "report.json").read_bytes())
            self.assertEqual(original["changes"], result["changes"])
            for i, run in enumerate(original["runs"], 1):
                for key in ("name", "items", "summary"):
                    self.assertEqual(result["runs"][i-1][key], run[key])
                self.assertEqual(read_jsonl(folder / f"predictions-{i}.jsonl"),
                                 [r["prediction"] for r in run["items"].values()])

    def test_recovers_generated_suite_and_supports_explicit_original(self):
        self.save(dict(corrupted_stats(self.report), version="0.3.0.dev5"))
        out = self.root / "recreated"
        self.cli("restore", self.input, "--out", out, "--breakdown", "doc", "--scope", "--junit",
                 "--fail-on-errors", status=1)
        self.assertEqual(load_suite(out / "suite").questions, load_suite(self.folder / "suite").questions)
        self.assertEqual(json.loads((out / "scope.json").read_bytes())["runs"][0]["matched"], 8)
        self.assertEqual(len(json.loads((out / "breakdown.json").read_bytes())["groups"]), 2)
        self.assertEqual(len(ElementTree.parse(out / "junit.xml").findall(".//failure")), 14)
        recovered = json.loads((out / "report.json").read_bytes())
        self.assertEqual(recovered["version"], CLASSIC_VERSION)
        self.assertEqual(recovered["runs"][0]["summary"]["passed"], 58)
        named = self.root / "named"
        self.cli("restore", out, "--out", named, "--suite", out / "suite", "--fail-on-regression")
        self.assertEqual((out / "report.json").read_bytes(), (named / "report.json").read_bytes())
        self.assertFalse((named / "suite").exists())
        self.cli("restore", out, "--out", named, status=2)
        self.cli("restore", out, "--suite", "reference", "--out", self.root / "wrong", status=2)

    def test_counts_only_never_materializes_rebuilt_suite(self):
        out = self.root / "counts"
        with patch("veritas.archive.write_generated", side_effect=AssertionError):
            text = self.cli("restore", self.folder, "--out", out, "--summary-only", "--scope",
                            "--junit", "--breakdown", "doc", "--fail-on-new-unsafe")
        self.assertEqual({f.name for f in out.iterdir()}, {"summary.json", "scope.json", "junit.xml", "breakdown.json"})
        text += "".join(p.read_text(encoding="utf-8") for p in out.iterdir())
        for marker in (self.report["cases"][0]["id"], self.report["suite_sha256"], "table-02",
                       "Vždy leden", "Cestování", "490.00", "Kč"):
            self.assertNotIn(marker, text)

    def test_one_run_gates_and_unsupported_source(self):
        self.save(dict(self.report, runs=self.report["runs"][:1]))
        self.cli("restore", self.input, "--out", self.root / "failed", "--fail-on-regression", status=2)
        self.assertFalse((self.root / "failed").exists())
        self.cli("restore", self.input, "--out", self.root / "failed", "--source", "pdf", status=2)
        self.cli("restore", self.input, "--out", self.root / "single")

    def test_pdf_source_must_be_explicit_and_checked(self):
        try:
            import pdfplumber
        except ModuleNotFoundError:
            self.skipTest("requires pdfplumber")
        self.assertTrue(pdfplumber)
        demo = self.root / "demo"
        self.cli("demo", "--source", "pdf", "--out", demo)
        self.cli("restore", demo, "--out", self.root / "bad", status=2)
        restored = self.root / "recovered"
        self.cli("restore", demo, "--source", "pdf", "--out", restored)
        self.assertEqual((restored / "predictions-2.jsonl").read_bytes(),
                         (demo / "predictions-2.jsonl").read_bytes())
        self.assertEqual(json.loads((restored / "report.json").read_bytes())["source"], "pdf")

    def test_invalid_archive_never_commits_partial_recovery(self):
        for index, text in enumerate(invalid_files(self.report)):
            with self.subTest(variation=index):
                self.input.write_bytes(text.encode())
                out = self.root / "bad"
                self.cli("restore", self.input, "--out", out, status=2)
                self.assertFalse(out.exists())

    @unittest.skipUnless(NODE, "requires Node.js")
    def test_python_to_browser_and_back_without_trusting_cached_scores(self):
        available = [comparison(slug) for slug in PANELS]
        inputs = [*available, self.report]
        files = []
        for source in inputs:
            altered = corrupted_stats(source)
            altered["selection"] = {"run": 1, "base": 0, "id": source["cases"][1]["id"]}
            files.append("\ufeff" + json.dumps(altered))
        for i, (src, restored) in enumerate(zip(inputs, read_in_browser(files, available), strict=True)):
            self.assertNotIn("error", restored)
            report = restored["report"]
            self.assertEqual(report["changes"], src["changes"])
            self.assertEqual(report["selection"], {"run": 1, "base": 0, "id": src["cases"][1]["id"]})
            self.assertEqual(restored["index"], json.loads(json.dumps(browser_index(src))))
            self.save(report)
            out = self.root / f"restored-{i}"
            self.cli("restore", self.input, "--out", out)
            repeated = json.loads((out / "report.json").read_bytes())
            for key in ("runs", "cases", "documents", "changes", "suite_sha256"):
                self.assertEqual(repeated[key], report[key])

    @unittest.skipUnless(NODE, "requires Node.js")
    def test_browser_refuses_replaced_answers_and_ambiguous_metadata(self):
        texts = list(invalid_files(self.report))
        results = read_in_browser(texts)
        self.assertEqual(len(results), len(texts))
        for i, item in enumerate(results):
            self.assertIn("error", item, f"variation {i}")
        self.assertEqual(results[2]["error"], "duplicate")
