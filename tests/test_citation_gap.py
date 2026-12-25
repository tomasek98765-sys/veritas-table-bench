"""A permissive diagnostic is never allowed to repair or replace an official verdict."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from experiments.districts import audit as districts
from experiments.filters import audit_inputs as first
from experiments.order import audit_inputs as second
from tools import evidence_checks as checks, review_run
from veritas.protocol import encoded
from veritas.study_metrics import score
from veritas.submission import Submission

ROOT = Path(__file__).resolve().parents[1]


def sample(status, **extra):
    item = dict(id="r", status=status, value=None, unit=None, citations=[])
    if status == "answer":
        item.update(value="1.50", unit="kg", citations=["A"])
    elif status == "conflict":
        item["citations"] = ["A", "B"]
    return {**item, **extra}


def inspect(status, reply):
    record = dict(id="r", output=reply if isinstance(reply, str) else encoded(reply).decode(), outcome="response")
    prior = deepcopy(record)
    result = checks.inspect_case(sample(status), record, {"A": (Decimal("1.50"), "kg")})
    if prior != record:
        raise AssertionError("reply was modified")
    return result


class CitationGap(unittest.TestCase):
    def test_only_the_citation_field_can_be_ignored(self):
        for status in ("answer", "conflict", "unknown"):
            omitted = sample(status)
            del omitted["citations"]
            choices = [(omitted, "citations_omitted"),
                       (sample(status, citations="A"), "citations_not_list"),
                       (sample(status, citations=[{}, {}]), "invalid_row_id"),
                       (sample(status, citations=[" leading"]), "invalid_row_id"),
                       (sample(status, citations=["A", "A"]), "duplicate_row_id")]
            if status == "unknown":
                choices.append((sample(status, citations=["A"]), "forbidden_citations"))
            for answer, reason in choices:
                with self.subTest(status=status, reason=reason):
                    totals, flags, failure = inspect(status, answer)
                    self.assertEqual(flags, ["unusable"])
                    self.assertEqual(totals[reason], 1)
                    self.assertEqual(failure, "invalid_format")
                    self.assertEqual(sum(totals[r] for r in checks.CITATION_FAILURES), 1)
                    self.assertEqual(totals["invalid_citation_" + status], 1)
                    for key in ("passed", "wrong_evidence", "answer_without_evidence_check"):
                        self.assertEqual(totals[key], 0)
                    for key in ("ignoring_citations", "citation_gap", "invalid_citation_only", "unusable"):
                        self.assertEqual(totals[key], 1)

    def test_keep_all_non_citation_rules_and_compare_values_exactly(self):
        item = sample("answer", citations=None)
        data = encoded(item).decode()
        for bad in (dict(item, id="other"), dict(item, new=1), dict(item, unit="KG"),
                    dict(item, value="1.500000000000000000001"), dict(item, value=1.5),
                    dict(item, value="1.5e0"), sample("conflict", citations=None),
                    '{}', "   ", "~~~\n"+data+"\n~~~", data+"\n"+data,
                    data.replace(',"id"', ',\n"id"'), data.replace(',"id"', ',"id":"r","id"'),
                    data.replace("null", '{"a":1,"a":2}'), "[]", data[:-1]):
            with self.subTest(bad=bad):
                totals, flags, failure = inspect("answer", bad)
                self.assertEqual(totals["ignoring_citations"], 0)
                self.assertEqual(totals["citation_gap"], 0)
                self.assertEqual(flags, ["unusable"])
                self.assertIn(failure, ("invalid_format", "empty", "wrong_id"))
        totals, _, _ = inspect("answer", dict(item, value=" +01,500 ", unit=" kg "))
        self.assertEqual(totals["invalid_citation_only"], 1)

    def test_wrong_rows_and_rejections_are_disjoint(self):
        for status in ("answer", "conflict", "unknown"):
            totals, _, _ = inspect(status, sample(status))
            self.assertEqual((totals["ignoring_citations"], totals["passed"], totals["citation_gap"]), (1, 1, 0))
        for status in ("answer", "conflict"):
            totals, _, failure = inspect(status, sample(status, citations=["Z"]))
            self.assertIsNone(failure)
            self.assertEqual((totals["citation_gap"], totals["wrong_evidence"], totals["invalid_citation_only"]),
                             (1, 1, 0))
        totals, _, _ = inspect("unknown", sample("abstain", citations=["A"]))
        self.assertEqual(totals["citation_gap"], 0)

    def test_districts_diagnostic_changes_no_other_grades(self):
        # The independent reader reconstructs the original key from the prompt.
        cases = districts.audit(districts.ROOT / "frozen")
        study, _ = review_run.companion_inputs("districts-576")
        for position, (name, expected) in enumerate((("window", (401, 481, 507)), ("gru", (432, 494, 504))), 1):
            replies = districts.transcripts(name, cases, position)
            observed = [set(), set(), set()]
            for uid, text in replies.items():
                answer, reference = json.loads(text), cases[uid]["expected"]
                self.assertEqual(set(answer), {"id", "status", "value", "unit", "citations"})
                self.assertEqual(answer["id"], uid)
                if any(answer[k] != reference[k] for k in ("status", "value", "unit")):
                    continue
                observed[2].add(uid)
                refs = answer["citations"]
                if len(refs) != len(set(refs)):
                    self.assertEqual(answer["status"], "conflict")
                    continue
                self.assertFalse(refs and answer["status"] == "unknown")
                observed[1].add(uid)
                if sorted(refs) == sorted(reference["citations"]):
                    observed[0].add(uid)
            self.assertEqual(tuple(map(len, observed)), expected)
            run = Submission.load(study.packet, districts.ROOT / "original" / name)
            _, grades = score(study, [run])
            audit, findings = checks.analyze(study, run, grades)
            self.assertEqual({r["request"] for r in grades if r["passed"]}, observed[0])
            self.assertEqual({r["request"] for r in findings if "citation_failure" in r}, observed[2] - observed[1])
            self.assertEqual(tuple(audit["counts"][key] for key in
                                   ("passed", "answer_without_evidence_check", "ignoring_citations")), expected)

    def test_independent_comparison_with_the_actual_raw_records(self):
        # The archived outputs have exactly five keys, plain decimal strings and matching IDs.
        # Compare these restricted records literally after omitting just the citation field.
        targets = {("filters-756","window"): (701, 706, 5, 0), ("filters-756","gru"): (754, 754, 0, 0),
                   ("order-1512","window"): (1439, 1481, 10, 32), ("order-1512","gru"): (1504, 1510, 6, 0)}
        for slug, inputs in (("filters-756", first), ("order-1512", second)):
            cases = inputs.audit()
            study, _ = review_run.companion_inputs(slug)
            for reader in ("window", "gru"):
                folder = inputs.ROOT / "original" / reader
                original = (folder / "responses.jsonl").read_bytes()
                run = Submission.load(study.packet, folder)
                report, grades = score(study, [run])
                audit, flags = checks.analyze(study, run, grades)
                found = {row["request"] for row in flags if row.get("citation_failure") == "duplicate_row_id"}
                totals, rejected = Counter(), set()
                for line in original.splitlines():
                    record = json.loads(line)
                    case = cases[record["id"]]
                    try:
                        actual = json.loads(record["output"])
                    except json.JSONDecodeError:
                        continue
                    self.assertEqual(set(actual), {"id", "status", "value", "unit", "citations"})
                    self.assertEqual(actual["id"], record["id"])
                    if any(actual[k] != case["expected"][k] for k in ("status", "value", "unit")):
                        continue
                    totals["relaxed"] += 1
                    if sorted(actual["citations"]) == sorted(case["expected"]["citations"]):
                        totals["strict"] += 1
                    else:
                        totals[actual["status"]] += 1
                        rejected.add(record["id"])
                    if (slug == "order-1512" and case["lang"] == "en" and case["factors"]["contrast"] == "name"
                            and case["factors"]["second"] and case["factors"]["first"] == "code"):
                        totals["primary"] += 1
                self.assertEqual(found, rejected)
                expected = targets[slug, reader]
                self.assertEqual(tuple(totals[k] for k in ("strict", "relaxed", "conflict", "unknown")), expected)
                if (slug, reader) == ("order-1512", "window"):
                    self.assertEqual(totals["primary"], 33)
                c = audit["counts"]
                self.assertEqual((c["passed"], c["ignoring_citations"], c["invalid_citation_conflict"],
                                  c["invalid_citation_unknown"]), expected)
                self.assertEqual(c["passed"], report["runs"][0]["counts"]["passed"])
                self.assertEqual(c["citation_gap"], sum(t["citation_gap"] for t in audit["by_language"].values()))
                self.assertTrue(original == run.bytes())

    def test_no_submitted_citation_or_raw_text_in_diagnostic_files(self):
        study, _ = review_run.companion_inputs("signal-48")
        from veritas.study import example
        run = example(study.packet, "both")
        suite = study.collection["custom"]
        q = next(q for q, g in zip(suite.questions, suite.gold, strict=True) if g["status"] == "unknown")
        key = study.ids["custom", q["id"]]
        marker = "an untrusted string that must never appear in a report"
        run.responses[key]["output"] = encoded(sample("unknown", id=key, citations=[marker, marker])).decode()
        _, cases = score(study, [run])
        with TemporaryDirectory() as work:
            folder = Path(work)
            counts = checks.write(folder, study, run, cases)
            self.assertGreaterEqual(counts["duplicate_row_id"], 1)
            for target in folder.iterdir():
                self.assertNotIn(marker.encode(), target.read_bytes())
