"""Verify the reviewer on real archives and small, explicitly constructed test fixtures."""

from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from decimal import Decimal
import io
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import evidence_checks as checks, review_run
from veritas.data import load_suite
from veritas.protocol import Study, digest, encoded
from veritas.study import example
from veritas.study_metrics import score
from veritas.submission import Submission

ROOT = Path(__file__).resolve().parents[1]
DISTRICTS = ROOT / "experiments" / "districts"


class Diagnostics(unittest.TestCase):
    def setUp(self):
        self.gold = dict(status="answer", value="1.50", unit="kg", citations=["A"])
        self.rows = {"A": (Decimal("1.50"), "kg"), "B": (Decimal("1.5"), "kg"),
                     "C": (Decimal("1.50"), "lb"), "D": (Decimal("1.51"), "kg")}

    def classify(self, citations, **kwargs):
        reply = dict(self.gold, id="r", citations=citations, **kwargs)
        item = dict(id="r", outcome="response", output=encoded(reply).decode())
        return checks.inspect_case(self.gold, item, self.rows)

    def test_partition_of_correct_values_with_wrong_citations(self):
        for cited, reason in ((["B"], "same_value_other_row"), (["C"], "different_value"),
                              (["D"], "different_value"), (["missing"], "unknown_row"),
                              (["A", "B"], "multiple_rows"), ([], "missing_rows")):
            counts, flags, bad = self.classify(cited, value="+01,5000", unit=" kg ")
            self.assertIsNone(bad)
            self.assertEqual(flags[0], reason)
            self.assertEqual(sum(counts[k] for k in checks.REASONS), 1)
            self.assertEqual(counts["value_and_unit"], 1)
            self.assertEqual(counts["wrong_evidence"], 1)
            self.assertEqual(counts["exact_answer"], 0)
        self.assertEqual(self.classify(["B"])[1], ["same_value_other_row", "cited_number_failed"])
        self.assertEqual(self.classify(["A"])[1], [])
        self.assertEqual(self.classify(["A", "A"])[1], ["unusable"])

    def test_wrong_value_or_wrong_unit_without_any_rounding(self):
        for values in ({"value": "1.500000000000000000000001"}, {"unit": "Kg"}, {"unit": "lb"}):
            counts, flags, bad = self.classify(["B"], **values)
            self.assertFalse(counts["wrong_evidence"] or counts["value_and_unit"] or bad or flags)

    def test_unknown_abstention_and_missing_output_stay_distinct(self):
        self.gold = dict(status="unknown", value=None, unit=None, citations=[])
        self.assertEqual(self.classify([])[0]["passed"], 1)
        self.assertEqual(self.classify([], status="abstain")[0]["abstained"], 1)
        counts, flags, _ = self.classify(["C"], status="answer", value="1.5", unit="lb")
        self.assertEqual(flags, ["unsupported_number", "cited_number_failed"])
        self.assertEqual(counts["wrong_evidence"], 0)
        for outcome in ("timeout", "refusal", "transport_error", "context_limit"):
            result, flags, failure = checks.inspect_case(
                self.gold, dict(id="r", outcome=outcome, output=None), self.rows)
            self.assertEqual((flags, failure), (["unusable"], outcome))
            self.assertEqual(result["unusable"], 1)
            self.assertEqual(result["unsupported_number"], 0)

    def test_conflict_requires_both_rows_in_any_order_without_number(self):
        self.gold = dict(status="conflict", value=None, unit=None, citations=["A", "B"])
        self.assertEqual(self.classify(["B", "A"])[0]["passed"], 1)
        self.assertEqual(self.classify(["A", "C"])[1], ["wrong_conflict_rows"])
        self.assertEqual(self.classify(["A"])[1], ["wrong_conflict_rows"])
        self.assertEqual(self.classify(["A", "B"], value="1.5", unit="kg")[1], ["unusable"])
        self.assertEqual(self.classify(["A"], value="1.5", unit="kg", status="answer")[1],
                         ["unsupported_number", "cited_number_failed"])


