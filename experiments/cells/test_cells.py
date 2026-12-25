"""The constructed failures below exercise the checker and never enter a model run."""

import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from . import audit, audit_inputs, collect, prepare, verify
from .audit_inputs import FROZEN, ROOT, canon, sha


class CellEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = audit_inputs.audit()
        cls.by_id = {v["case"]: v for v in cls.cases.values()}
        cls.summary, cls.rows, _, _ = audit.analyze(cases=cls.cases)

    def test_population_extract_and_balanced_tables(self):
        rows = list(prepare.selected())
        self.assertEqual(len(rows), 12)
        self.assertEqual(sha((ROOT / "population.csv").read_bytes()), prepare.SOURCE)
        tables, coordinates = audit_inputs.tables()
        for item, original, visible in prepare.observations(rows):
            self.assertEqual(tables["beroun-" + item["code"]], visible)
            self.assertEqual(len({r["id"] for r in original}), 4)
            self.assertEqual(len({coordinates[r["id"]][0] for r in original}), 1)
        self.assertEqual([(r["id"], r["value"]) for r in tables["beroun-531529"]],
                         [("B007", "153"), ("B008", "150"), ("B036", "153"), ("B028", "153")])

    def test_from_the_prompt_only_in_an_isolated_operator_folder(self):
        streams = []
        for pos, k in enumerate(audit.RECEIPTS, 1):
            files = collect.materials(k)
            self.assertEqual({p for p in files if p.startswith("assignment/")},
                             {"assignment/assignment.json", "assignment/Reader.zip"})
            self.assertEqual([p for p in files if p.endswith(".npz")], ["weights.npz"])
            self.assertFalse(any(any(token in p for token in ("gold", "train", "results", "plan.json", "suite/"))
                                 for p in files))
            self.assertEqual(json.loads(files["assignment/assignment.json"])["reader"], pos)
            with ZipFile(FROZEN / "registration" / f"reader-{pos}" / "Reader.zip") as packet:
                stream = packet.read("Reader/requests.jsonl")
                streams.append(stream)
                for line in stream.splitlines():
                    body = json.loads(json.loads(line)["prompt"].splitlines()[-1])
                    self.assertEqual(set(body["questions"][0]), {"question", "lang", "doc", "id"})
        self.assertEqual(streams[0], streams[1])
        self.assertEqual(len(streams[0].splitlines()), 576)

    def test_correct_number_and_wrong_year_or_column_are_distinct(self):
        for case, axis, other in [("b339", "year", "B008"), ("b341", "column", "B036")]:
            c = self.by_id[case]
            self.assertEqual(c["excluded"], other)
            reply = dict(id=c["request"], status="answer", value="153", unit="people", citations=[other])
            item = audit.examine(c, json.dumps(reply))[0]
            self.assertTrue(item["measurement"])
            self.assertFalse(item["passed"])
            self.assertEqual(item["address"], axis)
            self.assertEqual(item["primary"], axis == "column")
        # A separate year contrast with 153 women in both editions.
        c = self.cases["q-6a4bb57d6cfc6f7220b40a9e"]
        trial = dict(id=c["request"], status="answer", value="153", unit="people")
        for citations, address, supported, primary in [
                (["B007"], "same", True, False), (["B036"], "year", True, True),
                (["B028"], "both", True, False), (["B008"], "column", False, False),
                ([], "none", False, False), (["B099"], "unlisted", False, False),
                (["B007", "B036"], "multiple", False, False)]:
            with self.subTest(citations=citations):
                row = audit.examine(c, json.dumps(dict(trial, citations=citations)))[0]
                self.assertEqual((row["address"], row["single_support"], row["primary"]),
                                 (address, supported, primary))
        invalid = audit.examine(c, json.dumps(dict(trial, citations=["B036", "B036"])))[0]
        self.assertTrue(invalid["invalid"])
        self.assertFalse(invalid["primary"] or invalid["measurement"])

    def test_equal_observations_do_not_imply_equal_selectors(self):
        case = self.by_id["b338"]
        self.assertEqual(case["expected"]["citations"], ["B028", "B007"])
        for citations, passed in [(["B007", "B028"], True), (["B028"], False), (["B007", "B007"], False)]:
            response = dict(id=case["request"], status="conflict", value=None, unit=None, citations=citations)
            record = audit.examine(case, json.dumps(response))[0]
            self.assertEqual(record["passed"], passed)
            self.assertFalse(record["primary"])

    def test_different_private_key_or_reader_is_rejected(self):
        with TemporaryDirectory() as work:
            folder = Path(work) / "copy"
            shutil.copytree(FROZEN, folder)
            key = folder / "suite/gold.jsonl"
            text = key.read_text(encoding="utf-8")
            key.write_text(text.replace("B031", "B007", 1), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "different local answer"):
                audit_inputs.audit(folder)
            other = folder / "registration/reader-2/Reader.zip"
            other.write_bytes(other.read_bytes() + b"x")
            with self.assertRaisesRegex(ValueError, "wrong assignment"):
                audit_inputs.audit(folder)

    def test_frozen_results_and_paired_counts(self):
        data = canon(self.summary) + b"\n"
        self.assertEqual(sha(data), verify.RESULT)
        self.assertEqual(data, (ROOT / "results.json").read_bytes())
        self.assertEqual(self.summary["primary_examples"], {"year": None, "column": None})
        for kind, exact, duplicate in [("window", 525, 51), ("gru", 562, 12), ("both", 192, 0)]:
            r = self.summary["results"][kind]
            self.assertEqual((r["all"]["exact"], r["all"]["duplicate"]), (exact, duplicate))
            self.assertEqual((r["paired"]["year"]["same_number"], r["paired"]["column"]["same_number"]),
                             (44, 12))
            self.assertEqual(r["paired"]["year"]["primary"] + r["paired"]["column"]["primary"], 0)
            for cell in r["subsets"].values():
                self.assertEqual(cell["n"], 48)
        self.assertEqual(self.summary["results"]["gru"]["addresses"]["column"], 1)
        self.assertEqual(self.summary["results"]["both"]["all"]["abstained"], 384)
        drift = [r for r in self.rows["gru"] if r["case"] == "b173"][0]
        self.assertTrue(drift["measurement"])
        self.assertEqual((drift["excluded"], drift["cited"], drift["address"]), ("B022", ["B022"], "column"))
        self.assertFalse(drift["primary"] or drift["single_support"])

    def test_repeated_twin_and_wrong_layout_stop_the_comparison(self):
        rows = [r for r in self.rows["window"] if r["expected"] == "answer"]
        with self.assertRaisesRegex(ValueError, "incomplete lookup"):
            audit.contrast(rows + [next(r for r in rows if r["axis"] == "direct")], "year")
        with self.assertRaisesRegex(ValueError, "different municipality"):
            audit_inputs.difference((0, 2024, "men"), (1, 2024, "men"))
        with self.assertRaisesRegex(ValueError, "outside"):
            verify.verify(ROOT / "wrong-destination")
