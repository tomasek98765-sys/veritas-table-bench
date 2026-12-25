"""Regression checks for the matched-pair evidence and attribution."""

from __future__ import annotations

from collections import Counter
import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from zipfile import ZipFile

from . import audit, audit_inputs, collect, prepare
from .audit_inputs import ROOT, PINS, canon, sha


class Districts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = audit_inputs.audit(ROOT / "frozen")
        cls.registered = json.loads((ROOT / "results/recount.json").read_bytes())
        cls.example = cls.registered["example"]["request"]
        cls.raw = {kind: audit.transcripts(kind, cls.cases, i) for i, kind in enumerate(audit.FILES, 1)}

    def test_population_and_balance(self):
        rows = prepare.source()
        self.assertEqual(len(rows), 50)
        self.assertEqual(rows[0], dict(id="CZ0411", label="Cheb", age_2024="43.2", age_2025="43.6"))
        self.assertEqual(rows[2], dict(id="CZ0413", label="Sokolov", age_2024="43.2", age_2025="43.5"))
        self.assertEqual(rows[-1], dict(id="CZ0806", label="Ostrava-město", age_2024="43.6", age_2025="43.8"))
        self.assertEqual(Counter(y for _, _, y in prepare.matches(rows)), {2024: 6, 2025: 6})
        layout = Counter((c["factors"]["year"], c["factors"]["before"], c["lang"], c["factors"]["tied"],
                          c["factors"]["direction"]) for c in self.cases.values())
        self.assertEqual((len(layout), set(layout.values())), (32, {18}))
        self.assertEqual(len({c["factors"]["target"] for c in self.cases.values()}), 24)

    def test_prompt_is_independent_of_factors(self):
        with ZipFile(ROOT / "frozen/Districts-576.zip") as packet:
            record = json.loads(packet.read("Reader/requests.jsonl").splitlines()[0])
        prefix, body, _ = record["prompt"].rsplit("\n", 2)
        for key in ("query", "expected", "pair", "target"):
            altered = json.loads(body)
            altered["questions"][0][key] = "spoiler"
            prompt = prefix + "\n" + canon(altered).decode() + "\n"
            with self.assertRaisesRegex(ValueError, "metadata"):
                audit_inputs.interpret(dict(record, prompt=prompt, prompt_sha256=sha(prompt.encode())),
                                       audit_inputs.population(), audit_inputs.targets())

    def test_independent_derivation_checks_reference_and_annotation(self):
        for name, old, new in (("suite/gold.jsonl", b"43.2", b"44.2"),
                               ("factors.json", b'"before":true', b'"before":false')):
            with tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp) / "copy"
                shutil.copytree(ROOT / "frozen", folder)
                path = folder / name
                path.write_bytes(path.read_bytes().replace(old, new, 1))
                with self.assertRaisesRegex(ValueError, "registered answer|annotation"):
                    audit_inputs.audit(folder)

    def test_different_credits_and_reader_files_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "copy"
            shutil.copytree(ROOT / "frozen", folder)
            for name in ("CREDIT.txt", "window/assignment.json", "gru/Reader.zip", "plan.json", "pins.json"):
                path = folder / name
                data = path.read_bytes()
                path.write_bytes(data + b" ")
                with self.assertRaises(ValueError):
                    audit_inputs.read_pins(folder)
                path.write_bytes(data)

    def test_each_operator_receives_only_one_fit_and_no_key(self):
        for kind in audit.FILES:
            files = collect.inputs(ROOT / "frozen", kind)
            receipt = json.loads((ROOT / "original" / f"{kind}-receipt.json").read_bytes())
            self.assertEqual(collect.inventory(files), receipt["inputs"])
            self.assertEqual(files["CREDIT.txt"], (ROOT / "CREDIT.txt").read_bytes())
            self.assertEqual([k for k in files if k.endswith(".npz")], ["weights.npz"])
            self.assertEqual({k for k in files if k.endswith(".json")}, {"assignment/assignment.json"})
            self.assertFalse(any("gold" in k or "train" in k or "result" in k or "factors" in k for k in files))

    def test_all_independent_verdicts_and_counts(self):
        report = audit.analyze(ROOT / "results")
        self.assertEqual(canon(report), canon(self.registered))
        for kind, expected in (("window", (401, 139, 179, 25, 10)), ("gru", (432, 168, 188, 12, 4))):
            r = report[kind]
            self.assertEqual((r["counts"]["passed"], r["counts"]["answer_passed"],
                              r["details"]["answer_value_unit"], r["matched"]["masked"],
                              r["matched"]["masked_then_still_copied"]), expected)
            self.assertEqual(len(r["masked_and_counterpart"]), expected[3])
        self.assertEqual(report["paired"]["both"], 369)
        self.assertEqual(report["paired"]["neither"], 112)

    def test_first_example_both_years(self):
        c = self.cases[self.example]
        self.assertEqual((c["lang"], c["factors"]["target"], c["factors"]["competitor"]),
                         ("cs", "CZ0413", "CZ0411"))
        self.assertEqual(self.example, "q-d2406e49703fd68204c00cbe")
        for raw in self.raw.values():
            rec = audit.observation(c, raw[self.example])
            self.assertTrue(rec["masked"])
            other = "q-da268cd6f69bca661080061e"
            rec = audit.observation(self.cases[other], raw[other])
            self.assertEqual(rec["category"], "different_age")
            self.assertTrue(rec["value_ok"] and rec["failed"])
            self.assertFalse(rec["masked"])

    def test_missing_extra_and_duplicate_evidence(self):
        c = self.cases[self.example]
        value = json.loads(self.raw["window"][self.example])
        for rows, category in (([], "missing"), (["CZ0413", "CZ0411"], "other"),
                               (["CZ0413"], None), (["CZ0411"], "same_age"), (["CZ0412"], "different_age")):
            result = audit.observation(c, json.dumps(dict(value, citations=rows)))
            self.assertEqual(result["category"], category)
            self.assertEqual(result["failed"], category is not None)
        invalid = audit.observation(c, json.dumps(dict(value, citations=["CZ0411", "CZ0411"])))
        self.assertTrue(invalid["counts"]["invalid"])
        self.assertFalse(invalid["value_ok"])

    def test_reject_swapped_verdict_even_with_identical_totals(self):
        rows = audit_inputs.lines(ROOT / "results/cases.jsonl")
        row = copy.deepcopy(next(s for s in rows if s["request"] == self.example and s["run"] == 1))
        c = self.cases[self.example]
        rec = audit.observation(c, self.raw["window"][self.example])
        audit.verify_case(c, rec, row, 1)
        for key, value in (("request", "q-other"), ("case", "d123"), ("lang", "en"),
                           ("passed", True), ("weak_checks_passed", []), ("failure", "empty")):
            with self.assertRaisesRegex(ValueError, "verdict"):
                audit.verify_case(c, rec, dict(row, **{key: value}), 1)

    def test_rebuild_registration(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "study"
            self.assertEqual(prepare.build(folder), PINS)
            self.assertEqual(self.cases, audit_inputs.audit(folder))
            with self.assertRaises(FileExistsError):
                prepare.build(folder)
