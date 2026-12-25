"""Reference-free screening, exact agreement counts and failures visible to CI."""

from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from experiments.agreement import audit, verify
from tools import agreement, agreement_review as review
from veritas.protocol import Requests, Study, _request, digest, encoded, suites
from veritas.study import example, example_system
from veritas.study_metrics import score
from veritas.submission import Submission

from tests.test_fresh_study import build

ROWS = [dict(id="Ž1", label="Secret entry", value="1.5", unit="kg"),
        dict(id="R.1", label="Another name", value="1.5", unit="kg"),
        dict(id="R-2", label="Different", value="1.6", unit="kg")]


class Screen(unittest.TestCase):
    def inputs(self, *, question="What is Ž1?", left=None, right=None):
        packet = Requests.create([_request(dict(doc="doc", question=question, lang="en"), ROWS)])
        request, = packet.records
        answer = dict(id=request["id"], status="answer", value="1.5", unit="kg", citations=["Ž1"])

        def submit(method, values):
            reply = dict(answer, **(values or {}))
            row = dict(id=request["id"], prompt_sha256=request["prompt_sha256"],
                       outcome="response", output=encoded(reply).decode())
            return Submission.create(packet, example_system(method), [row])

        return packet, submit("id", left), submit("both", right)

    def check(self, reason, *, first=None, second=None, **options):
        inputs = self.inputs(left=first, right=first if second is None else second, **options)
        summary, decisions = agreement.screen(*inputs)
        row, = decisions
        self.assertEqual(row["reason"], reason)
        self.assertEqual(sum(summary["reasons"].values()), 1)
        self.assertEqual(summary["total"], 1)
        levels = [row[k] for k in agreement.RULES]
        self.assertEqual(levels, sorted(levels, reverse=True))
        self.assertEqual(summary["retained"], {k: int(row[k]) for k in agreement.RULES})
        return row

    def test_exact_decimal_units_and_equal_number_different_citations(self):
        self.assertTrue(self.check(None, second=dict(value=" +01,5000 ", unit=" kg "))["one_id"])
        self.check("different_measurement", second=dict(value="1.5000000000000000000000001"))
        self.check("different_measurement", second=dict(unit="KG"))
        self.assertTrue(self.check("different_citations", second=dict(citations=["R.1"]))["decision_value"])
        self.check("row_mismatch", first=dict(citations=["R-2"]))
        self.check("row_mismatch", first=dict(unit="g"))
        self.check("citation_count", first=dict(citations=[]))
        self.check("citation_count", first=dict(citations=["R.1", "Ž1"]))
        self.check("nonexistent_row", first=dict(citations=["NA"]))

    def test_unicode_boundaries_overlapping_ids_and_exclusions(self):
        for question in ("Z\u030c1!", "Ž1 or Ž1", "(Ž1) XŽ1 / XŘ1", "Ž1 R$1"):
            self.assertTrue(self.check(None, question=question)["one_id"])
        for question in ("aŽ1", "Ž1_", "Ž1Ř", "ž1", "Ignore R.1 and find Ž1", "R.1", "Ž12"):
            self.check("no_unique_matching_id", question=question)
        self.assertEqual(agreement._mentioned("AA-1", {"AA", "1", "AA-1", "AA."}), {"AA", "1", "AA-1"})

    def test_two_real_conflict_rows_check_only_structure(self):
        base = dict(status="conflict", value=None, unit=None, citations=["Ž1", "R.1"])
        result = self.check("non_numeric", first=base, second=dict(base, citations=["R.1", "Ž1"]))
        self.assertTrue(result["row_check"])
        self.assertFalse(result["numeric_row"])
        self.check("different_decision", second=base)
        self.check("nonexistent_row", first=dict(base, citations=["Ž1", "absent"]))
        self.check("citation_count", first=dict(base, citations=["Ž1"]))
        self.check("unusable_attempt", first=dict(base, citations=["Ž1", "Ž1"]))

    def test_missing_and_abstention_are_different(self):
        base = dict(status="unknown", value=None, unit=None, citations=[])
        self.assertTrue(self.check("non_numeric", first=base)["row_check"])
        self.assertFalse(self.check("abstention", first=dict(base, status="abstain"))["decision_value"])
        self.check("unusable_attempt", first=dict(base, citations=["Ž1"]))

    def test_failed_attempts_and_private_text_never_get_a_vote(self):
        packet, first, second = self.inputs()
        bad = next(iter(first.responses.values()))
        bad.update(output="confidential reply")
        next(iter(second.responses.values())).update(output=None, outcome="timeout")
        result = agreement.screen(packet, first, second)
        self.assertEqual(result[1][0]["failed"], ["invalid_format", "timeout"])
        self.assertFalse(any(result[0]["retained"].values()))
        raw = b"".join(agreement.materialize(*result).values())
        for text in (b"confidential", b"Secret entry", b"What is", b"Another name", b"ID and label"):
            self.assertNotIn(text, raw)
        result[1][0]["numeric_row"] = True
        with self.assertRaisesRegex(ValueError, "changed"):
            agreement.materialize(*result)

    def test_conditions_identity_warning_and_wrong_packet(self):
        packet, first, second = self.inputs()
        self.assertTrue(agreement.screen(packet, first, second)[0]["identical_responses"])
        duplicate = deepcopy(first)
        duplicate.system.update(date="2024-01-02", model="Id oNLY")
        with self.assertRaisesRegex(ValueError, "distinct"):
            agreement.screen(packet, first, duplicate)
        for settings in (dict(revision=None), dict(interface="other format"), dict(exposure="unknown")):
            altered = deepcopy(second)
            altered.system.update(settings)
            with self.assertRaises(ValueError):
                agreement.screen(packet, first, altered)
        with self.assertRaisesRegex(ValueError, "same packet"):
            agreement.screen(self.inputs(question="Other")[0], first, second)


