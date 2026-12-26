"""Bilingual first replies, incomplete coverage and a reproducible contribution receipt."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import language_pairs as pairs, review_run
from tools.prices import order_suite
from veritas.protocol import Study, digest, encoded, suites
from veritas.study import example, example_system
from veritas.study_metrics import score
from veritas.submission import Submission


class PairedReviews(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.suite = order_suite(self.root / "suite")
        self.study = Study.create({"custom": self.suite})
        self.index = pairs.align(self.study, complete=True)
        self.by_status = {s: [p for p in self.index["pairs"] if p["expected"] == s] for s in pairs.STATES}
        self.clean = {self.study.ids["custom", ref["id"]]: {k: v for k, v in ref.items() if k != "pair"}
                      for ref in self.suite.gold}
        for uid, record in self.clean.items():
            record["id"] = uid

    def submission(self, edits=None):
        rows = []
        for record in reversed(self.study.packet.records):
            uid = record["id"]
            answer = (edits or {}).get(uid, self.clean[uid])
            output = encoded(answer).decode() if isinstance(answer, dict) else answer
            rows.append(dict(id=uid, prompt_sha256=record["prompt_sha256"],
                             output=output, outcome="timeout" if answer is None else "response"))
        return Submission.create(self.study.packet, example_system("both"), rows)

    def evaluate(self, edits=None):
        run = self.submission(edits)
        _, cases = score(self.study, [run])
        return pairs.analyze(self.study, run, list(reversed(cases)), self.index)

    def test_exact_on_all_orders_independent_of_submission_and_score_order(self):
        result = self.evaluate()
        self.assertEqual(result["coverage"]["by_status"], dict(answer=12, conflict=12, unknown=6))
        for name in ("both", "same", "comparable", "pairs"):
            self.assertEqual(result["counts"][name], 30)
        self.assertEqual(result["counts"]["switched"], 0)

    def test_decimal_equivalence_reversed_sets_and_same_error(self):
        a, b = self.by_status["answer"][:2]
        conflict = self.by_status["conflict"][0]["cs"]
        row = self.clean[conflict]
        changed = {conflict: dict(row, citations=row["citations"][::-1])}
        for lang, value in (("cs", "−0000,000"), ("en", "+0.0")):
            uid = a[lang]
            changed[uid] = dict(self.clean[uid], value=value)
        uid = b["en"]
        changed[uid] = dict(self.clean[uid], value="0.00000000000000000000000000001", unit="private")
        report = self.evaluate(changed)
        c = report["counts"]
        self.assertEqual((c["both"], c["cs_only"], c["same_failed"], c["unit_changed"], c["value_changed"]),
                         (28, 1, 1, 1, 1))
        self.assertNotIn("private", json.dumps(report))

    def test_changed_evidence_alone_and_tied_totals_with_opposite_errors(self):
        cs, en = self.by_status["answer"][0]["cs"], self.by_status["answer"][1]["en"]
        c = self.evaluate({k: dict(self.clean[k], citations=["unrelated"]) for k in (cs, en)})["counts"]
        self.assertEqual((c["both"], c["cs_only"], c["en_only"], c["neither"]), (28, 1, 1, 0))
        self.assertEqual((c["switched"], c["citations_only"], c["citations_changed"]), (2, 2, 2))

    def test_unavailable_pairs_do_not_enter_content_agreement(self):
        a, b, d = self.by_status["conflict"][:3]
        uid = b["en"]
        repeat = [self.clean[uid]["citations"][0]] * 2
        changes = {a["cs"]: None, b["en"]: dict(self.clean[uid], citations=repeat),
                   d["cs"]: "not-a-response", d["en"]: self.clean[d["cs"]]}
        report = self.evaluate(changes)
        c = report["counts"]
        self.assertEqual([c[f] for f in pairs.VALIDITY], [27, 1, 1, 1])
        self.assertEqual((c["same"], c["same_failed"], c["neither"], c["non_answer_comparable"]), (27, 0, 1, 15))
        self.assertTrue(all(row["differences"] is None and row["unsupported"] is None
                            for row in report["pairs"] if row["validity"] != "comparable"))
        self.assertNotIn("not-a-response", json.dumps(report))

    def test_numeric_claims_and_abstentions_are_separate_from_format_failures(self):
        a, b, d, e = self.by_status["unknown"][:4]
        number = dict(status="answer", value="100", unit="people", citations=[])
        abstain = dict(status="abstain", value=None, unit=None, citations=[])
        changed = {uid: dict(number, id=uid) for uid in (a["cs"], b["en"], d["cs"], d["en"], e["cs"])}
        changed.update({a["en"]: dict(abstain, id=a["en"]), e["en"]: None})
        c = self.evaluate(changed)["by_status"]["unknown"]
        self.assertEqual([c["unsupported_" + k] for k in pairs.OUTCOMES], [1, 1, 1, 2])
        self.assertEqual((c["cs_unsupported"], c["en_unsupported"], c["en_unusable"]), (3, 2, 1))
        self.assertEqual((c["same_failed"], c["status_changed"]), (1, 2))

    def test_reject_incomplete_or_reused_ids_and_different_verdicts(self):
        run = self.submission()
        _, cases = score(self.study, [run])
        wrong = deepcopy(self.index)
        wrong["pairs"].append(wrong["pairs"][0])
        for rows, mapping in ((cases, wrong), (cases[1:], self.index), (cases + cases[:1], self.index)):
            with self.assertRaises(ValueError):
                pairs.analyze(self.study, run, rows, mapping)
        cases[0]["passed"] = False
        with self.assertRaisesRegex(ValueError, "verdict"):
            pairs.analyze(self.study, run, cases, self.index)

    def test_repeated_selector_with_no_variant_key_remains_ambiguous(self):
        item = self.suite.questions[0]
        self.suite.questions.append(dict(item, id="repeat", question=item["question"] + " ?"))
        self.suite.gold.append(dict(self.suite.gold[0], id="repeat"))
        study = Study.create({"custom": self.suite})
        coverage = pairs.coverage(pairs.align(study))
        self.assertEqual((coverage["pairs"], coverage["ambiguous"]), (29, 3))
        with self.assertRaisesRegex(ValueError, "require-full-pairing"):
            pairs.align(study, complete=True)

    def test_review_uses_explicit_coverage_without_changing_original_receipts(self):
        sub = self.root / "submission"
        sub.mkdir()
        study = Study.create(suites("all"))
        example(study.packet, "id").write(sub)
        plain = review_run.review("public-500", sub, self.root / "plain")
        self.assertNotIn("language_pairs", plain)
        out = self.root / "partial"
        receipt = review_run.review("public-500", sub, out, languages=True)
        self.assertEqual(receipt["language_pairs"]["coverage"]["pairs"], 2)
        self.assertEqual(receipt["language_pairs"]["coverage"]["unmatched"], 496)
        self.assertIn("incomplete_language_pairing", receipt["flags"])
        for name in pairs.FILES:
            self.assertEqual(receipt["files"][name], digest((out / name).read_bytes()))
        for name, value in plain["files"].items():
            self.assertEqual(receipt["files"][name], value)
        with self.assertRaisesRegex(ValueError, "require-full-pairing"):
            review_run.review("public-500", sub, self.root / "rejected", require_full_pairing=True)
        self.assertFalse((self.root / "rejected").exists())

    def test_cli_full_pairing_implies_the_report_and_keeps_regular_scoring(self):
        sub, out = self.root / "sub", self.root / "out"
        sub.mkdir()
        packet = self.root / "packet"
        packet.mkdir()
        self.study.packet.write(packet)
        self.submission().write(sub)
        command = ["review_run", "--suite", str(self.suite.root), "--packet", str(packet),
                   "--submission", str(sub), "--out", str(out), "--require-full-pairing", "--evidence"]
        with patch.object(sys, "argv", command), redirect_stdout(io.StringIO()) as result, redirect_stderr(io.StringIO()):
            self.assertEqual(review_run.main(), 0)
        self.assertIn("30 CS/EN pairs", result.getvalue())
        receipt = json.loads((out / "review.json").read_bytes())
        self.assertEqual(receipt["language_pairs"]["counts"]["both"], 30)
        self.assertEqual(receipt["evidence"]["total"], 60)
