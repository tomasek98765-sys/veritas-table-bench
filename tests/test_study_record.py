"""Verify the archived test and its public, replayable evidence."""

from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from tests.test_dashboard import Scripts
from tools.ci_suite import needs_inference
from tools import reproduce_study
from tools.reproduce_study import ARCHIVE, reproduce
from tools.study_figures import figure
from veritas.data import read_jsonl
from veritas.protocol import Requests, digest
from veritas.submission import Submission

NODE = os.environ.get("VERITAS_NODE") or shutil.which("node")
ROOT = Path(__file__).resolve().parents[1]


class StudyRecordTests(unittest.TestCase):
    archive_only = False

    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.work = Path(tmp.name)
        cls.output = cls.work / "recreated"
        cls.results = reproduce(cls.output, rerun=not cls.archive_only)

    @needs_inference
    def test_new_processes_reproduce_the_unedited_raw_results(self):
        self.assertEqual((self.output / "SUMMARY.md").read_bytes(), (ARCHIVE / "SUMMARY.md").read_bytes())
        receipt = json.loads((self.output / "exposure.json").read_bytes())
        self.assertEqual(receipt["status"], "archived_replay")
        self.assertEqual(receipt["run_sha256"], [digest((ARCHIVE / name / "run.json").read_bytes())
                                                  for name in ("bayes", "tree")])
        for i, name in enumerate(("bayes", "tree")):
            raw = (self.output / "rerun" / name / "responses.jsonl").read_bytes()
            saved = (ARCHIVE / name / "responses.jsonl").read_bytes()
            self.assertEqual(digest(raw), digest(saved))
            manifest = self.results["runs"][i]["manifest"]
            self.assertEqual(digest(raw), manifest["responses_sha256"])
            self.assertEqual(manifest["system"]["exposure"], "unseen")
            replay = json.loads((self.output / "rerun" / name / "run.json").read_bytes())
            self.assertEqual(replay["system"]["exposure"], "public")
        styles = json.loads((self.output / "styles.json").read_bytes())
        for name, total in (("bayes", 574), ("tree", 524)):
            self.assertEqual(sum(record[name + "_passed"] for record in styles), total)
            self.assertEqual({record[name + "_total"] for record in styles}, {144})
        self.assertEqual(len(read_jsonl(self.output / "cases.jsonl")), 1728)

    def test_bilingual_charts_reproduce_the_verified_counts(self):
        for lang in ("cs", "en"):
            svg = (ROOT / "docs" / f"depots-{lang}.svg").read_bytes()
            self.assertEqual(svg, figure(self.results, lang).encode())
            root = ET.fromstring(svg)
            desc = root.find("{*}desc").text
            bars = [float(r.get("width")) for r in root.findall(".//{*}rect")
                    if r.get("height") == "15" and r.get("fill") != "#e7eeed"]
            rates = [(574, 864), (524, 864), (190, 288), (154, 288),
                     (192, 288), (156, 288), (192, 288), (214, 288)]
            for (num, denom), bar in zip(rates, bars, strict=True):
                self.assertIn(f"{num}/{denom}", desc)
                self.assertAlmostEqual(484 * num / denom, bar, places=2)

    def test_examples_link_to_actual_failures_and_cited_rows(self):
        report = json.loads((self.output / "report.json").read_bytes())
        cases = {row["id"]: row for row in report["cases"]}
        results = {(r["run"], r["case"]): r for r in read_jsonl(self.output / "cases.jsonl")}
        for i, examples in enumerate(report["study"]["examples"], 1):
            for choice, languages in examples.items():
                test = {"cited-value": "number_in_cited_row", "right-decision": "decision_correct"}[choice]
                for lang, uid in languages.items():
                    self.assertEqual(cases[uid]["lang"], lang)
                    self.assertFalse(results[i, uid]["passed"])
                    self.assertIn(test, results[i, uid]["weak_checks_passed"])
        diagnostic = json.loads((self.output / "languages.json").read_bytes())
        self.assertEqual([(r["both_passed"], r["different"], r["same_failed"]) for r in diagnostic["runs"]],
                         [(287, 0, 145), (249, 26, 157)])
        self.assertEqual(report["study"]["requests_sha256"], self.results["requests_sha256"])
        parsed = Scripts((self.output / "STUDY.html").read_text(encoding="utf-8"))
        self.assertEqual(json.loads(parsed.scripts[0]), report)
        self.assertFalse(any("src" in attrs or "href" in attrs for _, attrs in parsed.tags))

    def test_replay_rejects_a_modified_record_and_publishes_no_partial_output(self):
        damaged = self.work / "modified"
        shutil.copytree(ARCHIVE, damaged)
        checksum = damaged / "CASES.sha256"
        checksum.write_text("0" * 64 + "  cases.jsonl\n", encoding="ascii")
        out = self.work / "bad-replay"
        with patch.object(reproduce_study, "ARCHIVE", damaged):
            with self.assertRaisesRegex(ValueError, "verdict"):
                reproduce(out)
        self.assertFalse(out.exists())

    def test_a_partial_input_inventory_cannot_validate_a_reader(self):
        record = self.work / "missing-input"
        record.mkdir()
        source = ARCHIVE / "inputs-tree.json"
        inventory = json.loads(source.read_bytes())
        del inventory["packet/requests.jsonl"]
        (record / source.name).write_text(json.dumps(inventory), encoding="utf-8")
        packet = self.output / "draw" / "packet"
        submission = Submission.load(Requests.load(packet), ARCHIVE / "tree")
        with self.assertRaisesRegex(ValueError, "reader inputs"):
            reproduce_study._verify_reader("tree", packet, submission, record=record)

    @unittest.skipUnless(NODE, "requires Node.js")
    def test_script_controls_and_all_bilingual_case_views(self):
        data = (self.output / "STUDY.html").read_bytes()
        result = subprocess.run([NODE, str(ROOT / "tests/dashboard.cjs"), "--stdin"],
                                input=data, capture_output=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace")[-1000:])
        self.assertIn(b"3456 cases inspected", result.stdout)
