"""Offline checks for prospective edits, isolated assignments, saved flags and actual truth."""

from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from tools import assigned_example, assigned_reader, omission, omission_review as review
from veritas.data import load_suite
from veritas.protocol import Requests, Study, _request, digest, encoded, unpack
from veritas.study import example, example_system
from veritas.submission import Submission

from tests.test_fresh_study import build


def dispatch(func, *args, status=0):
    output = StringIO()
    with redirect_stdout(output), redirect_stderr(output):
        try:
            code = func([str(k) for k in args]) or 0
        except SystemExit as exc:
            code = exc.code
    if code != status:
        raise AssertionError(output.getvalue())
    return output.getvalue()


class Omission(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.suite = build(self.root / "source")
        self.study = Study.create({"custom": load_suite(self.suite)})
        self.packet = self.root / "Reader.zip"
        self.study.packet.write_zip(self.packet)
        self.paths = [self.root / p for p in ("id", "both")]
        for path in self.paths:
            path.mkdir()
            example(self.study.packet, path.name).write(path)
        self.source = (self.packet, *self.paths)
        self.plan = omission.plan([self.source])
        self.registered = self.root / "plan"
        self.receipt = omission.issue(self.plan, self.registered)
        self.sha = digest(omission.line(self.receipt))
        self.flags = self.root / "feedback"
        self.runs = [self.root / s for s in ("a", "b")]

    def collect(self, *, changed=None):
        for i, method in enumerate(("id", "both")):
            path = self.runs[i]
            path.mkdir()
            sample = example(self.plan.packet, method)
            if changed:
                changed(i, sample)
            sample.write(path)
        data = omission.write_flags(self.plan, self.runs, self.flags)
        return digest(omission.line(data))

    def test_exactly_one_row_removed_and_wrap_on_final_row(self):
        originals = {r["id"]: unpack(r) for r in self.study.packet.records}
        probes = {r["id"]: unpack(r) for r in self.plan.packet.records}
        self.assertEqual(len(probes), 12)
        self.assertTrue(originals.keys().isdisjoint(probes))
        removed = set()
        for row in self.plan.pairs:
            question, full = originals[row["request"]]
            answer = self.plan.origins[row["request"]]
            i, = [idx for idx, cell in enumerate(full) if [cell["id"]] == answer["citations"]]
            for name, pos in (("cited", i), ("next", (i + 1) % 3)):
                q, changed = probes[row[name]]
                self.assertEqual(q, dict(question, id=row[name]))
                self.assertEqual(changed, full[:pos] + full[pos + 1:])
                removed.add((name, full[pos]["id"]))
        self.assertEqual(len(removed), 6)

    def test_no_map_keys_or_prior_predictions_in_an_assignment(self):
        for i, method in enumerate(("id", "both"), 1):
            folder = self.registered / f"reader-{i}"
            self.assertEqual({p.name for p in folder.iterdir()}, {"assignment.json", "Reader.zip"})
            ready = assigned_reader.preflight(folder, system=assigned_example.settings(method),
                                               expected_sha256=self.receipt["assignments"][i - 1])
            self.assertEqual(ready.reader, i)
            self.assertEqual(ready.count, 12)
            for record in Requests.load(folder / "Reader.zip").records:
                question, _ = unpack(record)
                self.assertEqual(set(question), {"doc", "id", "lang", "question"})
                self.assertNotIn(question["id"], self.plan.origins)
        self.assertEqual((self.registered / "reader-1/Reader.zip").read_bytes(),
                         (self.registered / "reader-2/Reader.zip").read_bytes())

    def test_reuse_can_never_claim_unseen(self):
        for exposure, target in (("unseen", "public"), ("public", "public"), ("trained", "trained")):
            system = dict(example_system("id"), exposure=exposure)
            value = omission.followup(system)
            self.assertEqual(value["exposure"], target)
            self.assertNotIn("date", value)
            self.assertEqual(system["exposure"], exposure)

    def test_overlap_duplicate_reader_and_missing_selection_stop_before_probe(self):
        with self.assertRaisesRegex(ValueError, "overlap"):
            omission.plan([self.source, self.source])
        with self.assertRaisesRegex(ValueError, "distinct"):
            omission.plan([(self.packet, self.paths[0], self.paths[0])])
        run = example(self.study.packet, "id")
        for record in run.responses.values():
            record.update(output=None, outcome="refusal")
        run.write(self.paths[0])
        with self.assertRaisesRegex(ValueError, "no eligible"):
            omission.plan([self.source])

    def test_single_row_and_no_original_overlap(self):
        request = _request({"lang": "cs", "question": "Ž1?", "doc": "q"},
                           [dict(id="Ž1", label="Dům", value="-1", unit="K")])
        with self.assertRaisesRegex(ValueError, "at least two"):
            omission._pair(request, None, None)

    def test_registration_reconstructed_from_exact_submissions(self):
        self.assertEqual(omission.verify(self.plan, self.registered, self.sha), self.receipt)
        with self.assertRaisesRegex(ValueError, "independently"):
            omission.verify(self.plan, self.registered, "0" * 64)
        path = self.registered / "pairs.jsonl"
        path.write_bytes(b"{}\n")
        with self.assertRaisesRegex(ValueError, "pairs.jsonl"):
            omission.verify(self.plan, self.registered, self.sha)

    def test_order_and_settings_must_match_originals(self):
        runs = [example(self.plan.packet, k) for k in ("both", "id")]
        with self.assertRaisesRegex(ValueError, "system, order"):
            omission.inspect(self.plan, runs)
        runs.reverse()
        runs[0].system["parameters"]["extra"] = True
        with self.assertRaisesRegex(ValueError, "system, order"):
            omission.inspect(self.plan, runs)

    def test_flags_are_text_free_and_rechecked_prior_to_scoring(self):
        def modify(pos, run):
            if pos == 0:
                run.responses[self.plan.pairs[0]["cited"]]["output"] = "private content"

        pin = self.collect(changed=modify)
        data = (self.flags / "flags.jsonl").read_bytes()
        for term in (b"private", b"42.2", b"Sever", b"XJ7"):
            self.assertNotIn(term, data)
        result = review.inspect(self.plan, self.runs, self.flags, pin)
        self.assertEqual(result[2][0]["issues"]["cited"], ["invalid_format", None])
        report, records = review.score(self.plan, result, [self.study])
        totals = report["by_source"][self.study.packet.sha256]
        self.assertEqual(totals["rules"]["either"]["false_alarms"], 1)
        self.assertEqual(totals["rules"]["either"]["wrong"], 0)
        self.assertEqual(totals["on_modified_tables"][0]["cited"]["invalid"], 1)
        self.assertEqual(totals["on_modified_tables"][0]["cited"]["passed"], 5)
        self.assertEqual(len(records.splitlines()), 6)
        with self.assertRaisesRegex(ValueError, "feedback"):
            review.inspect(self.plan, self.runs, self.flags, "0" * 64)
        (self.flags / "flags.jsonl").write_bytes(data + b"\n")
        with self.assertRaisesRegex(ValueError, "flags"):
            review.inspect(self.plan, self.runs, self.flags, pin)

    def test_feedback_must_cover_all_sources_and_real_changed_answers(self):
        pin = self.collect()
        screened = review.inspect(self.plan, self.runs, self.flags, pin)
        for sources in ([], [self.study, self.study]):
            with self.assertRaisesRegex(ValueError, "matching trusted"):
                review.score(self.plan, screened, sources)
        report, raw = review.score(self.plan, screened, [self.study])
        c = report["by_source"][self.study.packet.sha256]["rules"]["either"]
        self.assertEqual((c["total"], c["retained"], c["review"]), (6, 6, 0))
        for row in map(json.loads, raw.splitlines()):
            self.assertEqual(row["probes"]["cited"]["expected"], "unknown")
            self.assertEqual(row["probes"]["next"]["expected"], "answer")
            self.assertFalse(any(row["alerts"].values()))

    def test_conflict_after_removing_an_unrelated_row_becomes_unknown_only_if_selector_is_lost(self):
        full = next(iter(self.study.collection["custom"].documents.values()))
        query = {"id": full[0]["id"], "label": "  " + full[1]["label"].swapcase() + "  "}
        self.assertEqual(review.expected(query, full)["status"], "conflict")
        self.assertEqual(review.expected(query, full[:-1])["status"], "conflict")
        self.assertEqual(review.expected(query, full[1:])["status"], "unknown")
        self.assertEqual(review.expected(query, [full[0], full[2]])["status"], "unknown")

    def test_same_measurement_with_different_citation_fails_and_decimal_comma_is_equal(self):
        pair = self.plan.pairs[0]
        uid = pair["next"]
        origin = self.plan.origins[pair["request"]]
        reply = dict(origin, id=uid, value=origin["value"].replace(".", ",") + "0")
        row = dict(id=uid, outcome="response", output=encoded(reply).decode())
        self.assertIsNone(omission._check(row, "next", origin))
        row["output"] = encoded(dict(reply, citations=["OTHER"])).decode()
        self.assertEqual(omission._check(row, "next", origin), "changed_measurement_or_citation")
        row.update(outcome="timeout", output=None)
        for variant in omission.VARIANTS:
            self.assertEqual(omission._check(row, variant, origin), "timeout")

    def test_cli_no_overwrite_and_exit_codes(self):
        base = ["--base", *self.source]
        registration = ["--registration", self.registered, "--sha256", self.sha]
        self.assertIn("already exists", dispatch(omission.main, "plan", *base, "--out", self.registered, status=2))
        self.assertIn("separate", dispatch(omission.main, "plan", *base, "--out", self.paths[0] / "bad", status=2))
        self.assertIn("6 agreements", dispatch(omission.main, "check", *base, *registration))
        pin = self.collect()
        dest = self.root / "report"
        args = [*base, *registration, "--runs", *self.runs, "--feedback", self.flags,
                "--feedback-sha256", pin, "--suite", self.suite, "--out", dest]
        self.assertIn("6 of 18", dispatch(review.main, *args))
        self.assertTrue((dest / "OMISSION.md").exists())
        self.assertIn("already exists", dispatch(review.main, *args, status=2))