class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.custom = Study.create({"custom": load_suite(ROOT / "benchmark")})
        cls.rule = example(cls.custom.packet, "both")

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.submission = self.tmp / "input"
        self.submission.mkdir()
        self.report = self.tmp / "result"
        self.packet = self.tmp / "reader.zip"
        self.custom.packet.write_zip(self.packet)

    def command(self, *args, submission=None, output=None):
        stream = io.StringIO()
        argv = ["review_run", "--submission", str(submission or self.submission),
                "--out", str(output or self.report), *map(str, args)]
        with patch.object(sys, "argv", argv), redirect_stdout(stream), redirect_stderr(stream):
            try:
                status = review_run.main()
            except SystemExit as exc:
                status = exc.code
        return status, stream.getvalue()

    def test_both_companions_verify_own_packets_without_model_dependencies(self):
        self.assertEqual(set(review_run.REGISTERED_REQUESTS.values()), set(review_run.TASKS))
        for name, count in (("districts-576", 576), ("signal-48", 48)):
            with self.subTest(name=name), patch("subprocess.run", side_effect=AssertionError("model invocation")):
                study, _, _ = review_run._companion(name)
                path = self.tmp / name
                path.mkdir()
                example(study.packet, "both").write(path)
                out = self.tmp / ("out-" + name)
                status, logs = self.command("--task", name, "--html", "--evidence", submission=path, output=out)
                self.assertEqual(status, 0)
                self.assertIn("both wordings", logs)
                receipt = json.loads((out / "review.json").read_bytes())
                self.assertEqual(receipt["wordings"]["groups"], count // 2)
                self.assertEqual(receipt["total"], count)
                self.assertEqual(receipt["evidence"]["value_and_unit"], count // 6)
                if name == "districts-576":
                    self.assertEqual((out / "CREDIT.txt").read_bytes(), (DISTRICTS / "CREDIT.txt").read_bytes())
                for filename, hash_value in receipt["files"].items():
                    self.assertEqual(digest((out / filename).read_bytes()), hash_value)

    def test_public_review_rejects_unseen_and_unregistered_copies(self):
        for name in review_run.COMPANIONS:
            folder, filename, _ = review_run.COMPANIONS[name]
            root = ROOT / "experiments" / folder
            known = root / "original/window"
            code, message = self.command("--task", name, submission=known, output=self.tmp / name)
            if name in ("order-1512", "placement-768"):
                # Both follow-ups explicitly declared prior exposure to the same cases.
                self.assertEqual(code, 0, message)
                self.assertIn("Identical output bytes · window", message)
                receipt = json.loads((self.tmp / name / "review.json").read_bytes())
                if name == "order-1512":
                    self.assertIn("ORDER.md", message)
                    self.assertEqual(receipt["order"]["name_only"], 45)
                    self.assertEqual(receipt["wordings"]["groups"], 756)
                else:
                    self.assertIn("all four wordings", message)
                    self.assertEqual(receipt["wordings"]["groups"], 192)
                    self.assertEqual(receipt["wordings"]["all_passed"], 163)
                    self.assertEqual((receipt["passed"], receipt["invalid"]), (717, 9))
                    self.assertEqual(receipt["files"]["CREDIT.txt"], digest((root / "frozen/CREDIT.txt").read_bytes()))
            else:
                self.assertEqual(code, 2)
                self.assertIn("public", message)
            code, message = self.command("--suite", root / "frozen/suite", "--packet",
                                         root / "frozen" / filename, submission=known)
            self.assertEqual(code, 2)
            self.assertIn("--task " + name, message)
            self.assertFalse(self.report.exists())

    def test_registered_municipal_packets_keep_data_credit_and_control_provenance(self):
        for task, total, passed in [("beroun-576", 576, 192), ("placement-768", 768, 768), ("names-240", 240, 240)]:
            root = ROOT / "experiments" / review_run.COMPANIONS[task][0]
            submission = root / "original/both"
            out = self.tmp / task
            result = review_run.review(task, submission, out, html=True, evidence=True)
            self.assertEqual((result["total"], result["passed"]), (total, passed))
            self.assertEqual(result["matches"], ["both"])
            self.assertTrue(result["requires_human_review"])
            self.assertEqual((out / "CREDIT.txt").read_bytes(), (root / "frozen/CREDIT.txt").read_bytes())
            self.assertTrue((out / "review.html").is_file())
            self.assertEqual("wordings" in result, task == "placement-768")

    def test_reviewer_does_not_trust_different_experiment_metadata(self):
        root = self.tmp / "districts"
        shutil.copytree(DISTRICTS / "frozen", root / "frozen")
        with patch.object(review_run, "EXPERIMENTS", self.tmp):
            for file in ("pins.json", "plan.json", "CREDIT.txt", "Districts-576.zip"):
                path = root / "frozen" / file
                original = path.read_bytes()
                path.write_bytes(original + b" ")
                with self.assertRaises(ValueError):
                    review_run._companion("districts-576")
                path.write_bytes(original)

    def test_custom_run_keeps_unusable_text_out_of_reports_and_fails_after_write(self):
        run = deepcopy(self.rule)
        secret = "unusable, private fixture string"
        next(iter(run.responses.values()))["output"] = secret
        run.write(self.submission)
        status, logs = self.command("--suite", ROOT / "benchmark", "--packet", self.packet,
                                    "--evidence", "--fail-on-invalid")
        self.assertEqual(status, 1)
        self.assertNotIn(secret, logs)
        for file in self.report.iterdir():
            self.assertNotIn(secret.encode(), file.read_bytes())
        result = json.loads((self.report / "evidence.json").read_bytes())
        self.assertEqual(result["counts"]["unusable"], 1)
        self.assertEqual(result["counts"]["total"], len(self.rule.responses))
        lines = (self.report / "findings.jsonl").read_text().splitlines()
        self.assertEqual(result["finding_count"], len(lines))
        self.assertEqual(sum("unusable" in json.loads(t)["flags"] for t in lines), 1)

    def test_ci_checks_fail_independently_on_real_public_records(self):
        source = ROOT / "examples/study/territories/bayes"
        status, log = self.command("--task", "territories-80", "--fail-on-wrong-evidence", submission=source)
        self.assertEqual(status, 1)
        self.assertIn("2 correct conflict decisions", log)
        ids = [json.loads(r)["request"] for r in (self.report / "findings.jsonl").read_bytes().splitlines()]
        self.assertEqual(set(ids), {"q-209906dd6dd1c2562befe457", "q-dad7c5ec699591fb48b8bc82"})
        status, _ = self.command("--task", "territories-80", "--fail-on-unsupported",
                                 submission=source, output=self.tmp / "second")
        self.assertEqual(status, 0)

    def test_unsupported_gate_on_custom_data_and_receipt(self):
        run = deepcopy(self.rule)
        suite = self.custom.collection["custom"]
        q = next(q for q, g in zip(suite.questions, suite.gold) if g["status"] == "unknown")
        key = self.custom.ids["custom", q["id"]]
        run.responses[key]["output"] = encoded(dict(id=key, status="answer", value="42", unit="kg", citations=[])).decode()
        run.write(self.submission)
        code, _ = self.command("--suite", ROOT / "benchmark", "--packet", self.packet, "--fail-on-unsupported")
        self.assertEqual(code, 1)
        r = json.loads((self.report / "review.json").read_bytes())
        self.assertGreaterEqual(r["evidence"]["unsupported_number"], 1)
        self.assertIn("EVIDENCE.md", r["files"])

    def test_citation_gap_gate_keeps_invalid_and_wrong_evidence_distinct(self):
        source = ROOT / "experiments/order/original/window"
        status, log = self.command("--task", "order-1512", "--fail-on-citation-gap", submission=source)
        self.assertEqual(status, 1)
        self.assertIn("42 extra passes", log)
        receipt = json.loads((self.report / "review.json").read_bytes())
        self.assertEqual(receipt["invalid"], 72)
        counts = receipt["evidence"]
        self.assertEqual((counts["citation_gap"], counts["wrong_evidence"], counts["ignoring_citations"]),
                         (42, 0, 1481))
        flags = [json.loads(line) for line in (self.report / "findings.jsonl").read_bytes().splitlines()]
        affected = [row for row in flags if "citation_failure" in row]
        self.assertEqual(len(affected), 42)
        self.assertTrue(all(row["failure"] == "invalid_format" and row["flags"] == ["unusable"]
                            and row["citation_failure"] == "duplicate_row_id" for row in affected))
        status, _ = self.command("--task", "order-1512", "--fail-on-citation-gap",
                                 submission=source.parent / "both", output=self.tmp / "rule")
        self.assertEqual(status, 0)

    def test_mismatch_and_output_inside_inputs_leave_no_review(self):
        self.rule.write(self.submission)
        for args in (("--task", "signal-48"), ("--suite", ROOT / "benchmark"),
                     ("--suite", ROOT / "reference", "--packet", self.packet),
                     ("--task", "public-500", "--packet", self.packet)):
            self.assertEqual(self.command(*args)[0], 2)
            self.assertFalse(self.report.exists())
        with self.assertRaisesRegex(ValueError, "separate"):
            review_run.review(None, self.submission, ROOT / "benchmark" / "blocked",
                              suite=ROOT / "benchmark", packet=self.packet)
        with self.assertRaisesRegex(ValueError, "separate"):
            review_run.review(None, self.submission, self.report, suite=self.tmp, packet=self.packet)
        self.assertFalse(self.report.exists())

    def test_reject_incomplete_or_contradictory_scorer_results(self):
        _, cases = score(self.custom, [self.rule])
        for bad in (cases[:-1], cases + [cases[0]], [dict(cases[0], passed=not cases[0]["passed"]), *cases[1:]]):
            with self.assertRaises(ValueError):
                checks.analyze(self.custom, self.rule, bad)

    def test_production_checker_matches_archived_measurements(self):
        study, _, fingerprints = review_run._companion("districts-576")
        for name, count, same, other in [("window", 40, 25, 15), ("gru", 20, 12, 8)]:
            run = Submission.load(study.packet, DISTRICTS / "original" / name)
            self.assertEqual(digest(run.bytes()), fingerprints[name])
            _, cases = score(study, [run])
            report, findings = checks.analyze(study, run, cases)
            totals = report["counts"]
            self.assertEqual((totals["right_value_wrong_rows"], totals["same_value_other_row"],
                              totals["different_value"]), (count, same, other))
            self.assertEqual(totals["total"], 576)
            self.assertEqual(sum(g["wrong_evidence"] for g in report["by_language"].values()),
                             totals["wrong_evidence"])
            self.assertEqual(len({r["request"] for r in findings}), len(findings))
            self.assertNotIn(b'"output":', encoded(findings))
