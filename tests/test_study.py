"""End-to-end contribution checks and independent accounting for weak validators."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest

from veritas.baselines import demo_runs
from veritas.cli import main
from veritas.data import read_jsonl, write_jsonl
from veritas.protocol import Study, encoded, suites
from veritas.scoring import evaluate
from veritas.study import example
from veritas.study_metrics import score
from veritas.submission import Submission


class StudyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, *args, status=0):
        stream = io.StringIO()
        with redirect_stdout(stream), redirect_stderr(stream):
            result = main(["study", *map(str, args)])
        self.assertEqual(result, status, stream.getvalue())
        return stream.getvalue()

    def test_both_public_lookup_rules_agree_with_the_original_scorer_case_for_case(self):
        study = Study.create(suites("all"))
        runs = [example(study.packet, method) for method in ("id", "both")]
        result, cases = score(study, runs)
        self.assertEqual(len(cases), 1000)
        for slug, suite in study.collection.items():
            for i, (_, predictions) in enumerate(demo_runs(suite, "text")):
                expected = evaluate(suite.gold, predictions)
                group = result["runs"][i]["by_suite"][slug]
                for name, original in (("total", "total"), ("passed", "passed"), ("pairs_passed", "pairs_passed"),
                                       ("unsupported_number", "unsafe_answers"), ("abstained", "abstained"),
                                       ("conflict_passed", "conflicts_grounded"), ("answer_passed", "correct_answers"),
                                       ("unknown_passed", "unknown_correct")):
                    self.assertEqual(group[name], expected["summary"][original])
                actual = [c for c in cases if c["suite"] == slug and c["run"] == i + 1]
                self.assertEqual([{"id": c["case"], "errors": c["errors"], "passed": c["passed"]} for c in actual],
                                 expected["results"])
        for run in result["runs"]:
            for by in ("by_language", "by_suite"):
                for field, value in run["counts"].items():
                    self.assertEqual(sum(g[field] for g in run[by].values()), value)
        self.assertEqual(result["runs"][0]["counts"]["number_in_cited_row_but_failed"], 169)
        self.assertEqual(result["runs"][1]["counts"]["number_in_cited_row_but_failed"], 1)
        self.assertEqual(result["changes"], [dict(baseline=1, candidate=2, fixed=101, regressed=50,
                                                  new_unsupported=0, resolved_unsupported=168)])
        for case in ("v002", "c017"):
            failure = next(c for c in cases if c["case"] == case and c["run"] == 1)
            self.assertFalse(failure["passed"])
            self.assertIn("number_in_cited_row", failure["weak_checks_passed"])

    def test_count_citations_only_when_the_evidence_and_decision_agree(self):
        study = Study.create(suites("benchmark"))
        good = example(study.packet, "both")
        bad = deepcopy(good)
        bad.system["model"] = "test fixture"

        def replace(case, **changes):
            record = bad.responses[study.ids["benchmark", case]]
            record["output"] = encoded(dict(json.loads(record["output"]), **changes)).decode()

        replace("v001", unit="EUR")
        replace("v002", status="answer", value="490", unit="Kč", citations=["A12", "B07"])
        replace("v003", citations=["A21"])  # One of two required witnesses.
        result, cases = score(study, [good, bad])
        first, second = (r["counts"] for r in result["runs"])
        self.assertEqual((first["passed"], first["citations_correct"], first["citations_required"]),
                         (120, 150, 150))
        self.assertEqual((second["passed"], second["decision_correct_but_failed"]), (117, 2))
        self.assertEqual(second["citations_given"], 149)
        self.assertEqual(second["citations_correct"], 147)
        self.assertEqual(second["citation_set_exact"], 99)
        self.assertEqual(second["grounded_decision"], 98)
        self.assertEqual(second["pairs_passed"], 48)
        self.assertEqual(second["unsupported_number"], 1)
        self.assertEqual(result["changes"][0]["regressed"], 3)
        v2 = next(c for c in cases if c["case"] == "v002" and c["run"] == 2)
        self.assertIn("number_in_cited_row", v2["weak_checks_passed"])
        self.assertIn("bad_citations", v2["errors"])

    def test_prepare_collect_check_and_score_from_raw_utf8(self):
        packet, rule, submission, output = (self.root / n for n in ("packet", "local", "run", "analysis"))
        args = ["--suite", "challenge", "--disjoint-from", "reference"]
        self.cli("prepare", *args, "--out", packet)
        self.cli("example", "--packet", packet, "--out", rule, "--method", "both")
        system = self.root / "metadata.json"
        system.write_bytes(encoded(json.loads((rule / "run.json").read_bytes())["system"]))
        raw = self.root / "raw.jsonl"
        write_jsonl(raw, reversed(read_jsonl(rule / "responses.jsonl")))
        self.cli("collect", "--packet", packet, "--system", system, "--responses", raw, "--out", submission)
        for file in ("responses.jsonl", "run.json"):
            self.assertEqual((submission / file).read_bytes(), (rule / file).read_bytes())
        self.cli("check", *args, "--packet", packet, "--run", submission, "--fail-on-invalid")
        self.cli("score", *args, "--packet", packet, "--run", submission, "--out", output)
        contents = {p.name for p in output.iterdir()}
        self.assertEqual(contents, {"SUMMARY.md", "study.json", "cases.jsonl"})
        text = (output / "SUMMARY.md").read_text(encoding="utf-8")
        self.assertIn("1/20", text)
        self.assertNotIn(str(self.root), text)
        report = json.loads((output / "study.json").read_bytes())
        self.assertEqual(len(report["checked_development_sha256"]), 1)
        self.assertEqual(len(read_jsonl(output / "cases.jsonl")), 20)
        self.cli("score", *args, "--run", submission, "--out", output, status=2)
        self.assertEqual(text, (output / "SUMMARY.md").read_text(encoding="utf-8"))

    def test_invalid_output_retains_full_denominator_and_exit_one_with_results(self):
        packet = self.root / "packet"
        self.cli("prepare", "--suite", "challenge", "--out", packet)
        study = Study.create(suites("challenge"))
        local = example(study.packet, "id")
        rows = list(local.responses.values())
        for row in rows:
            row.update(outcome="timeout", output=None)
        folder = self.root / "run"
        folder.mkdir()
        Submission.create(study.packet, local.system, rows).write(folder)
        args = ["--suite", "challenge", "--packet", packet, "--run", folder]
        self.cli("check", *args)
        self.cli("check", *args, "--fail-on-invalid", status=1)
        out = self.root / "results"
        self.cli("score", *args, "--out", out, "--fail-on-invalid", status=1)
        result = json.loads((out / "study.json").read_bytes())["runs"][0]
        self.assertEqual(result["failed_outputs"], {"timeout": 20})
        totals = result["counts"]
        self.assertEqual([totals[k] for k in ("total", "invalid", "passed", "pairs_passed", "abstained")],
                         [20, 20, 0, 0, 0])

    def test_rejects_overlap_changed_packet_and_outputs_inside_inputs(self):
        packet, bad = self.root / "packet", self.root / "bad"
        self.cli("prepare", "--suite", "challenge", "--disjoint-from", "all", "--out", bad, status=2)
        self.assertFalse(bad.exists())
        self.cli("prepare", "--suite", "challenge", "--out", packet)
        self.cli("example", "--packet", packet, "--out", packet / "nested", status=2)
        self.assertFalse((packet / "nested").exists())
        self.cli("check", "--suite", "reference", "--packet", packet, status=2)
        (packet / "requests.jsonl").write_text("{}", encoding="utf-8")
        self.cli("example", "--packet", packet, "--out", bad, status=2)
        self.assertFalse(bad.exists())
