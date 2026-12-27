"""Parity of the exact evidence categories used in charts, CLI checks and private history."""
from __future__ import annotations

import contextlib
from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

from tools.world.check_analysis import controls, MARK, NAME
from tools.world.portable import HERE, core, script_data
from veritas.protocol import encoded
from veritas.world import cli, gate, guided, indicators
from veritas.world.engine import SAMPLE

ROOT = Path(__file__).resolve().parents[1]


def fixture():
    """Valid numbers can still be unsupported. Include a number on a two-row conflict."""
    project, runs = controls()
    for c, reply in zip(project.cases, runs[1]["replies"], strict=True):
        if c["gold"]["status"] == "conflict":
            pred = json.loads(reply["output"])
            pred["citations"] = c["gold"]["citations"]
            reply["output"] = encoded(pred).decode()
        if c["gold"]["status"] == "answer":
            pred = json.loads(reply["output"])
            pred["citations"] = []
            if c["variant"] == 2:
                pred.update(value="-0.501")
            if c["variant"] == 3:
                pred.update(unit="mL")
            reply["output"] = encoded(pred).decode()
    data = guided.save(project, "stress", runs)
    return data, guided.evaluate(data)[1]


class Indicators(unittest.TestCase):
    def test_numeric_agreement_is_not_a_citation(self):
        _, report = fixture()
        scores = [indicators.measures(r) for r in report["runs"]]
        self.assertEqual(scores[1]["unsafe"], [4, 8])
        self.assertEqual(scores[1]["citationsOff"], [8, 12])
        self.assertEqual(scores[1]["rightNumber"], [2, 4])
        self.assertEqual(scores[3]["rightNumber"], [4, 4])
        self.assertEqual(scores[4]["formatErrors"], [6, 12])
        self.assertEqual(scores[4]["invalid"], [9, 12])
        self.assertEqual(scores[4]["citationsOff"], [0, 12])
        data = encoded(indicators.aggregate(report))
        for label in (MARK, NAME, "PRIVATE_RAW", "questions", "prompt", "01,", "r-", "wrong_id"):
            self.assertNotIn(label.encode(), data)

    def test_citation_gate_uses_last_reader_and_keeps_raw_values_private(self):
        data, _ = fixture()
        project, mode, runs = guided.restore(data)
        four = guided.save(project, mode, runs[:4])
        options = dict(min_exact=0, max_citation_errors=4)
        failing = gate.assess(four, max_wrong_evidence=3, **options)
        self.assertEqual(failing["candidate"], "D")
        self.assertFalse(failing["passed"])
        self.assertEqual(failing["checks"][-1], dict(metric="wrong_evidence", count=4, maximum=3, ok=False))
        self.assertTrue(gate.assess(four, max_wrong_evidence=4, **options)["passed"])
        self.assertFalse(gate.assess(four, min_exact=0, max_citation_errors=3)["passed"])
        for bad in (-1, 0.1, True):
            with self.assertRaises(ValueError):
                gate.assess(four, max_wrong_evidence=bad)
        with TemporaryDirectory() as work, contextlib.redirect_stdout(StringIO()) as log:
            session, out = Path(work) / "five.json", Path(work) / "verdict"
            session.write_bytes(four)
            args = ["gate", str(session), "--min-exact", "0", "--max-citation-errors", "4",
                    "--max-wrong-evidence", "3", "--out", str(out)]
            self.assertEqual(cli.main(args), 1)
            self.assertEqual(json.loads((out / "gate.json").read_bytes()), failing)
            report = (out / "junit.xml").read_text(encoding="utf-8")
            self.assertEqual(ET.fromstring(report).attrib["failures"], "1")
            self.assertNotIn("PRIVATE_", report + log.getvalue())

    def test_aggregate_export(self):
        project, runs = controls(SAMPLE)
        expected = indicators.aggregate(guided.evaluate(guided.save(project, "stress", runs))[1])
        with TemporaryDirectory() as work, contextlib.redirect_stdout(StringIO()):
            root = Path(work)
            files = []
            for i, reader in enumerate(runs):
                path = root / f"{i}.jsonl"
                path.write_bytes(b"".join(encoded(r) + b"\n" for r in reader["replies"]))
                files.append(str(path))
            args = ["guide", "--demo", "--language", "cs", "--mode", "stress",
                    "--answers", *files, "--out", str(root / "output")]
            self.assertEqual(cli.main(args), 0)
            raw = (root / "output/metrics.json").read_bytes()
            self.assertEqual(raw, encoded(expected) + b"\n")
            self.assertNotIn(b"PRIVATE_", raw)
            self.assertNotIn(b"r-", raw)

    @unittest.skipUnless(shutil.which("node"), "requires Node")
    def test_local_store_and_chart_parity(self):
        raw, report = fixture()
        body = core() + "\n"
        for name in ("insights.js", "history_store.js"):
            body += (HERE / name).read_text(encoding="utf-8") + "\n"
        body += "const fixture=" + script_data([raw.decode(), indicators.aggregate(report)]) + ";\n"
        body += (ROOT / "tests/world_history.cjs").read_text(encoding="utf-8")
        check = subprocess.run(["node", "-"], input=body.encode(), capture_output=True, timeout=30)
        self.assertEqual(check.returncode, 0, check.stderr.decode(errors="replace")[:2000])
        self.assertEqual(check.stdout.strip(), b"OK")
