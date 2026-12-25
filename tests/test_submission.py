"""Untrusted contributions must be complete raw data, never precomputed scores."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from veritas.protocol import Study, digest, suites
from veritas.study import example
from veritas.study_metrics import score
from veritas.submission import Submission, check_conditions, parse_reply, validate_system


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.study = Study.create(suites("challenge"))
        self.packet = self.study.packet
        self.run = example(self.packet, "both")
        self.system = deepcopy(self.run.system)
        self.rows = list(self.run.responses.values())

    def test_rejects_incomplete_extra_duplicate_or_mismatched_replies(self):
        a, *rest = self.rows
        changes = [{"id": 17}, {"id": []}, {"id": "q-unexpected"}, {"prompt_sha256": "0" * 64},
                   {"outcome": "success"}, {"outcome": "timeout"}, {"output": None}, {"output": {}},
                   {"grade": "pass"}, {"status": "answer"}]
        for rows in ([], rest, self.rows + [a], *([dict(a, **change)] + rest for change in changes)):
            with self.assertRaises(ValueError):
                Submission.create(self.packet, self.system, rows)

    def test_raw_output_is_retained_exactly_even_when_not_valid_json(self):
        self.rows[0]["output"] = "  \r\nNo data.\nŽádná data.  \n"
        before = deepcopy(self.rows)
        run = Submission.create(self.packet, self.system, list(reversed(self.rows)))
        run.write(self.folder)
        restored = Submission.load(self.packet, self.folder)
        self.assertEqual(list(restored.responses.values()), before)
        self.assertEqual(parse_reply(before[0]), (None, "invalid_format"))
        self.assertEqual(self.rows, before)
        self.assertEqual(digest((self.folder / "responses.jsonl").read_bytes()),
                         json.loads((self.folder / "run.json").read_bytes())["responses_sha256"])

    def test_cannot_append_files_edit_outputs_or_import_scores(self):
        self.run.write(self.folder)
        a, b = self.folder / "responses.jsonl", self.folder / "run.json"
        data, manifest = a.read_bytes(), b.read_bytes()
        for edited in (data.rstrip(), data + b"\n", data.replace(b"abstain", b"unknown", 1)):
            a.write_bytes(edited)
            with self.assertRaises(ValueError):
                Submission.load(self.packet, self.folder)
        a.write_bytes(data)
        for edited in (b'{"count":20,' + manifest[1:], manifest.replace(b"-v1", b"-v2"),
                       b'{"passed":20,' + manifest[1:], manifest.replace(b'"count":20', b'"count":20.0')):
            b.write_bytes(edited)
            with self.assertRaises(ValueError):
                Submission.load(self.packet, self.folder)
        b.write_bytes(manifest)
        (self.folder / "score.py").write_text('raise Exception("must never run")', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "inventory"):
            Submission.load(self.packet, self.folder)

    def test_unavailable_and_invalid_replies_fail_without_becoming_model_abstentions(self):
        for row, state in zip(self.rows, ("refusal", "timeout", "context_limit", "transport_error")):
            row.update(outcome=state, output=None)
        invalid = (" \n ", "not JSON", "null", "[]", '{"id":"X","id":"Y"}',
                   '{"id":NaN}', '{"x":1e500}', self.rows[-1]["output"], "[[[" * 600)
        for row, output in zip(self.rows[4:], invalid):
            row["output"] = output
        run = Submission.create(self.packet, self.system, self.rows)
        report, details = score(self.study, [run])
        invalid_count = 4 + len(invalid)
        counts = report["runs"][0]["counts"]
        self.assertEqual((counts["total"], counts["invalid"]), (20, invalid_count))
        valid = self.rows[invalid_count:]
        self.assertEqual(counts["abstained"], sum(json.loads(r["output"])["status"] == "abstain" for r in valid))
        self.assertEqual(report["runs"][0]["failed_outputs"]["wrong_id"], 1)
        failed = [item for item in details if item["failure"]]
        self.assertEqual(len(failed), invalid_count)
        for item in failed:
            self.assertFalse(item["passed"])
            self.assertNotIn("abstained", item["errors"])
            self.assertFalse(item["weak_checks_passed"])

    def test_disallows_extra_attempts_tools_and_hidden_metadata(self):
        for change in ({"provider": ""}, {"revision": ["unknown"]}, {"model": "a\nb"},
                       {"revision": "latest"}, {"parameters": {"api_key": "test"}},
                       {"model": "[link](url)"}, {"date": "2026-02-30"}, {"kind": "model"},
                       {"parameters": {}}, {"parameters": {"count": float("nan")}},
                       {"parameters": {"flags": [1]}}, {"exposure": True}, {"extra": "field"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_system(dict(self.system, **change))
        for change in ({"attempts": 2}, {"attempts": True}, {"tools": True}, {"tools": 0},
                       {"edited": True}, {"extra_instructions": True}, {"fresh_context": False}):
            with self.assertRaisesRegex(ValueError, "conditions"):
                validate_system(dict(self.system, conditions=dict(self.system["conditions"], **change)))

    def test_declared_model_parameters_and_comparability(self):
        params = dict(temperature=0, seed=42, top_p=1, max_output_tokens=256,
                      reasoning_effort="not-applicable")
        system = dict(self.system, kind="generative", parameters=params, model="test fixture")
        validate_system(system)
        check_conditions([system, dict(system, model="another fixture")])
        for change in ({"top_p": 1.1}, {"temperature": True}, {"seed": "5"}, {"seed": 0.25},
                       {"max_output_tokens": 0}, {"reasoning_effort": []}):
            with self.assertRaises(ValueError):
                validate_system(dict(system, parameters=dict(params, **change)))
        with self.assertRaisesRegex(ValueError, "missing generation"):
            validate_system(dict(system, parameters={"seed": 42}))
        for variation in (dict(system, interface="other"), dict(system, kind="classifier"),
                          dict(system, revision=None), dict(system, exposure="unknown"),
                          dict(system, parameters=dict(params, top_p=None)),
                          dict(system, parameters=dict(params, seed=7))):
            validate_system(variation)
            check_conditions([variation])
            with self.assertRaisesRegex(ValueError, "separately"):
                check_conditions([system, variation])

    def test_mismatched_or_duplicate_submissions_cannot_be_compared(self):
        with self.assertRaisesRegex(ValueError, "twice"):
            score(self.study, [self.run, self.run])
        other = Study.create(suites("reference"))
        with self.assertRaisesRegex(ValueError, "same requests"):
            score(other, [self.run])
        self.run.write(self.folder)
        with self.assertRaisesRegex(ValueError, "different packet"):
            Submission.load(other.packet, self.folder)
