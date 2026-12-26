"""Freeze bilingual query pairs before issuing work. Do not change the primary score."""

from copy import deepcopy
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tests.test_fresh_study import build, main
from tests.test_key_review import decisions
from tools import fresh_study as fresh, language_pairs as pairs
from veritas.datasets import create_suite
from veritas.protocol import Study, digest, encoded, suites
from veritas.study import example, example_system
from veritas.study_metrics import score
from veritas.submission import Submission


class RegisteredLanguages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.suite = build(cls.root / "source")
        cls.study = Study.create(suites(str(cls.suite)))
        cls.lock = cls.root / "registration"
        cls.systems = [example_system(method) for method in ("id", "both")]
        review = cls.root / "check.json"
        # Generated labels are a format fixture only. They are never an independent human review.
        review.write_bytes(encoded(decisions(cls.study)))
        output = main("plan", "--suite", cls.suite, "--practice", "--key-review", review,
                      "--require-full-pairing", "--out", cls.lock)
        raw = (cls.lock / fresh.RECEIPT).read_bytes()
        cls.pin, cls.receipt = digest(raw), json.loads(raw)
        if cls.pin not in output or "Registered 9 CS/EN pairs" not in output:
            raise AssertionError(output)
        cls.runs = []
        for method in ("id", "both"):
            path = cls.root / method
            path.mkdir()
            example(cls.study.packet, method).write(path)
            cls.runs.append(path)
        cls.mapping = pairs.align(cls.study, complete=True)

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.out = self.tmp / "results"

    def test_registered_map_is_evaluator_only_and_packets_unchanged(self):
        saved = self.receipt["language_pairs"]
        self.assertEqual(saved, pairs.coverage(self.mapping))
        self.assertEqual(saved["by_status"], dict(answer=3, conflict=3, unknown=3))
        self.assertEqual(saved["mapping_sha256"], digest((self.lock / fresh.LANGUAGE_MAP).read_bytes()))
        self.assertEqual(self.receipt["key_review_sha256"], digest((self.lock / fresh.KEY_REVIEW).read_bytes()))
        unpaired = self.tmp / "ordinary"
        with patch.object(fresh, "_screen", return_value=self.receipt["screening"]):
            pin, plain = fresh.register(self.suite, self.systems, unpaired, key_review=self.lock / fresh.KEY_REVIEW)
        self.assertNotEqual(self.pin, pin)
        self.assertNotIn("language_pairs", plain)
        self.assertFalse((unpaired / fresh.LANGUAGE_MAP).exists())
        self.assertEqual(plain, {k: v for k, v in self.receipt.items() if k != "language_pairs"})
        for reader in ("reader-1", "reader-2"):
            folder = self.lock / reader
            self.assertEqual({p.name for p in folder.iterdir()}, {"assignment.json", "Reader.zip"})
            for file in folder.iterdir():
                self.assertEqual(file.read_bytes(), (unpaired / reader / file.name).read_bytes())
            with ZipFile(folder / "Reader.zip") as packet:
                self.assertEqual(set(packet.namelist()), {"Reader/TASK.txt", "Reader/packet.json",
                                                          "Reader/requests.jsonl"})

    def test_score_uses_registered_pairs_and_keeps_strict_results(self):
        args = ["--suite", self.suite, "--registration", self.lock, "--sha256", self.pin]
        self.assertIn("Verified 9 registered CS/EN pairs", main("check", *args))
        output = main("score", *args, "--run", self.runs[0], "--run", self.runs[1],
                      "--compare-checks", "--html", "--out", self.out)
        self.assertIn("LANGUAGES.md", output)
        report = json.loads((self.out / "study.json").read_bytes())
        original, _ = score(self.study, [Submission.load(self.study.packet, p) for p in self.runs])
        self.assertEqual(original["runs"], report["runs"])
        self.assertEqual(original["changes"], report["changes"])
        self.assertIn("key_review_sha256", report)
        self.assertEqual(report["registration_sha256"], self.pin)
        self.assertFalse((self.out / fresh.LANGUAGE_MAP).exists())
        languages = report["language_pairs"]
        self.assertEqual(languages["coverage"], self.receipt["language_pairs"])
        change, = languages["changes"]
        self.assertEqual((change["gained_both"], change["lost_both"], change["swapped_single"]), (4, 0, 0))
        self.assertEqual(change["transitions"]["both"]["both"], 5)
        self.assertEqual(change["transitions"]["neither"]["both"], 4)
        summary = (self.out / "LANGUAGES.md").read_text(encoding="utf-8")
        self.assertIn(self.pin, summary)
        self.assertIn(languages["coverage"]["mapping_sha256"], summary)
        for pos, ref in enumerate(languages["readers"], 1):
            folder = self.out / "evidence" / f"reader-{pos}"
            raw = (folder / pairs.FILES[0]).read_bytes()
            self.assertEqual(digest(raw), ref["details_sha256"])
            self.assertEqual(json.loads(raw)["counts"], ref["counts"])
            self.assertIn(f"(evidence/reader-{pos}/{pairs.FILES[1]})", summary)
            self.assertTrue((folder / pairs.FILES[1]).is_file())
            self.assertEqual(ref["responses_sha256"], digest((self.runs[pos-1] / "responses.jsonl").read_bytes()))

    def test_unmatched_suite_cannot_issue_assignments(self):
        single = self.tmp / "single"
        single.mkdir()
        create_suite(self.suite.parent / "power.csv", single, "cs")
        with patch.object(fresh.assign, "issue") as issue, self.assertRaisesRegex(ValueError, "unmatched"):
            fresh.register(single, self.systems, self.out, require_full_pairing=True)
        issue.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_map_cannot_be_substituted_even_with_new_digest(self):
        copy = self.tmp / "copy"
        shutil.copytree(self.lock, copy)
        changed = deepcopy(self.mapping)
        a, b = [item for item in changed["pairs"] if item["expected"] == "unknown"][:2]
        a["en"], b["en"] = b["en"], a["en"]
        (copy / fresh.LANGUAGE_MAP).write_bytes(encoded(changed) + b"\n")
        receipt = dict(self.receipt, language_pairs=pairs.coverage(changed))
        with patch.object(fresh, "_screen", return_value=self.receipt["screening"]):
            for record in (self.receipt, receipt):
                raw = encoded(record) + b"\n"
                (copy / fresh.RECEIPT).write_bytes(raw)
                with self.assertRaisesRegex(ValueError, "CS/EN map"):
                    fresh.verify(self.suite, copy, digest(raw), submissions=self.runs, out=self.out)
                self.assertFalse(self.out.exists())
            with self.assertRaisesRegex(ValueError, "independently recorded"):
                fresh.verify(self.suite, copy, self.pin)

    def test_incomplete_report_is_never_delivered(self):
        with patch.object(fresh, "_screen", return_value=self.receipt["screening"]), \
                patch.object(pairs, "write", side_effect=ValueError("incomplete language report")), \
                self.assertRaisesRegex(ValueError, "incomplete language report"):
            fresh.verify(self.suite, self.lock, self.pin, submissions=self.runs, out=self.out)
        self.assertFalse(self.out.exists())

    def test_reversed_switches_and_losses_survive_equal_totals(self):
        # Move the failed pair within one stratum, keeping every status denominator identical.
        a, b = [item for item in self.mapping["pairs"] if item["expected"] == "unknown"][:2]
        c, d = [item for item in self.mapping["pairs"] if item["expected"] == "answer"][:2]

        def trial(failed):
            run = example(self.study.packet, "both")
            for uid in failed:
                run.responses[uid].update(outcome="timeout", output=None)
            _, cases = score(self.study, [run])
            return pairs.analyze(self.study, run, cases, self.mapping)

        first = trial([a["en"], b["cs"], c["en"], c["cs"]])
        second = trial([a["cs"], b["en"], d["en"], d["cs"]])
        second["pairs"].reverse()
        self.assertEqual(first["counts"], second["counts"])
        self.assertEqual(first["by_status"], second["by_status"])
        result = pairs.comparison([first, second], self.mapping)
        change, = result["changes"]
        self.assertEqual((change["gained_both"], change["lost_both"], change["swapped_single"]), (1, 1, 2))
        transitions = change["transitions"]
        self.assertEqual(transitions["cs_only"]["en_only"], 1)
        self.assertEqual(transitions["en_only"]["cs_only"], 1)
        self.assertEqual(transitions["both"]["both"], 5)
        self.assertEqual(sum(sum(row.values()) for row in transitions.values()), 9)
        self.assertEqual(pairs.comparison([first], self.mapping)["changes"], [])
        second["pairs"][0]["en"] = second["pairs"][1]["en"]
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            pairs.comparison([first, second], self.mapping)
