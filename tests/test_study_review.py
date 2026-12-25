"""The offline review must present the same cases as the evaluator, including failed attempts."""

from base64 import b64encode
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest
from unittest.mock import patch

from tests.test_dashboard import Scripts
from tests.test_wordings import RepeatedFixture
from tools.review_run import review
from veritas.cli import main
from veritas.protocol import Study, digest, encoded, suites
from veritas.study import example
from veritas.study_explain import explain
from veritas.study_metrics import score


def data(path):
    return json.loads(Scripts(path.read_text(encoding="utf-8")).scripts[0])


class StudyReviewTests(RepeatedFixture, unittest.TestCase):
    def cli(self, *arguments, code=0):
        output, errors = io.StringIO(), io.StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            status = main(["study", *map(str, arguments)])
        self.assertEqual(status, code, errors.getvalue())
        return errors.getvalue() if status == 2 else output.getvalue()

    def store(self, name, run):
        folder = self.root / name
        folder.mkdir()
        run.write(folder)
        return folder

    def pair(self):
        other = example(self.study.packet, "id")
        args = ["--suite", self.source, "--require-wordings", 2, "--run", self.store("both", self.run),
                "--run", self.store("id", other), "--changes", "--junit"]
        return args, other

    def test_opt_in_preserves_scores_junit_and_all_case_explanations(self):
        args, other = self.pair()
        orig, out = self.root / "orig", self.root / "display"
        self.cli("score", *args, "--out", orig)
        self.assertIn("review.html", self.cli("score", *args, "--html", "--out", out))
        self.assertEqual({p.name for p in out.iterdir()}, {p.name for p in orig.iterdir()} | {"review.html"})
        for path in orig.iterdir():
            self.assertEqual(path.read_bytes(), (out / path.name).read_bytes())
        page = data(out / "review.html")
        report, cases = score(self.study, [self.run, other])
        self.assertEqual(page["info"]["changes"], report["changes"])
        self.assertEqual(page["info"]["by_language"], [r["by_language"] for r in report["runs"]])
        self.assertEqual(page["info"]["sets"], [g["requests"] for g in self.index["groups"]])
        self.assertEqual([row["request"] for row in page["cases"]], list(self.study.ids.values()))
        for actual in page["cases"]:
            check = explain(self.study, [self.run, other], report, cases, None, request=actual["request"])
            for field in ("rows", "requested", "expected", "by_label", "by_id", "language", "document", "suite"):
                self.assertEqual(actual[field], check[field])
            for field, value in check["forms"][0].items():
                self.assertEqual(actual[field], value)

    def test_bad_outputs_never_look_like_abstentions_or_leak_raw_text(self):
        ids = list(self.study.ids.values())
        self.run.responses[ids[0]]["output"] = "private diagnostic text"
        self.run.responses[ids[1]].update(outcome="timeout", output=None)
        self.replace(ids[2], id="unrelated internal reply ID")
        self.replace(ids[3], status="abstain", value=None, unit=None, citations=[])
        out = self.root / "reviewed"
        self.cli("score", "--suite", self.source, "--run", self.store("reader", self.run),
                 "--html", "--fail-on-invalid", "--out", out, code=1)
        page = out / "review.html"
        self.assertNotIn(b"private diagnostic text", page.read_bytes())
        self.assertNotIn(b"unrelated internal reply ID", page.read_bytes())
        content = data(page)
        self.assertEqual(content["info"]["counts"][0]["invalid"], 3)
        self.assertEqual(content["info"]["counts"][0]["abstained"], 1)
        replies = [row["replies"][0] for row in content["cases"][:4]]
        self.assertEqual([r["failure"] for r in replies], ["invalid_format", "timeout", "wrong_id", None])
        self.assertTrue(all(r["answer"] is None and not r["passed"] for r in replies[:3]))
        self.assertEqual(replies[-1]["answer"]["status"], "abstain")
        self.assertEqual(content["info"]["sets"], [])

    def test_escaped_text_hashes_static_fallback_and_no_external_resources(self):
        text = "A </script> & <em>příklad</em>"
        self.replace(self.groups["answer"][0], citations=[text])
        out = self.root / "literal"
        self.cli("score", "--suite", self.source, "--run", self.store("reader", self.run),
                 "--html", "--out", out)
        source = (out / "review.html").read_text(encoding="utf-8")
        parsed = Scripts(source)
        self.assertEqual(len(parsed.scripts), 2)
        self.assertNotIn(text, source)
        cited = [r["replies"][0]["unrecognized_rows"] for r in json.loads(parsed.scripts[0])["cases"]]
        self.assertIn([text], cited)
        self.assertFalse(any("src" in attrs or "href" in attrs for tag, attrs in parsed.tags))
        self.assertNotIn(".innerHTML", parsed.scripts[1])
        self.assertNotIn("fetch(", parsed.scripts[1])
        self.assertIn("5/6 exact / správně", source)
        for content in [parsed.scripts[1], re.search(r"<style>(.*?)</style>", source, re.S)[1]]:
            value = b64encode(hashlib.sha256(content.encode()).digest()).decode()
            self.assertIn("'sha256-" + value + "'", source)
        self.assertIn("default-src 'none'", source)

    def test_plan_receipt_identifies_the_task_and_includes_no_private_parameters(self):
        self.run.system["parameters"]["debug"] = "local test note"
        system = self.root / "system.json"
        system.write_bytes(encoded(self.run.system))
        path = self.root / "plan"
        packet = self.root / "task"
        packet.mkdir()
        self.study.packet.write(packet)
        self.cli("plan", "--suite", self.source, "--packet", packet, "--system", system, "--out", path)
        pin = digest((path / "plan.json").read_bytes())
        args = ["--suite", self.source, "--run", self.store("reader", self.run), "--plan", path / "plan.json"]
        out = self.root / "checked"
        self.cli("score", *args, "--plan-sha256", pin, "--html", "--out", out)
        content = data(out / "review.html")["info"]
        self.assertNotIn(b"local test note", (out / "review.html").read_bytes())
        self.assertEqual(content["plan"]["sha256"], pin)
        self.assertTrue(content["plan"]["expected_digest_supplied"])
        self.assertEqual(content["readers"][0]["run_sha256"], digest((self.root / "reader/run.json").read_bytes()))
        self.cli("score", *args, "--plan-sha256", "0" * 64, "--html", "--out", self.root / "bad", code=2)
        self.assertFalse((self.root / "bad").exists())

    def test_size_limit_does_not_leave_partial_results_or_alter_input_files(self):
        folder = self.store("reader", self.run)
        before = {p.name: p.read_bytes() for p in folder.iterdir()}
        with patch("veritas.study_review.MAX_BYTES", 128):
            error = self.cli("score", "--suite", self.source, "--run", folder, "--html",
                             "--out", self.root / "incomplete", code=2)
        self.assertIn("Omit --html", error)
        self.assertFalse((self.root / "incomplete").exists())
        self.assertEqual({p.name: p.read_bytes() for p in folder.iterdir()}, before)

    def test_review_receipt_covers_the_same_page_as_the_standard_scorer(self):
        trial = example(Study.create(suites("all")).packet, "id")
        run = self.store("incoming", trial)
        out = self.root / "contribution"
        receipt = review("public-500", run, out, html=True)
        page = (out / "review.html").read_bytes()
        self.assertTrue(receipt["requires_human_review"])
        self.assertEqual(receipt["files"]["review.html"], digest(page))
        self.cli("score", "--run", run, "--html", "--out", self.root / "direct")
        self.assertEqual(page, (self.root / "direct/review.html").read_bytes())

    @unittest.skipUnless(shutil.which("node"), "Node.js required for the simulated DOM")
    def test_filters_and_wording_controls_for_invalid_and_valid_attempts(self):
        another = deepcopy(self.run)
        another.system["model"] = "Third reader"
        another.responses[self.groups["unknown"][0]].update(outcome="refusal", output=None)
        self.replace(self.groups["answer"][0], status="abstain", value=None, unit=None, citations=[])
        args, _ = self.pair()
        out = self.root / "interactive"
        self.cli("score", *args, "--run", self.store("third", another), "--html", "--out", out)
        test = Path(__file__).with_name("review.cjs")
        result = subprocess.run(["node", str(test), str(out / "changes.json")],
                                input=(out / "review.html").read_bytes(), capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertIn(b"12 case views", result.stdout)
