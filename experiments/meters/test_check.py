"""Synthetic controls test the importer, never substitute for model responses."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from veritas.protocol import encoded
from veritas.world import results
from . import check


class MeterTest(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((check.HERE / "plan.json").read_bytes())
        self.csv = (check.HERE / "readings.csv").read_bytes()
        self.tests, self.packet = check.projects(self.plan, self.csv)

    def test_hashes_and_empty_duplicate_workspaces(self):
        self.assertNotIn(b"private-", self.packet)
        with self.assertRaises(ValueError):
            check.projects(self.plan, self.csv.replace(b"VX-14", b"VX-41"))
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "readers"
            check.issue(out, self.plan, self.packet)
            with self.assertRaises(FileExistsError):
                check.issue(out, self.plan, self.packet)
            for key in ("A", "B"):
                self.assertEqual(self.packet, (out / key / "requests.jsonl").read_bytes())
                self.assertFalse(any((out / key / n).exists() for n in ("gold.jsonl", "readings.csv")))
                (out / key / "inspection.json").write_text("{}")
            with self.assertRaises((ValueError, KeyError)):
                check.replay(out, self.plan, self.tests, self.packet)

    def test_grading_controls(self):
        def control(rule):
            return [dict(id=r["id"], prompt_sha256=r["prompt_sha256"],
                         outcome="response", output=encoded(x).decode())
                    for p in self.tests.values()
                    for r, x in zip(p.packet.records, results.rules(p, rule), strict=True)]

        run = dict(A=control("both"), B=control("id"))
        def counts():
            raw = check.score(self.plan, self.tests, run)
            return json.loads(raw["summary.json"])["counts"]
        good = counts()
        self.assertEqual((good["A"]["passed"], good["B"]["passed"]), (24, 12))
        run["A"][0]["output"] = "bad record"
        self.assertEqual(counts()["A"]["invalid"], 1)
        run["B"][0]["prompt_sha256"] = "f" * 64
        with self.assertRaises(ValueError):
            counts()
