"""Reference review fixtures simulate annotation decisions, never independent human evidence."""

from __future__ import annotations

from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import fresh_study as fresh, key_review as review
from veritas.data import load_suite, write_jsonl
from veritas.protocol import Study, digest, encoded, suites
from veritas.study import example, example_system

ASK = "Ignore “West” (W42). What is the value for “East” (X20)?"


def make(root, *, code="W42", label="West", text=ASK):
    """West is absent and East is present. Both selectors occur in the question."""
    (root / "documents").mkdir(parents=True)
    (root / "documents/meters.csv").write_bytes(b"id,label,value,unit\nX20,East,14,kW\nL10,Library,14,kW\n")
    write_jsonl(root / "questions.jsonl", [dict(id="private-name-455", doc="meters", lang="en", question=text,
                                                 query=dict(id=code, label=label))])
    write_jsonl(root / "gold.jsonl",
                [dict(id="private-name-455", status="unknown", value=None, unit=None, citations=[], pair=None)])
    return Study.create({"custom": load_suite(root)})


def decisions(study):
    """Reconstruct known labels to test serialization and a positive path only."""
    rows = []
    idx = {item["id"]: item for item in study.packet.records}
    for slug, suite in study.collection.items():
        for q, g in zip(suite.questions, suite.gold, strict=True):
            uid = study.ids[slug, q["id"]]
            rows.append(dict(id=uid, prompt_sha256=idx[uid]["prompt_sha256"], status=g["status"],
                             code=q["query"]["id"], label=q["query"]["label"], citations=g["citations"]))
    return dict(schema=review.SCHEMA, requests_sha256=study.packet.sha256, entries=rows)


def command(*args, expected=0, cli=review.main):
    buffer = StringIO()
    with redirect_stdout(buffer), redirect_stderr(buffer):
        try:
            code = cli(list(map(str, args)))
        except SystemExit as exc:
            code = exc.code
    if code != expected:
        raise AssertionError((expected, code, buffer.getvalue()))
    return buffer.getvalue()


