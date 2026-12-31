"""Frozen assignments, independent public source checks and operator/reader separation."""

from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from experiments.bench20 import cases, collection
from veritas.studio import catalog as cat, catalog_cli, cli, model_cli, sessions, tables
from veritas.studio.contracts import Invalid, digest, read
from tests.test_studio_sessions import CFG, scripted

ROOT = Path(__file__).resolve().parents[1]


class Collection(unittest.TestCase):
    def test_sources_keys_uniqueness_and_frozen_manifest(self):
        report = collection.audit(collection.generate(), cat.package())
        self.assertEqual(report, read(collection.SUMMARY, collection.REPORT))
        self.assertEqual(report["development_sha256"], cat.COLLECTION)
        self.assertEqual(report["unique_readers"], 5000)
        self.assertEqual(report["included_pilot"], 30)
        self.assertEqual(report["included_variants"], 0)
        self.assertEqual(report["observed_subset_searches"], 32000)
        self.assertEqual(report["indicators"]["published_sum_checks"], 286)
        self.assertEqual(report["municipalities"], 5792)
        for domain in cat.DOMAINS:
            self.assertEqual(sum(report["by_domain"][domain].values()), 1000)

    @unittest.skipUnless(shutil.which("node"), "JavaScript audit requires Node.js 18+")
    def test_every_answer_matches_javascript_and_blocks_are_isolated(self):
        out = subprocess.run(["node", "tests/studio_collection.cjs"], cwd=ROOT, timeout=240, capture_output=True)
        self.assertEqual(out.returncode, 0, out.stderr.decode(errors="replace")[:2000])
        self.assertEqual(json.loads(out.stdout), dict(readers=5000, manifest=cat.COLLECTION,
                         keys=read(collection.SUMMARY)["key_list_sha256"]))

    def test_pdf_spots(self):
        # Read directly on the rendered table 3 pages. Values are total, men, women.
        data = cases.statistics()
        for year, code, name, totals in (
            (2025, "531464", "Loděnice", (2040, 1034, 1006)),
            (2025, "594377", "Loděnice", (616, 300, 316)),
            (2024, "594377", "Loděnice", (608, 291, 317)),
            (2025, "548901", "Bílsko u Hořic", (118, 59, 59)),
            (2025, "536237", "Zvíkov", (96, 46, 50)),
            (2025, "535591", "Zvíkov", (260, 136, 124)),
            (2025, "585769", "Slopné", (546, 267, 279)),
            (2025, "566144", "Kanice", (197, 105, 92)),
            (2025, "551490", "Branišov", (276, 138, 138)),
            (2024, "569925", "Černožice", (1121, 552, 569)),
            (2024, "590053", "Stařechovice", (547, 268, 279)),
            (2024, "582620", "Stvolová", (169, 91, 78)),
        ):
            row = data[year, code]
            self.assertEqual(row["name"], name)
            self.assertEqual(tuple(int(row[k]) for k in ("total","men","women")), totals)
        for name, status, value, group in (
            ("read-0014", "answer", "616", ["R3"]),
            ("cite-0100", "answer", "59", ["R2"]),
            ("gap-0148", "conflict", None, ["R1", "R2"]),
            ("gap-0940", "missing", None, ["R1", "R2"]),
            ("calc-0774", "answer", "197", ["L1", "R2", "R4"]),
            ("calc-0800", "answer", "308.666667", ["R1", "R2", "R3"]),
        ):
            self.assertEqual(cat.answer(cat.get(name)), dict(status=status, value=value,
                             unit="people" if value else None, groups=[group]))
        hidden = cat.get("gap-0940")
        self.assertEqual(hidden["sources"]["R2"]["transform"], "withheld")
        self.assertIsNone(hidden["task"]["rows"][1]["value"])
        self.assertEqual(cat.answer(cat.get("act-0890")), dict(status="paid", target="INV-88",
                         matches=["INV-61", "INV-76", "INV-88"]))

    def test_mutation_corruption_and_case_aliases(self):
        asset = cat.package()
        b = asset["blocks"][0]
        for encoded in ("!", b["gzip64"][:-8], asset["blocks"][1]["gzip64"]):
            with self.assertRaises(Invalid):
                cat.decode(dict(b, gzip64=encoded))
        duplicate = deepcopy(asset)
        duplicate["blocks"][0] = asset["blocks"][1]
        with self.assertRaises(Invalid):
            cat.logical(duplicate)
        self.assertNotEqual(cat.logical(dict(asset, credit="")), cat.COLLECTION)
        for value in (None, {}, "", "read-00", "read-0001", "read-07", "read-1001",
                      "read-٠١", "act-1", "hidden-0012", "../act-01"):
            with self.subTest(value=value), self.assertRaises(Invalid):
                cat.get(value)
        for domain in cat.DOMAINS:
            for n in (1, 6, 7, 100, 101, 1000):
                name = cat.case_name(domain, n)
                case = cat.get(name)
                case["task"]["rows"].clear()
                self.assertTrue(cat.get(name)["task"]["rows"])
                self.assertEqual(cat.locate(name), (domain, n))
        self.assertEqual(next(cat.assignments("tools")), cat.get("act-01"))

    def test_export_and_cli_alignment(self):
        for name in ("cite-0100", "gap-0940", "calc-0774", "act-0890"):
            with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                path = Path(tmp)/"case"
                arg = ["catalog", name, "--out", str(path)]
                self.assertEqual(cli.main(arg), 0)
                self.assertEqual(cli.main(arg), 2)
                self.assertEqual([f.name for f in (path/"reader").iterdir()], ["messages.json"])
                payload = (path/"reader/messages.json").read_text(encoding="utf-8")
                item = cat.get(name)
                self.assertEqual(json.loads(payload), sessions.messages(item["task"], CFG))
                self.assertNotIn(name, payload)
                self.assertNotIn("clarification", payload)
                self.assertNotIn("sources", payload)
                if name.startswith("act"):
                    self.assertNotIn("INV-88", payload)
                self.assertEqual((path/"CREDIT.txt").read_text(encoding="utf8"), cat.credit())
                operator = read(path/"operator/assignment.json")
                self.assertEqual(operator["key"], cat.answer(item))
                self.assertEqual(operator["initial_sha256"], digest(json.loads(payload)))
                self.assertEqual(operator["controls"], item["controls"])

    def test_measurement_honors_fixed_conditions_and_retains_first_failure(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            target = Path(tmp)/"run"
            name = "act-0890"
            cmd = ["measure","--catalog",name,"--engine","ollama","--out",str(target)]
            with patch.object(model_cli, "_adapter") as prepare:
                for extra in (["--clarification","INV-88"], ["--fail-tool","1"], ["another.json"]):
                    self.assertEqual(cli.main(cmd+extra), 2)
                prepare.assert_not_called()
                prepare.return_value = (CFG, scripted(dict(op="finish", action="missing", id=None, citations=[])))
                self.assertEqual(cli.main(cmd), 1)
            self.assertEqual(read(target/"plan.json")["controls"], cat.get(name)["controls"])
            self.assertEqual(cli.main(["verify-catalog", name, str(target)]), 1)
            with self.assertRaises(Invalid):
                catalog_cli.verify("act-01", target)
            changed = Path(tmp)/"different"
            model_cli.journal(cat.get(name)["task"], CFG, scripted("{}"), changed)
            with self.assertRaises(Invalid):
                catalog_cli.verify(name, changed)
            path = Path(tmp)/"mixed"
            c = cat.get("read-0014")["task"]
            model_cli.journal(c, CFG, scripted("{}", tables.solution(c)), path, repeats=2)
            result = catalog_cli.verify("read-0014", path)
            self.assertEqual(result["engine"], "fixture")
            self.assertEqual(result["first"]["counts"]["fail"], 1)
            self.assertEqual(result["attempts"]["counts"]["pass"], 1)
