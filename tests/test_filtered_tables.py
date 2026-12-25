"""Matched-view and word-order operations on small tables, recorded tasks and new studies."""

from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree
from zipfile import ZipFile

from tools import filtered_review as views, filtered_tables as tables, fresh_study, order_review, review_run
from veritas.data import read_jsonl
from veritas.protocol import digest, encoded
from veritas.study import example, example_system
from veritas.study_metrics import score
from tests.test_fresh_study import main as fresh

ROOT = Path(__file__).resolve().parents[1]
TABLE = ("id,label,value,unit\n"
         "XJ7,Dolní,42.2,kW\nTR9,Sever,42.2,kW\nHN2,Vinice,51.4,kW\nJM5,\"Hlavní, vchod\",19.00,kg\n")
TINY = ROOT / "examples/tiny.csv"


def cli(*args):
    log = StringIO()
    with redirect_stdout(log), redirect_stderr(log):
        tables.main(list(map(str, args)))
    return log.getvalue()


class FilteredTables(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "source.csv"
        self.source.write_bytes(TABLE.encode())

    def test_local_demo_runs_are_separate_and_the_reader_never_contains_a_key(self):
        for orders, count, exact, name in [((), 56, 32, "filters"), (("--orders",), 112, 64, "order")]:
            with self.subTest(study=name):
                folder = self.root / name
                log = cli("--table", TINY, "--out", folder, "--demo", *orders)
                self.assertIn(f"Rule id · {exact}/{count} exact · {count-exact} unsupported", log)
                self.assertIn(f"Rule both · {count}/{count} exact", log)
                with ZipFile(folder / "Reader.zip") as packet:
                    self.assertEqual(sorted(packet.namelist()),
                                     ["Reader/TASK.txt", "Reader/packet.json", "Reader/requests.jsonl"])
                    requests = packet.read("Reader/requests.jsonl").splitlines()
                    self.assertEqual(len(requests), count)
                    self.assertEqual(len(set(json.loads(q)["id"] for q in requests)), count)
                review = folder / "demo"
                self.assertTrue((review / "review.html").is_file())
                self.assertTrue((review / "changes.json").is_file())
                self.assertEqual((review / "wordings.json").is_file(), bool(orders))
                tests = ElementTree.parse(review / "junit.xml").getroot()
                self.assertEqual(len(tests.findall(".//testcase")), 2 * count)
                self.assertEqual(len(tests.findall(".//failure")), count - exact)
                for rule in ("id", "both"):
                    self.assertEqual({p.name for p in (review / rule / "submission").iterdir()},
                                     {"responses.jsonl", "run.json"})
                    self.assertTrue((review / rule / "EVIDENCE.md").is_file())
                    for filename in (order_review if orders else views).FILES:
                        self.assertTrue((review / rule / filename).is_file())
                with self.assertRaises(SystemExit):
                    cli("--table", TINY, "--out", folder, "--demo", *orders)
                self.assertTrue((review / "review.html").is_file())

    def test_odd_table_uses_the_final_row_as_an_anchor_and_preserves_numbers(self):
        self.source.write_bytes((TABLE + "FE4,Chata,7.00,kg\n").encode())
        study, factors = tables.build(self.source, self.root / "study")
        self.assertEqual(len(study.packet.records), 56)
        self.assertEqual({r["anchor"] for r in factors.values()}, {"HN2", "FE4"})
        self.assertNotIn("FE4", {r["target"] for r in factors.values()})
        self.assertTrue(any(g["value"] == "7.00" for g in study.collection["custom"].gold))
        self.assertEqual(views.factors_for(self.source, study), factors)
        self.source.write_bytes((TABLE + "FE4,Chata,7.01,kg\n").encode())
        with self.assertRaisesRegex(ValueError, "does not reproduce"):
            views.factors_for(self.source, study)

    def test_crucial_view_side_and_language_alignment(self):
        for order, module in [(False, views), (True, order_review)]:
            study, factors = tables.build(self.source, self.root / str(order), orders=order)
            run = example(study.packet, "id")
            _, rows = score(study, [run])
            pairs = module.observations(study, factors, run, rows, 1)
            self.assertEqual(len(pairs) * 2, len(rows))
            if order:
                self.assertTrue(all(p["code"]["passed"] == p["name"]["passed"] for p in pairs))
            else:
                self.assertEqual(views.summarize(pairs)["missing_numbers"],
                                 dict(total=8, name_only=8, code_only=0, both=0, neither=0, difference=8))
            for bad in (rows[:-1], [rows[1], *rows[1:]], [dict(rows[0], lang="other"), *rows[1:]],
                        [dict(rows[0], failure="invalid_format"), *rows[1:]]):
                with self.assertRaises(ValueError):
                    module.observations(study, factors, run, bad, 1)
            first = factors[rows[0]["case"]]
            if order:
                first["first"] = "code"
            else:
                first["second"] = not first["second"]
            with self.assertRaises(ValueError):
                module.observations(study, factors, run, rows, 1)

    def test_duplicate_diagnostic_does_not_excuse_invalid_outputs(self):
        record = dict(id="r", outcome="response")
        obj = dict(id="r", status="conflict", value=None, unit=None, citations=["A","A"])
        self.assertTrue(views.repeated_conflict(dict(record, output=encoded(obj).decode())))
        for change in (dict(id="other"), dict(status="unknown"), dict(value=4), dict(citations=["A","B"]),
                       dict(citations=["A"]), dict(citations=[None,None]), dict(extra=True)):
            self.assertFalse(views.repeated_conflict(dict(record, output=encoded(dict(obj, **change)).decode())))
        for bad in ("{}", "[]", "true", "{", "{}", '{"id":"r","id":"r"}', "prefix\n{}"):
            self.assertFalse(views.repeated_conflict(dict(record, output=bad)))

    def test_bad_inputs_leave_no_directory(self):
        out = self.root / "output"
        for text in (TABLE.replace("XJ7,Dolní,42.2,kW\n",""), TABLE.replace("TR9","XJ7"),
                     TABLE.replace("Sever","DoLNí"), TABLE.replace("42.2","unknown")):
            self.source.write_bytes(text.encode())
            with self.assertRaises(SystemExit):
                cli("--table", self.source, "--out", out)
            self.assertFalse(out.exists())
        with self.assertRaisesRegex(ValueError, "smaller table"), patch.object(tables, "MAX_BYTES", 100):
            tables.build(TINY, out)
        with self.assertRaises(ValueError):
            tables.reordered({}, "typo")

    def test_new_study_rechecks_the_csv_and_ignores_local_sidecars(self):
        for orders in (True, False):
            with self.subTest(orders=orders):
                work = self.root / str(orders)
                study, _ = tables.build(self.source, work, orders=orders)
                (work / "factors.json").write_bytes(b"{}")
                lock = work / "registration"
                pin, _ = fresh_study.register(work / "suite", [example_system("both")], lock,
                                              required=2 if orders else None)
                run = work / "submission"
                run.mkdir()
                example(study.packet, "both").write(run)
                args = ["score", "--suite", work / "suite", "--registration", lock, "--sha256", pin,
                        "--run", run, "--out", work / "scored", "--filtered-table"]
                self.assertIn("does not reproduce", fresh(*args, TINY, expected=2))
                self.assertFalse((work / "scored").exists())
                report = "ORDER.md" if orders else "FILTERS.md"
                self.assertIn(report, fresh(*args, self.source))
                self.assertTrue((work / "scored/evidence/reader-1" / report).is_file())

    def test_archived_public_review_emits_paired_results_and_credit(self):
        for name in review_run.PAIRED:
            folder, _, _ = review_run.COMPANIONS[name]
            root = review_run.EXPERIMENTS / folder
            known = root / "original/both"
            out = self.root / name
            result = review_run.review(name, known, out, evidence=True)
            self.assertEqual(result["matches"], ["both"])
            self.assertEqual(result["passed"], result["total"])
            self.assertEqual((out / "CREDIT.txt").read_bytes(), (root / "frozen/CREDIT.txt").read_bytes())
            self.assertEqual(json.loads((out / (folder + ".json")).read_bytes()),
                             json.loads((root / "results.json").read_bytes())["results"]["both"])
            self.assertEqual("wordings" in result, name == "order-1512")
            self.assertEqual(result["files"], {p.name: digest(p.read_bytes()) for p in out.iterdir()
                                               if p.name != "review.json"})
            shutil.copytree(root / "frozen", self.root / folder / "frozen")
            with patch.object(review_run, "EXPERIMENTS", self.root):
                (self.root / folder / "frozen/factors.json").write_bytes(b"{}")
                with self.assertRaisesRegex(ValueError, "mapping"):
                    review_run.companion_inputs(name)