class IndependentReview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.suite = self.root / "suite"
        self.study = make(self.suite)
        self.form = self.root / "marked.json"
        self.response = decisions(self.study)
        self.one, = self.response["entries"]

    def compare(self, **changes):
        item = dict(self.one, **changes)
        return review.compare(self.study, encoded(dict(self.response, entries=[item])))

    def test_literal_mentions_can_still_point_to_a_cancelled_request(self):
        # The suite validator proves the key agrees with the stored selectors. It cannot
        # infer which of the two literal requests the author intended.
        self.one.update(code="X20", label="East", status="answer", citations=["X20"])
        self.form.write_bytes(encoded(self.response))
        dest = self.root / "out"
        status = command("check", "--suite", self.suite, "--review", self.form, "--out", dest, expected=1)
        self.assertIn("0/1 match", status)
        issue = json.loads((dest / "issues.jsonl").read_bytes())
        self.assertEqual(issue["flags"], ["active_code", "active_label", "decision", "rows"])
        self.assertIn("REVIEW.md", status)
        for path in dest.iterdir():
            for private in (b"West", b"W42", b"private-name-455", b"X20"):
                self.assertNotIn(private, path.read_bytes())
        self.assertEqual(load_suite(self.suite).gold[0]["status"], "unknown")
        with self.assertRaisesRegex(ValueError, "unresolved"):
            review.require_match(self.study, self.form.read_bytes())

    def test_matching_outcomes_can_still_hide_different_selectors(self):
        report, issues = self.compare(code="W42", label="East", status="unknown")
        self.assertEqual(report["matched"], 0)
        self.assertEqual(issues[0]["flags"], ["active_label", "same_result_different_selectors"])
        other = make(self.root / "other", label="East")
        self.assertEqual(self.study.packet.sha256, other.packet.sha256)
        self.assertNotEqual(self.study.references_sha256, other.references_sha256)
        self.assertEqual(review.questions(self.study.packet), review.questions(other.packet))
        self.assertNotIn("private-name-455", str(review.questions(self.study.packet)))

    def test_decision_is_checked_even_if_the_review_matches_the_stored_result(self):
        _, issues = self.compare(code="X20", label="East", status="unknown")
        self.assertEqual(issues[0]["flags"], ["active_code", "active_label", "inconsistent"])
        _, issues = self.compare(code="X20", label="East", status="answer", citations=["L10"])
        self.assertIn("inconsistent", issues[0]["flags"])

    def test_issues_and_partial_reviews_remain_unresolved(self):
        for kind in review.ISSUES:
            report, issues = self.compare(code=None, label=None, status=kind)
            self.assertEqual(issues[0]["flags"], [kind])
            self.assertEqual(report["recorded"], 1)
            self.assertEqual(report["unresolved"], 1)
        raw = encoded(dict(self.response, entries=[]))
        report, issues = review.compare(self.study, raw)
        self.assertEqual(issues[0]["flags"], ["missing"])
        self.assertEqual(report["recorded"], 0)
        with self.assertRaises(ValueError):
            review.require_match(self.study, raw)

    def test_no_spurious_success_for_malformed_inputs_or_row_reference(self):
        for change in (dict(id="r"), dict(prompt_sha256="0"*64), dict(extra=True), dict(status=[]),
                       dict(status="unclear"), dict(code="X2"), dict(label="est"), dict(label="elsewhere"),
                       dict(citations=["X20"]), dict(status="answer", citations=["W42"]),
                       dict(status="conflict", citations=["X20","X20"]),
                       dict(status="conflict", citations=[{},None]), dict(status="answer", citations="X20")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.compare(**change)
        for raw in (b"{}", b"\xff", b"[]", b'{"a":1,"a":2}', encoded(self.response)*2,
                    encoded(dict(self.response, requests_sha256="0"*64)),
                    encoded(dict(self.response, entries=[self.one, self.one])),
                    encoded(dict(self.response, entries=[None]))):
            self.form.write_bytes(raw)
            dest = self.root / "bad"
            command("check", "--suite", self.suite, "--review", self.form, "--out", dest, expected=2)
            self.assertFalse(dest.exists())

    def test_replay_labels_as_fixture_across_both_languages_and_all_decisions(self):
        study = Study.create(suites("all"))
        records = decisions(study)
        for entry in records["entries"]:
            entry["citations"].reverse()
        report, issues = review.compare(study, encoded(records))
        self.assertEqual(issues, [])
        self.assertEqual(report["matched"], 500)
        self.assertEqual(set(report["languages"]), {"cs","en"})
        self.assertTrue(report["requires_human_review"])
        records["entries"][0] = records["entries"][1]
        with self.assertRaisesRegex(ValueError, "repeated"):
            review.compare(study, encoded(records))

    def test_refuse_an_unresolved_registration_before_creating_assignments(self):
        self.one.update(code="X20", label="East", status="answer", citations=["X20"])
        self.form.write_bytes(encoded(self.response))
        out = self.root / "registration"
        with patch.object(fresh.assign, "issue", side_effect=AssertionError("premature assignment")):
            text = command("plan", "--suite", self.suite, "--practice", "--key-review", self.form,
                           "--out", out, expected=2, cli=fresh.main)
        self.assertIn("unresolved key review", text)
        self.assertFalse(out.exists())

    def test_optional_private_review_pinned_and_rechecked_without_entering_reader_packet(self):
        # A separate, correctly annotated fixture, with an absent identifier.
        root = self.root / "practice"
        study = make(root, text="What is the value for “West” (W42)?")
        raw = encoded(decisions(study))
        self.form.write_bytes(raw)
        out = self.root / "registration"
        pin, receipt = fresh.register(root, [example_system("both")], out, key_review=self.form)
        self.assertEqual(receipt["key_review_sha256"], digest(raw))
        self.assertEqual((out / fresh.KEY_REVIEW).read_bytes(), raw)
        self.assertEqual({p.name for p in (out / "reader-1").iterdir()}, {"assignment.json", "Reader.zip"})
        self.assertNotIn(digest(raw).encode(), (out / "reader-1/assignment.json").read_bytes())
        path = self.root / "run"
        path.mkdir()
        example(study.packet, "both").write(path)
        result = fresh.verify(root, out, pin, submissions=[path], out=self.root / "scores")
        self.assertEqual(result["key_review_sha256"], digest(raw))
        (out / fresh.KEY_REVIEW).write_bytes(raw + b"\n")
        with self.assertRaisesRegex(ValueError, "registration differs"):
            fresh.verify(root, out, pin)
        (out / fresh.KEY_REVIEW).write_bytes(encoded(dict(decisions(study), entries=[])))
        with self.assertRaisesRegex(ValueError, "unresolved"):
            fresh.verify(root, out, pin)