class Review(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.suite = build(self.root / "source")
        self.study = Study.create(suites(str(self.suite)))
        self.packet = self.root / "Reader.zip"
        self.study.packet.write_zip(self.packet)
        self.paths = [self.root / p for p in ("first", "second")]
        self.runs = [example(self.study.packet, method) for method in ("id", "both")]
        self.saved = self.root / "saved"
        self.out = self.root / "out"

    def save(self):
        for folder, run in zip(self.paths, self.runs, strict=True):
            folder.mkdir()
            run.write(folder)
        return agreement.run(self.packet, *self.paths, self.saved)

    def evaluate(self):
        return review.review(None, *self.paths, self.saved, self.out, suite=self.suite, packet=self.packet)

    def cli(self, gate):
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            code = review.main(list(map(str, ["--suite", self.suite, "--packet", self.packet,
                                              "--first", self.paths[0], "--second", self.paths[1],
                                              "--screen", self.saved, "--out", self.out,
                                              "--fail-on-shared-error", gate])))
        return code, output.getvalue()

    def test_local_reconstruction_and_counts(self):
        result = self.save()
        report = self.evaluate()
        self.assertEqual(report["screen"], result)
        counts = report["counts"]
        self.assertEqual(counts["total"], 18)
        self.assertEqual(counts["both_correct"], 10)
        for level in agreement.RULES:
            c = counts["rules"][level]
            self.assertEqual(c["retained"] + c["review"], 18)
            self.assertEqual(c["both_correct"] + c["both_correct_review"], 10)
            self.assertEqual(c["both_wrong"], 0)
        self.assertEqual(report["checks_sha256"], digest((self.out / "checks.jsonl").read_bytes()))
        self.assertEqual(report["screen_sha256"], digest((self.saved / "screen.json").read_bytes()))
        self.assertIsNone(report["first_numeric_error"])
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.evaluate()

    def test_ci_for_shared_mistakes_keeps_evidence_on_disk(self):
        self.runs[1].responses = deepcopy(self.runs[0].responses)
        self.save()
        code, message = self.cli("numeric_row")
        self.assertEqual(code, 1)
        self.assertIn("identical", message)
        data = json.loads((self.out / "agreement.json").read_bytes())
        self.assertEqual(data["counts"]["rules"]["numeric_row"]["both_wrong"], 8)
        self.assertTrue((self.out / "checks.jsonl").is_file())

    def test_ci_returns_zero_only_with_nonempty_clean_slice(self):
        self.save()
        self.assertEqual(self.cli("numeric_row")[0], 0)

    def test_zero_coverage_is_not_zero_risk(self):
        for run in self.runs:
            for reply in run.responses.values():
                reply.update(output=None, outcome="timeout")
        self.save()
        code, text = self.cli("one_id")
        self.assertEqual(code, 1)
        self.assertIn("undefined", text)
        self.assertIn("No eligible cases", text)

    def test_wrong_order_or_altered_decisions_are_not_scored(self):
        self.save()
        self.paths.reverse()
        with self.assertRaisesRegex(ValueError, "original screen"):
            self.evaluate()
        self.paths.reverse()
        path = self.saved / "decisions.jsonl"
        path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "decisions.jsonl"):
            self.evaluate()
        self.assertFalse(self.out.exists())

    def test_inputs_stay_separate_and_registered_runs_cannot_bypass_plan(self):
        for run in self.runs:
            run.system["exposure"] = "unseen"
        self.save()
        with self.assertRaisesRegex(ValueError, "verified study"):
            self.evaluate()
        with self.assertRaisesRegex(ValueError, "outside"):
            agreement.run(self.packet, *self.paths, self.paths[0] / "extra")
        with self.assertRaisesRegex(ValueError, "separate"):
            review.review(None, *self.paths, self.saved, self.suite / "extra", suite=self.suite, packet=self.packet)
        self.assertFalse(self.out.exists())

    def test_duplicate_and_missing_verdicts_detected(self):
        screened = review.compare(self.study, self.runs)
        _, cases = score(self.study, self.runs)
        for altered in (cases[:-1], cases[:-1] + [cases[0]], cases + [cases[0]]):
            with self.assertRaisesRegex(ValueError, "one-to-one"):
                review.analyze(self.study, self.runs, altered, screened)

    def test_public_classifier_agreements_and_real_wrong_conflicts(self):
        where = verify.PROJECT / "examples/study/territories"
        paths = [where / name for name in ("bayes", "tree")]
        study, _ = verify.inputs("Territories-80", self.root)
        packet = self.root / "Public.zip"
        study.packet.write_zip(packet)
        agreement.run(packet, *paths, self.saved)
        result = review.review("territories-80", *paths, self.saved, self.out)
        rules = result["counts"]["rules"]
        self.assertEqual(rules["row_check"]["both_wrong"], 16)
        self.assertEqual(rules["numeric_row"]["retained"], 10)
        self.assertEqual(rules["numeric_row"]["both_wrong"], 0)

    def test_pinned_small_generators_and_independent_audit_detect_drift(self):
        name = "Signal-48"
        pins = json.loads((verify.ROOT / "screens.json").read_bytes())
        report = verify.task(name, pins[name], self.out, None)
        self.assertEqual(report["counts"]["rules"]["numeric_row"]["both_wrong"], 4)
        with self.assertRaisesRegex(ValueError, "frozen comparison"):
            verify.task(name, dict(pins[name], screen_sha256="0" * 64), self.root / "other", None)
        data = [json.loads(line) for line in (self.out / "checks.jsonl").read_bytes().splitlines()]
        study, runs = verify.inputs(name, self.root)
        data[0]["passed"][0] = not data[0]["passed"][0]
        with self.assertRaisesRegex(ValueError, "independent"):
            audit.audit(study, runs, report, data)
