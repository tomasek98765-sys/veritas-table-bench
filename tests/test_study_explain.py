"""Trace a verdict without relying on contributor-supplied scores or exposing failed reply text."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tests.test_wordings import RepeatedFixture
from veritas.cli import main
from veritas.protocol import OUTCOMES, Study, digest, encoded, suites
from veritas.study import example
from veritas.study_metrics import score


class Command:
    def cli(self, *args, status=0):
        output, errors = io.StringIO(), io.StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            code = main(["study", *map(str, args)])
        self.assertEqual(code, status, errors.getvalue())
        if status:
            self.assertFalse(output.getvalue())
            return errors.getvalue()
        self.assertFalse(errors.getvalue())
        return output.getvalue()

    def inspect(self, *args):
        text = self.cli("explain", *args, "--json")
        record = json.loads(text)
        self.assertEqual(text, encoded(record).decode() + "\n")
        return record

    def save(self, run, leaf):
        folder = self.root / leaf
        folder.mkdir()
        run.write(folder)
        return folder


class ExplainTests(Command, unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.task = Study.create(suites("challenge"))
        self.packet = self.root / "packet"
        self.packet.mkdir()
        self.task.packet.write(self.packet)
        self.args = ["--suite", "challenge", "--packet", self.packet]
        self.reader = example(self.task.packet, "both")
        self.submission = self.save(self.reader, "reader")
        self.request = self.task.ids["challenge", "c017"]

    def test_cited_number_is_real_but_the_requested_id_is_absent(self):
        common = [*self.args, "--run", self.submission]
        originals = {p: p.read_bytes() for p in self.root.glob("*/*")}
        result = self.inspect(*common, "--first", "cited-number")
        self.assertEqual(result, self.inspect(*common, "--case", "c017"))
        self.assertEqual(result, self.inspect(*common, "--request", self.request))
        self.assertEqual(result["selected"], self.request)
        self.assertEqual(result["expected"]["status"], "unknown")
        self.assertEqual((result["by_id"], result["by_label"]), (None, "B60"))
        self.assertEqual(result["requested"]["id"], "B61")
        self.assertEqual([r["id"] for r in result["rows"]], ["B60"])
        self.assertEqual(result["readers"][0]["run_sha256"], digest((self.submission / "run.json").read_bytes()))
        form, = result["forms"]
        reply, = form["replies"]
        self.assertEqual(reply["answer"]["value"], "0.000")
        self.assertTrue(reply["unsupported_number"])
        self.assertIn("number_in_cited_row", reply["weak_checks_passed"])
        self.assertIn("missed_unknown", reply["errors"])
        for lang, message in (("cs", "Citovaný řádek"), ("en", "The cited row")):
            text = self.cli("explain", *common, "--case", "c017", "--language", lang)
            self.assertIn(message, text)
            self.assertIn(form["question"], text)
            self.assertIn("0.000 m", text)
        self.assertEqual(originals, {p: p.read_bytes() for p in self.root.glob("*/*")})

    def test_recomputed_regression_with_pinned_baseline_and_correct_missing_rows(self):
        task = Study.create(suites("benchmark"))
        readers = [example(task.packet, key) for key in ("both", "id")]
        paths = [self.save(r, f"run{i}") for i, r in enumerate(readers)]
        packet = self.root / "public"
        packet.mkdir()
        task.packet.write(packet)
        common = ["--suite", "benchmark", "--packet", packet]
        folder = self.root / "plan"
        self.cli("plan", *common, "--example", "both", "--example", "id", "--out", folder)
        path = folder / "plan.json"
        pin = digest(path.read_bytes())
        fixed = [*common, "--plan", path, "--plan-sha256", pin]
        args = [*fixed, "--run", paths[0], "--run", paths[1]]
        result = self.inspect(*args, "--first", "new-unsupported")
        self.assertEqual(result, self.inspect(*args, "--first", "regressed"))
        self.assertEqual(result["plan"]["sha256"], pin)
        self.assertTrue(result["plan"]["expected_digest_supplied"])
        self.assertEqual((result["by_id"], result["by_label"]), ("A12", "B07"))
        self.assertEqual(result["expected"]["status"], "conflict")
        form, = result["forms"]
        self.assertEqual(form["case"], "v002")
        self.assertEqual(form["replies"][1]["missing_citations"], ["B07"])
        self.assertEqual([r["passed"] for r in form["replies"]], [True, False])
        _, cases = score(task, readers)
        for actual, verdict in zip(form["replies"], [c for c in cases if c["case"] == "v002"], strict=True):
            for k in ("run", "passed", "failure", "errors", "unsupported_number", "weak_checks_passed"):
                self.assertEqual(actual[k], verdict[k])
        self.assertIn("run 1 differs", self.cli("explain", *fixed, "--run", paths[1], "--run", paths[0], status=2))
        self.assertIn("no request matches", self.cli("explain", *common, "--run", paths[0], status=2))

    def test_unusable_attempts_never_print_a_raw_output_or_replace_it_with_an_abstention(self):
        for outcome in OUTCOMES:
            run = deepcopy(self.reader)
            record = run.responses[self.request]
            record.update(outcome=outcome, output="PRIVATE DIAGNOSTIC" if outcome == "response" else None)
            path = self.save(run, outcome)
            args = [*self.args, "--run", path, "--first", "invalid"]
            result = self.inspect(*args)
            reply, = result["forms"][0]["replies"]
            self.assertIsNone(reply["answer"])
            self.assertEqual(reply["failure"], "invalid_format" if outcome == "response" else outcome)
            self.assertFalse(reply["passed"])
            self.assertNotIn("PRIVATE DIAGNOSTIC", str(result))
            self.assertNotIn("PRIVATE DIAGNOSTIC", self.cli("explain", *args))

    def test_unrecognized_row_remains_visible_without_borrowing_a_cell(self):
        run = deepcopy(self.reader)
        record = run.responses[self.request]
        answer = json.loads(record["output"])
        answer.update(citations=["UNLISTED"], value="0.000\n")
        record["output"] = encoded(answer).decode()
        path = self.save(run, "wrong")
        args = [*self.args, "--run", path, "--request", self.request]
        data = self.inspect(*args)
        reply = data["forms"][0]["replies"][0]
        self.assertEqual(reply["unrecognized_rows"], ["UNLISTED"])
        self.assertNotIn("number_in_cited_row", reply["weak_checks_passed"])
        self.assertEqual([r["id"] for r in data["rows"]], ["B60"])
        self.assertIn("answer 0.000 m", self.cli("explain", *args))

    def test_no_partial_explanation_on_bad_selectors_invalid_submissions_or_crossed_plans(self):
        args = [*self.args, "--run", self.submission]
        for option in (["--case", "missing"], ["--request", "no"], ["--first", "invalid"],
                       ["--first", "regressed"], ["--first", "new-unsupported"],
                       ["--run", self.submission], ["--require-wordings", "4"]):
            with self.subTest(option=option):
                self.cli("explain", *args, *option, "--json", status=2)
        (self.submission / "responses.jsonl").write_bytes(self.reader.bytes() + b"\n")
        self.cli("explain", *args, "--case", "c017", status=2)


class WordingExplanationTests(Command, RepeatedFixture, unittest.TestCase):
    def test_one_form_and_all_variants_have_the_same_verdict_and_never_include_other_queries(self):
        selected = self.groups["unknown"][1]
        self.run.responses[selected].update(outcome="timeout", output=None)
        path = self.save(self.run, "record")
        args = ["--suite", self.source, "--run", path, "--request", selected]
        one = self.inspect(*args)
        self.assertEqual(len(one["forms"]), 1)
        two = self.inspect(*args, "--require-wordings", "2")
        self.assertEqual(two, self.inspect(*args, "--wordings"))
        self.assertEqual(two["forms"][0], one["forms"][0])
        self.assertEqual({form["request"] for form in two["forms"]}, set(self.groups["unknown"]))
        self.assertEqual([form["replies"][0]["passed"] for form in two["forms"]], [False, True])
        self.assertIn("Vypršel čas", self.cli("explain", *args, "--language", "cs", "--wordings"))
