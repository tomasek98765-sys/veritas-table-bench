"""Independent checks of the Czech public extracts and the projection given to a reader."""

from copy import deepcopy
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools import audit_territories as audit
from tools import territories as source
from veritas import study_plan
from veritas.protocol import (Requests, digest, encoded, overlap_text, row_and_query_identities,
                              Study, suites)
from veritas.territories import CREDIT, INDEX, PACKET, REFERENCES


class TerritorySourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.folder = Path(tmp.name) / "pilot"
        cls.study = source.prepare(cls.folder)
        cls.data = cls.study.collection["custom"]

    def test_population_sum_and_corrected_plzen_district_cells(self):
        rows = source.source()
        labels = {}
        for r in rows:
            self.assertEqual(int(r["people"]), int(r["men"]) + int(r["women"]))
            labels[r["year"], r["id"]] = r["label"], r["people"], r["years"]
        self.assertEqual(len(labels), 16)
        self.assertEqual(labels["2025", "CZ0323"], ("Plzeň-město", "208461", "43.0"))
        self.assertEqual(labels["2025", "CZ0324"], ("Plzeň-jih", "71728", "43.1"))
        self.assertEqual(labels["2024", "CZ0323"], ("Plzeň-město", "206013", "42.8"))
        self.assertEqual(labels["2024", "CZ0324"], ("Plzeň-jih", "71593", "42.9"))
        for year in ("2024", "2025"):
            for code in ("CZ01", "CZ02"):
                other = labels[year, code + "0"]
                self.assertNotEqual(labels[year, code][0], other[0])
                self.assertEqual(labels[year, code][1:], other[1:])

    def test_rebuilt_inputs_and_every_reference_match_independent_source(self):
        with patch("veritas.protocol.Study.create", side_effect=AssertionError("do not use the evaluator")):
            packet, cases = audit.rebuild()
        self.assertEqual((digest(packet), self.study.references_sha256), (PACKET, REFERENCES))
        self.assertEqual((self.folder / "suite/questions.jsonl").read_bytes(),
                         (source.ARCHIVE / "questions.jsonl").read_bytes())
        for q, ref in zip(self.data.questions, self.data.gold, strict=True):
            uid = self.study.ids["custom", q["id"]]
            self.assertEqual(cases[uid]["expected"], ref)
            self.assertEqual(cases[uid]["rows"], self.data.documents[q["doc"]])
        with ZipFile(self.folder / "Territories-80.zip") as z:
            self.assertEqual(z.read("Reader/requests.jsonl"), packet)
        self.assertEqual(len(cases), 80)

    def test_credits_are_preserved_outside_the_model_prompt(self):
        archive = self.folder / "Territories-80.zip"
        packet = Requests.load(archive)
        with ZipFile(archive) as z:
            self.assertEqual(set(z.namelist()), {"Reader/TASK.txt", "Reader/packet.json", "Reader/requests.jsonl"})
            self.assertTrue(z.read("Reader/TASK.txt").endswith(CREDIT.encode()))
            self.assertIn("CC BY 4.0", CREDIT)
            self.assertIn("1300722501.pdf?version=1.1#page=1", CREDIT)
        for record in packet.records:
            self.assertNotIn("csu.gov.cz", record["prompt"])
            body = json.loads(record["prompt"].split("\n")[-2])
            self.assertEqual(len(body["rows"]), 8)
            self.assertEqual(set(body["questions"][0]), {"id", "doc", "lang", "question"})
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            packet.write(folder)
            self.assertEqual(Requests.load(folder), packet)
            guide = folder / "TASK.txt"
            guide.write_bytes(guide.read_bytes().removesuffix(CREDIT.encode()))
            with self.assertRaisesRegex(ValueError, "metadata"):
                Requests.load(folder)

    def test_exposure_index_covers_all_questions_and_absent_selector_combinations(self):
        blob = (Path(study_plan.__file__).with_name("territories-index.csv")).read_bytes()
        self.assertEqual(digest(blob), INDEX)
        known = {(row["kind"], row["sha256"]) for row in csv.DictReader(blob.decode().splitlines())}
        expected = {("question", digest(encoded(overlap_text(q["question"])))) for q in self.data.questions}
        expected.update(("identity", digest(encoded(item))) for item in row_and_query_identities(self.study.collection))
        self.assertEqual(known, expected)
        self.assertEqual(len(known), 94)
        with self.assertRaisesRegex(ValueError, "already public"):
            study_plan._check_territories(self.study)
        other = deepcopy(suites("challenge"))
        record = other["challenge"].questions[0]
        record["question"] = self.data.questions[0]["question"].upper()
        with self.assertRaisesRegex(ValueError, "question text"):
            study_plan._check_territories(Study.create(other))
        record["question"] = "Separate test question"
        record["query"] = {"id": "CZ0323", "label": "Klatovy"}
        with self.assertRaisesRegex(ValueError, "identity"):
            study_plan._check_territories(Study.create(other))

    def test_reject_different_cells_or_question_annotations(self):
        with TemporaryDirectory() as tmp:
            here = Path(tmp)
            for changed in ("cells.csv", "questions.jsonl"):
                for name in ("cells.csv", "questions.jsonl"):
                    data = (source.ARCHIVE / name).read_bytes()
                    (here / name).write_bytes(data + (b" " if name == changed else b""))
                with self.assertRaisesRegex(ValueError, "changed source"):
                    audit.rebuild(here)
