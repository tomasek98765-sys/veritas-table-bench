"""Mechanics only. The all-ones seed is a development fixture for the study code."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import table_changes, table_design, table_results, table_trial
from veritas.protocol import Study, digest, encoded, suites
from veritas.study import example


class TableDesignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name) / "draw"
        cls.study, cls.families = table_changes.draw(cls.root, "1" * 32)
        cls.index = table_design.groups(cls.study, cls.families)
        cls.readers = [example(cls.study.packet, k) for k in ("id", "both")]

    def test_count_each_request_exactly_once_and_pin_fixture_bytes(self):
        self.study.verify(self.root / "packet")
        self.assertEqual(self.study.packet.sha256, "4e17bc0edd7f5c1a1282d2b5905f3f8e3691eb7dc252f1057dd179dd93ff026b")
        self.assertEqual(len(self.index), 96)
        self.assertEqual({key for item in self.index for key in item["requests"].values()},
                         {item["id"] for item in self.study.packet.records})
        self.assertEqual({f.name for f in (self.root / "packet").iterdir()},
                         {"TASK.txt", "packet.json", "requests.jsonl"})

    def test_invalid_seed_or_prior_output_never_replaces_a_draw(self):
        for seed in ("", "0"*31, "A"*32, "a"*33, "g"*32, "a"*32+"\n"):
            with self.subTest(seed=seed), self.assertRaisesRegex(ValueError, "hexadecimal"):
                table_changes.draw(self.root.parent / "other", seed)
        with self.assertRaisesRegex(ValueError, "exists"):
            table_changes.draw(self.root, "2"*32)
        self.study.verify(self.root / "packet")

    def test_duplicate_tables_and_changed_template_fail(self):
        changed = deepcopy(self.families)
        changed[0]["documents"]["update"] = changed[-1]["documents"]["update"]
        with self.assertRaises(ValueError):
            table_design.groups(self.study, changed)
        changed = deepcopy(self.families)
        changed[0]["template"] = "plain"
        with self.assertRaisesRegex(ValueError, "template"):
            table_design.groups(self.study, changed)

    def test_detect_unrelated_row_edit_despite_valid_gold(self):
        from shutil import copytree
        with TemporaryDirectory() as tmp:
            source = copytree(self.root / "suite", Path(tmp) / "suite")
            table = self.families[0]["documents"]["update"]
            path = source / "documents" / (table + ".csv")
            gold = self.study.collection["custom"]
            involved = {c for q, g in zip(gold.questions, gold.gold) if q["doc"] == table for c in g["citations"]}
            row = next(r for r in gold.documents[table] if r["id"] not in involved)
            before = path.read_text(encoding="utf-8")
            path.write_text(before.replace("," + row["value"] + ",", ",3411.10,"), encoding="utf-8")
            compatible = Study.create(suites(str(source)))
            with self.assertRaisesRegex(ValueError, "one updated cell"):
                table_design.groups(compatible, self.families)

    def test_two_measured_lookup_rules_and_ordered_pairs(self):
        report, ordinary, cases = table_results.evaluate(self.study, self.families, self.readers)
        self.assertEqual(len(cases), 1152)
        self.assertEqual([r["counts"]["passed"] for r in ordinary["runs"]], [72, 144])
        first, second = report["runs"]
        self.assertEqual((first["counts"]["unsupported"], first["counts"]["unsupported_in_cited_row"]),
                         (144, 144))
        self.assertEqual((first["counts"]["affected"], second["counts"]["affected"]), (96, 0))
        self.assertEqual((first["complete_families"], second["complete_families"]), (0, 6))
        self.assertEqual([second["by_lang"][lang]["all_six"] for lang in ("en", "cs")], [12, 12])
        self.assertEqual(second["by_template"]["plain"]["all_six"], 24)
        self.assertEqual(report["comparisons"], [{"baseline": 1, "candidate": 2, "both": 0, "baseline_only": 0,
                                                 "candidate_only": 24, "neither": 72}])
        self.assertIn(first["first_unsupported"], table_results.markdown(report))
        self.assertIsNone(second["first_unsupported"])

    def test_first_failure_uses_family_then_request_id_order(self):
        report, _, cases = table_results.evaluate(self.study, self.families, self.readers[:1])
        rank = {uid: g["family"] for g in self.index for uid in g["requests"].values()}
        for field, match in (("first_failure", lambda c: not c["passed"]),
                             ("first_unsupported", lambda c: c["unsupported_number"])):
            earliest = next(uid for n in range(1, 25) for uid in sorted(rank)
                            if rank[uid] == n and any(c["request"] == uid and match(c) for c in cases))
            self.assertEqual(report["runs"][0][field], earliest)

    def test_missing_attempt_is_rejected_and_transport_failure_counts(self):
        run = deepcopy(self.readers[1])
        entry = next(row for row in self.index if row["template"] == "plain")
        uid = entry["requests"]["updated"]
        run.responses[uid].update(outcome="timeout", output=None)
        run = type(run).create(self.study.packet, run.system, list(run.responses.values()))
        report, _, _ = table_results.evaluate(self.study, self.families, [run])
        result = report["runs"][0]
        self.assertEqual((result["counts"]["all_six"], result["complete_families"], result["counts"]["invalid"]),
                         (23, 5, 1))
        run.responses.pop(uid)
        with self.assertRaises(ValueError):
            type(run).create(self.study.packet, run.system, list(run.responses.values()))

    def test_plan_binds_group_metric_reader_order_and_versions(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            systems = [{k: v for k, v in r.system.items() if k != "date"} for r in self.readers]
            pin = table_trial.plan(self.study, self.families, systems, out / "planned")
            path = out / "planned/tables-plan.json"
            doc = json.loads(path.read_bytes())
            self.assertEqual(doc["primary"], "exact_on_all_six_table_versions")
            self.assertEqual(doc["request_measure"], "exact_on_all_requests")
            self.assertEqual(doc["groups_sha256"], digest(encoded(self.index) + b"\n"))
            args = self.study, self.families
            report = table_trial.compare(*args, self.readers, path, pin, out / "results", html=True)
            self.assertEqual(report["plan"]["sha256"], pin)
            self.assertEqual(json.loads((out / "results/tables.json").read_bytes()), report)
            self.assertTrue((out / "results/review.html").is_file())
            invalid = out / "bad"
            with self.assertRaisesRegex(ValueError, "separately"):
                table_trial.compare(*args, self.readers, path, "f"*64, invalid)
            with self.assertRaisesRegex(ValueError, "order"):
                table_trial.compare(*args, self.readers[::-1], path, pin, invalid)
            doc["primary"] = "exact_on_all_requests"
            path.write_bytes(encoded(doc) + b"\n")
            with self.assertRaisesRegex(ValueError, "plan differs"):
                table_trial.compare(*args, self.readers, path, digest(path.read_bytes()), invalid)
            self.assertFalse(invalid.exists())

    def test_rebuild_rejects_changed_design_outside_the_packet(self):
        from shutil import copytree
        with TemporaryDirectory() as tmp:
            clone = copytree(self.root, Path(tmp) / "draw")
            study, families = table_trial.load(clone)
            self.assertEqual(study.packet.sha256, self.study.packet.sha256)
            families[0]["selector"] = "label"
            (clone / "families.json").write_bytes(encoded(families) + b"\n")
            with self.assertRaisesRegex(ValueError, "families.json"):
                table_trial.load(clone)
