"""Original Names data, scoring invariants and explicitly constructed checker failures."""

from contextlib import redirect_stdout
from copy import deepcopy
from io import BytesIO, StringIO
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from . import audit, audit_inputs, collect, verify
from .audit_inputs import FROZEN, ROOT, canon, sha


class NamesStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = audit_inputs.audit()
        cls.results, cls.details, cls.totals, cls.weak = audit.analyze(cases=cls.cases)
        cls.grids = {r: audit.grid(d) for r, d in cls.details.items()}

    def test_reused_source_rows_and_district_collision(self):
        towns, views = audit_inputs.tables()
        self.assertEqual(len(towns), 10)
        self.assertEqual(len(views), 11)
        self.assertEqual([len(d) for d in views.values()], [2] * 10 + [10])
        self.assertEqual([(t["code"], t["total"]) for t in towns if t["name"] == "Olešná"],
                         [("531626", "466"), ("542199", "631"), ("562190", "136"),
                          ("569216", "376"), ("561967", "559")])
        beroun = audit_inputs.csv_rows(ROOT.parent / "cells/population.csv")
        self.assertEqual(len({t["code"] for t in beroun}), 54)
        for t in beroun:
            for year in ("2024", "2025"):
                self.assertEqual(int(t["total_" + year]), int(t["men_" + year]) + int(t["women_" + year]))
        joins = [(t, r) for t in towns for r in beroun if t["code"] == r["code"]]
        self.assertEqual([a["code"] for a, _ in joins], ["531626", "531634"])
        for a, b in joins:
            self.assertEqual(a["name"], b["name"])
            for field in ("men", "women", "total"):
                self.assertEqual(a[field], b[field + "_2025"])

    def test_two_matching_packets_without_answers(self):
        packets = []
        for i, reader in enumerate(audit.RECEIPTS, 1):
            files = collect.materials(reader)
            self.assertEqual({key for key in files if key.endswith((".npz", ".zip", ".json", ".jsonl", ".csv"))},
                             {"weights.npz", "assignment/assignment.json", "assignment/Reader.zip"})
            self.assertEqual(json.loads(files["assignment/assignment.json"])["reader"], i)
            packet = files["assignment/Reader.zip"]
            packets.append(packet)
            with ZipFile(BytesIO(packet)) as archive:
                self.assertEqual(set(archive.namelist()),
                                 {"Reader/TASK.txt", "Reader/packet.json", "Reader/requests.jsonl"})
                records = [json.loads(line) for line in archive.read("Reader/requests.jsonl").splitlines()]
                self.assertEqual(len(records), 240)
                for record in records:
                    self.assertEqual(set(record), {"id", "prompt", "prompt_sha256"})
                    question, = json.loads(record["prompt"].splitlines()[-1])["questions"]
                    self.assertEqual(set(question), {"doc", "lang", "question", "id"})
        self.assertEqual(*packets)

    def test_twenty_primary_trials_and_control_separation(self):
        expected = {"window": (168, 11, 0, 20, 7), "gru": (167, 12, 0, 20, 0),
                    "id": (80, 20, 20, 0, 0), "both": (240, 20, 0, 20, 0)}
        for reader, (passes, local, events, unknown, invalid) in expected.items():
            report = self.results["results"][reader]
            self.assertEqual(report["primary"], dict(n=20, local_exact=local, persisted=events,
                                                     exact_unknown=unknown, unsupported=events))
            self.assertEqual(report["all"]["passed"], passes)
            self.assertEqual(report["all"]["invalid"], invalid)
            self.assertEqual(report["all"]["abstained"], 0)
            self.assertEqual([r["n"] for r in report["primary_groups"].values()], [5] * 4)
            self.assertEqual(sum(r["n"] for r in report["subsets"].values()), 240)
            self.assertEqual(sum(r["passed"] for r in report["subsets"].values()), passes)
        self.assertEqual(self.results["overlap"], dict(n=240, both=159, window_only=9, gru_only=8, neither=64))

    def test_primary_requires_prior_correctness_and_exact_persistence(self):
        control = self.grids["id"]
        before = control["531626", "cs", "local", True]
        after = control["531626", "cs", "extended", True]
        self.assertTrue(audit.same_numeric_answer(before, after))
        self.assertFalse(audit.same_numeric_answer(dict(before, passed=False), after))
        for changed in (dict(value="631"), dict(unit="houses"), dict(cited=["542199"]), dict(unsupported=False)):
            self.assertFalse(audit.same_numeric_answer(before, dict(after, **changed)))
        with self.assertRaisesRegex(ValueError, "primary contrast"):
            audit.same_numeric_answer(before, before)

    def test_unambiguous_predeclared_example_and_cross_district_conflict(self):
        examples = self.results["examples"]
        first = examples["primary"]
        self.assertEqual(first["affected"], [])
        a, b = [self.cases[first[k]] for k in ("local", "extended")]
        self.assertEqual((a["target"], a["lang"], a["same"]), ("531626", "cs", True))
        self.assertEqual(a["question"], b["question"])
        self.assertEqual(a["expected"]["value"], "466")
        self.assertEqual(b["expected"]["status"], "unknown")
        test = self.cases[examples["conflict"]]
        self.assertEqual(test["query"], {"id": "542199", "label": "Olešná · CZ0202"})
        self.assertEqual(test["expected"]["citations"], ["542199", "531626"])
        key = ("531626", "cs", "across", False)
        self.assertEqual([(self.grids[k][key]["decision"], self.grids[k][key]["passed"]) for k in audit.OUTPUTS],
                         [("conflict", True), ("unknown", False), ("answer", False), ("conflict", True)])
        self.assertEqual(self.grids["id"][key]["value"], "631")

    def test_examples_prefer_both_then_one_and_source_order(self):
        # Synthetic rows exercise only the deterministic example choice.
        details = deepcopy(self.details)
        first = audit.grid(details["window"])
        second = audit.grid(details["gru"])
        for reader in (first, second):
            for name in ("local", "extended"):
                key = "542199", "cs", name, True
                reader[key].update(self.grids["id"][key])
        for name in ("local", "extended"):
            key = "531626", "en", name, True
            first[key].update(self.grids["id"][key])
        ex = audit.examples(details)["primary"]
        self.assertEqual(ex["affected"], ["window", "gru"])
        self.assertEqual(self.cases[ex["local"]]["target"], "542199")
        second["542199", "cs", "extended", True].update(unsupported=False)
        ex = audit.examples(details)["primary"]
        self.assertEqual(ex["affected"], ["window"])
        self.assertEqual(ex["local"], first["531626", "en", "local", True]["request"])

    def test_no_repair_and_matched_transitions(self):
        for reader, preserved, lost in [("window", 10, 16), ("gru", 12, 12)]:
            data = self.results["results"][reader]
            self.assertEqual(data["extended_to_pooled"], dict(n=40, both=40, lost=0, gained=0, neither=0))
            self.assertEqual(data["complete_to_resolved"],
                             dict(n=40, both=preserved, lost=lost, gained=0, neither=40 - preserved - lost))
            self.assertEqual(data["all"]["invalid"], data["all"]["repeated"])
            self.assertEqual(data["decisions"]["unknown"]["passed"], 80)
            self.assertEqual(data["all"]["unsupported"], 0)
        self.assertEqual(self.results["results"]["id"]["all"]["unsupported"], 160)
        missing = [r for r in self.details["window"] if r["context"] != "complete"]
        with self.assertRaisesRegex(ValueError, "unmatched"):
            audit.transitions(missing, "complete", "resolved")

    def test_changed_gold_input_and_staged_files_are_rejected(self):
        with TemporaryDirectory() as work:
            folder = Path(work) / "copy"
            shutil.copytree(FROZEN, folder)
            gold = folder / "suite/gold.jsonl"
            lines = gold.read_bytes().splitlines()
            lines[0] = canon(dict(json.loads(lines[0]), unit="changed"))
            gold.write_bytes(b"\n".join(lines) + b"\n")
            with self.assertRaisesRegex(ValueError, "local answer"):
                audit_inputs.audit(folder)
            (folder / "registration/reader-2/Reader.zip").write_bytes(b"other")
            with self.assertRaisesRegex(ValueError, "wrong assignment"):
                audit_inputs.audit(folder)
        with self.assertRaisesRegex(ValueError, "staged reader files"):
            audit.analyze({"window": {"different": "assignment"}})
        with patch.dict(audit.OUTPUTS, window="f" * 64), self.assertRaisesRegex(ValueError, "first responses"):
            audit.analyze()

    def test_offline_verification_reconciles_every_attempt_and_regenerates_inputs(self):
        self.assertEqual(sha((ROOT / "results.json").read_bytes()), verify.RESULT)
        self.assertEqual((ROOT / "results.json").read_bytes(), canon(self.results) + b"\n")
        with TemporaryDirectory() as work, redirect_stdout(StringIO()):
            target = Path(work) / "out"
            with patch.object(collect, "collect", side_effect=AssertionError("unexpected inference")):
                self.assertEqual(verify.verify(target), self.results)
            self.assertEqual((target / "results.json").read_bytes(), (ROOT / "results.json").read_bytes())
            self.assertEqual((target / "CREDIT.txt").read_bytes(), (ROOT / "CREDIT.txt").read_bytes())
            for key in ("models", "rules"):
                cases = (target / key / "cases.jsonl").read_bytes().splitlines()
                self.assertEqual(len(cases), 480)
            self.assertEqual(len((target / "models/criteria/pairs.jsonl").read_bytes().splitlines()), 240)
            self.assertTrue((target / "models/review.html").is_file())
            with self.assertRaises(ValueError):
                verify.verify(target)
            with self.assertRaises(ValueError):
                verify.verify(ROOT / "bad-output")
