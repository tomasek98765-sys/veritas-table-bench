"""Regression checks on the public pilot. No network or paid model is required."""

from base64 import b64decode
from copy import deepcopy
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tests.test_study_review import data
from tools.ci_suite import needs_inference
from tools import audit_territories as audit
from tools import reproduce_territories as replay
from tools import review_run, territories, territory_metrics, verify_release
from veritas.protocol import Requests, TASK, digest, encoded
from veritas.study_zip import pack, read
from veritas.study_metrics import score
from veritas.submission import Submission
from veritas.territories import CREDIT, PACKET, REFERENCES
from veritas.territory_review import navigation


class TerritoryPilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.study = territories.prepare(cls.root / "study")
        cls.runs = [Submission.load(cls.study.packet, replay.ARCHIVE / name) for name in ("bayes", "tree")]
        _, cls.cases = score(cls.study, cls.runs)
        cls.out = cls.root / "original"
        cls.details = replay.reproduce(cls.out)

    def test_frozen_first_attempts_and_recount(self):
        with patch("veritas.study_metrics.score", side_effect=AssertionError("independent recount required")):
            separate = audit.audit()
        for i, name in enumerate(("bayes", "tree")):
            self.assertEqual(self.details["runs"][i], {k: v for k, v in separate[name].items() if k != "examples"})
            self.assertEqual(set(separate[name]["examples"]), {"failed"})
        self.assertEqual(self.details["runs"][0]["counts"],
                         dict(passed=52, translations=24, pairs=18, all_four=12,
                              equal_conflicts=16, unsupported=0, right_value_wrong_row=0))
        self.assertEqual(self.details["runs"][1]["counts"],
                         dict(passed=48, translations=24, pairs=16, all_four=12,
                              equal_conflicts=8, unsupported=0, right_value_wrong_row=0))
        self.assertEqual(len(self.details["equal_value_conflict_ids"]), 16)
        self.assertEqual((self.out / "TERRITORIES.md").read_bytes(), (replay.ARCHIVE / "TERRITORIES.md").read_bytes())
        self.assertEqual(json.loads((self.out / "study.json").read_bytes())["original_plan_sha256"], replay.PLAN)
        self.assertFalse((self.out / "rerun").exists())

    @needs_inference
    def test_optional_replication_matches_every_reply(self):
        out = self.root / "fresh"
        self.assertEqual(replay.reproduce(out, rerun=True), self.details)
        for name in ("bayes", "tree"):
            self.assertEqual((out / "rerun" / name / "responses.jsonl").read_bytes(),
                             (replay.ARCHIVE / name / "responses.jsonl").read_bytes())

    def test_wrong_district_hidden_by_a_correct_conflict_decision(self):
        _, reference = audit.rebuild()
        _, replies = audit._read(replay.ARCHIVE / "bayes", reference)
        missed = [c["request"] for c in self.cases if c["run"] == 1 and not c["passed"]
                  and "decision_correct" in c["weak_checks_passed"]]
        self.assertEqual(len(missed), 2)
        self.assertEqual({reference[u]["year"] for u in missed}, {"2024", "2025"})
        for uid in missed:
            self.assertEqual(reference[uid]["measure"], "years")
            self.assertEqual(replies[uid]["status"], "conflict")
            self.assertEqual(replies[uid]["citations"], ["CZ0323", "CZ0325"])
            self.assertEqual(reference[uid]["expected"]["citations"], ["CZ0324", "CZ0325"])

    def test_one_wrong_citation_in_an_otherwise_exact_fixture(self):
        uid = self.study.ids["custom", next(q["id"] for q in self.study.collection["custom"].questions
                             if q["query"] == dict(id="CZ010", label="Hlavní město Praha")
                             and q["doc"] == "czso-2025-people" and q["lang"] == "cs")]
        original = self.runs[0]
        run = deepcopy(original)
        answer = json.loads(run.responses[uid]["output"])
        self.assertEqual(answer["citations"], ["CZ010"])
        answer["citations"] = ["CZ01"]
        run.responses[uid]["output"] = encoded(answer).decode()
        _, cases = score(self.study, [run])
        counts = territory_metrics.analyze(self.study, cases, 1)["runs"][0]["counts"]
        self.assertEqual((counts["passed"], counts["right_value_wrong_row"]), (51, 1))
        self.assertEqual(counts["unsupported"], 0)
        self.assertNotEqual(run.bytes(), original.bytes())

    def test_receipt_recomputes_results_and_finds_archive_matches_without_inference(self):
        for i, name in enumerate(("bayes", "tree")):
            out = self.root / f"review-{name}"
            with patch("tools.study_run.run", side_effect=AssertionError("only use data files")):
                receipt = review_run.review("territories-80", replay.ARCHIVE / name, out, html=True)
            self.assertEqual(receipt["matches"], [name])
            self.assertEqual(receipt["flags"], ["matching_archived_or_example_output"])
            self.assertEqual(receipt["territories"], self.details["runs"][i]["counts"])
            self.assertEqual(set(receipt["files"]), {"cases.jsonl", "SUMMARY.md", "study.json",
                                                     "TERRITORIES.md", "territories.json", "review.html"})
            for filename, checksum in receipt["files"].items():
                self.assertEqual(digest((out / filename).read_bytes()), checksum)
            self.assertIsNone(data(out / "review.html")["info"]["territories"]["original_plan"])

    def test_malformed_or_absent_replies_are_failures_even_if_the_task_is_public(self):
        run = deepcopy(self.runs[0])
        confirmed = [c["request"] for c in self.cases if c["run"] == 1 and c["passed"]]
        run.responses[confirmed[0]]["output"] = "private diagnostic text"
        run.responses[confirmed[1]].update(output=None, outcome="timeout")
        path, out = self.root / "attempt", self.root / "issues"
        path.mkdir()
        run.write(path)
        receipt = review_run.review("territories-80", path, out, html=True)
        self.assertEqual((receipt["passed"], receipt["invalid"], receipt["total"]), (50, 2, 80))
        self.assertEqual(receipt["matches"], [])
        self.assertEqual(receipt["flags"], ["unusable_attempts"])
        for p in out.iterdir():
            self.assertNotIn(b"private diagnostic text", p.read_bytes())

    def test_no_unseen_submission_or_partial_or_duplicate_verdict_set(self):
        invalid = deepcopy(self.runs[0])
        invalid.system["exposure"] = "unseen"
        path = self.root / "unseen"
        path.mkdir()
        invalid.write(path)
        with self.assertRaisesRegex(ValueError, "public"):
            review_run.review("territories-80", path, self.root / "unexpected")
        for corrupt in (self.cases[:-1], self.cases[:-1] + [self.cases[-2]]):
            with self.assertRaises(ValueError):
                territory_metrics.analyze(self.study, corrupt, 2)

    def test_changed_archive_rejected_before_processing_any_path(self):
        copy = self.root / "archive"
        shutil.copytree(replay.ARCHIVE, copy)
        with patch.object(replay, "ARCHIVE", copy):
            (copy / "tree/responses.jsonl").write_bytes(b"{}\n")
            with self.assertRaisesRegex(ValueError, "changed tree/responses"):
                replay._check_archive()
            (copy / "RUNS.sha256").write_text("unexpected", encoding="ascii")
            with self.assertRaisesRegex(ValueError, "changed RUNS"):
                replay._check_archive()

    def test_pilot_release_requires_a_credited_packet_and_preserves_earlier_versions(self):
        first = {"Depots-864", "Public-500", "Wordings-5184"}
        self.assertEqual(verify_release.task_names("0.3.0rc4"), first)
        self.assertEqual(verify_release.task_names("0.3.0rc5"), first | {"Tables-576"})
        self.assertEqual(verify_release.task_names("0.3.0rc6"), first | {"Tables-576", "Territories-80"})
        task = self.root / "study/Territories-80.zip"
        key = "reader-tasks/Territories-80.zip"
        with patch.dict(verify_release.PACKETS, {"Territories-80": PACKET}, clear=True):
            verify_release.check_packets("0.3.0rc6", None, {key: task.read_bytes()})
            stripped = pack({**read(task), "TASK.txt": TASK.encode()})
            with self.assertRaisesRegex(ValueError, "instructions"):
                verify_release.check_packets("0.3.0rc6", None, {key: stripped})

    def test_review_carries_credits_all_rows_and_only_the_registered_packet(self):
        page = self.out / "review.html"
        html = page.read_text(encoding="utf-8")
        self.assertIn(CREDIT.strip(), html)
        self.assertIn("CC BY 4.0", html)
        blob, = re.findall(r'download="Territories-80.zip" href="data:application/zip;base64,([^"]+)"', html)
        task = self.root / "reader.zip"
        task.write_bytes(b64decode(blob, validate=True))
        self.assertEqual(task.read_bytes(), (self.out / "draw/Territories-80.zip").read_bytes())
        self.assertEqual(Requests.load(task).sha256, PACKET)
        content = data(page)
        self.assertEqual(content["info"]["references_sha256"], REFERENCES)
        view = content["info"]["territories"]
        self.assertEqual(view["original_plan"], replay.PLAN)
        self.assertEqual(view["equal"], self.details["equal_value_conflict_ids"])
        self.assertEqual(view["focus"], "q-209906dd6dd1c2562befe457")
        for case in content["cases"]:
            self.assertEqual(case["rows"], self.study.collection["custom"].documents[case["document"]])
        for actual, expected in zip(view["scores"], self.details["runs"], strict=True):
            self.assertEqual(actual, {k: expected["counts"][k] for k in ("all_four", "equal_conflicts")})
        modified = deepcopy(self.study)
        modified.packet.records[0]["prompt"] = "unregistered task"
        with self.assertRaisesRegex(ValueError, "modified"):
            navigation(modified, self.cases, 2)

    @unittest.skipUnless(shutil.which("node"), "Node required for simulated DOM")
    def test_navigation_across_dates_translations_and_equal_values(self):
        result = subprocess.run(["node", str(Path(__file__).with_name("review.cjs"))],
                                input=(self.out / "review.html").read_bytes(), capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertIn(b"160 territory switches", result.stdout)
