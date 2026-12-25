"""Independent tests for the four-way grouping and its matched treatment comparison."""

from collections import Counter
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from . import audit, audit_inputs, collect, verify
from .audit_inputs import FROZEN, ROOT, canon, sha


class Placement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = audit_inputs.audit()
        cls.summary, cls.rows, _, _ = audit.analyze(cases=cls.cases)

    def test_paired_coverage_and_no_reuse_of_original_ids(self):
        cases = list(self.cases.values())
        self.assertEqual(len(cases), 768)
        self.assertEqual(Counter(Counter(c["original"] for c in cases).values()), {4: 192})
        self.assertFalse(set(self.cases).intersection(audit_inputs.base.audit()))
        for k in ("window", "gru"):
            files = collect.materials(k)
            self.assertEqual(sha(files["assignment/Reader.zip"]), audit_inputs.registration(FROZEN)[1]["task"])
            self.assertEqual(json.loads(files["assignment/assignment.json"])["system"]["exposure"], "public")
            self.assertEqual([p for p in files if p.endswith(".npz")], ["weights.npz"])
            self.assertFalse(any("gold" in p or "train" in p or "results" in p or "suite/" in p for p in files))

    def test_each_example_is_chosen_before_seeing_its_display_order(self):
        selected = self.summary["example"]
        a, b = [self.cases[selected[k]] for k in audit.POSITIONS]
        self.assertEqual((a["case"], b["case"]), ("p029", "p030"))
        self.assertEqual(a["original"], b["original"])
        for field in ("query", "rows", "lang", "doc"):
            self.assertEqual(a[field], b[field])
        self.assertEqual(a["expected"]["citations"], ["B011", "B043"])
        self.assertEqual(a["question"].split(". ", 1)[1], b["question"].rsplit(" Use", 1)[0])
        self.assertEqual(Counter(a["question"]), Counter(b["question"]))
        reverse = {k: list(reversed(v)) for k, v in self.rows.items()}
        self.assertEqual(audit.example(self.cases, reverse), selected)

    def test_equal_aggregate_scores_can_hide_different_errors(self):
        results = self.summary["results"]
        self.assertEqual(self.summary["overlap"], {"both": 703, "window_only": 14, "gru_only": 14, "neither": 37})
        for name, unknown, duplicate, stable in [("window", 42, 9, 163), ("gru", 39, 12, 166)]:
            v = results[name]
            self.assertEqual(v["all"], dict(n=768, passed=717, invalid=duplicate, duplicate=duplicate,
                                           unknown=unknown, unsupported=0))
            self.assertEqual(v["variants"]["4"], stable)
            self.assertEqual(v["all_lookups"], 96)
            self.assertEqual(v["all_conflicts"], stable - 96)
        self.assertEqual(results["both"]["variants"]["4"], 192)
        self.assertEqual(canon(self.summary) + b"\n", (ROOT / "results.json").read_bytes())
        self.assertEqual(sha((ROOT / "results.json").read_bytes()), verify.RESULT)

    def test_primary_contrast_and_zero_net_switch(self):
        report = self.summary["results"]
        for name, lost in [("window", 6), ("gru", 1)]:
            rows = report[name]["paired"]
            self.assertEqual(rows["source_en_conflict"]["delta"], -lost)
            self.assertEqual(rows["source_en_conflict"]["before_only"], lost)
            self.assertEqual(rows["source_en_conflict"]["after_only"], 0)
            for x in rows.values():
                self.assertEqual(x["before"]["passed"] + x["delta"], x["after"]["passed"])
                self.assertEqual(x["both"] + x["before_only"] + x["after_only"] + x["neither"], 48)
        paired = report["gru"]["paired"]["selectors_en_conflict"]
        self.assertEqual((paired["before_only"], paired["after_only"], paired["delta"]), (1, 1, 0))

    def test_repeated_member_or_incomplete_request_stops_recount(self):
        rows = [r for r in self.rows["window"] if r["reminder"] == "source"
                and r["lang"] == "en" and r["expected"] == "conflict"]
        with self.assertRaisesRegex(ValueError, "missing or repeated"):
            audit.paired(rows[1:] + [rows[-1]])
        with self.assertRaisesRegex(ValueError, "incomplete"):
            audit.summarize(self.rows["window"][:-1])
        with self.assertRaisesRegex(ValueError, "unrecognized"):
            audit_inputs.parse("Use only a different table. Read the value.", "en")

    def test_modified_files_stop_before_reporting(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "copy"
            shutil.copytree(FROZEN, path)
            key = path / "suite/gold.jsonl"
            text = key.read_text("utf-8")
            key.write_text(text.replace("B031", "B011", 1), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "changed reference"):
                audit_inputs.audit(path)
            assignment = path / "window/assignment.json"
            assignment.write_bytes(assignment.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "changed assignment"):
                audit_inputs.audit(path)
        with self.assertRaisesRegex(ValueError, "outside"):
            verify.verify(ROOT / "wrong-destination")
