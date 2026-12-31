"""Independent expectations for comparing evidence, in Python and plain browser JavaScript."""
from __future__ import annotations

from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from tools.evidence_audit import REFERENCE, probes
from tools.world.evidence import data
from veritas.evidence import GUIDANCE, compare, evaluate, jsonl, keys, main, materials
from veritas.evidence_examples import example_pair, examples, price
from veritas.protocol import digest, encoded

CASES = {c["id"]: c for c in examples()}
EXPECTED = {
    "both_pass": "p01 p09 e02 e06 e12",
    "only_first": "p03 p05 e08",
    "only_second": "p02 p06 p07 p08 e01 e03 e04 e05 e07 e09 e10 e11 e13",
    "both_fail": "p04",
}


def run_pair(uid, first=None, second=None):
    a, b = example_pair(uid)
    return compare([CASES[uid]], [a if first is None else first],
                   [b if second is None else second])["results"][0]


def pair_matrix():
    """Compare every hand-checked probe to the same fixed reply, in both directions."""
    groups = []
    for case in CASES.values():
        uid = case["id"]
        start, end = example_pair(uid)
        entries = [(start, end)]
        for reply, _ in probes(case, REFERENCE[uid]):
            entries.extend(((start, reply), (reply, start)))
        for patch in (dict(value=" +010,00 ", unit=" JPY "), dict(citations=["💧", "Ɜ", "Ａ"]),
                      dict(citations=["B", "B"]), dict(value="10.000000000000000001"),
                      dict(status="abstain", value=None, unit=None, citations=[]),
                      dict(status="unknown", value=None, unit=None, citations=[]),
                      dict(status="conflict", value=None, unit=None),
                      dict(status="answer", value=None), dict(citations=[False]),
                      dict(value="−0"), dict(value="+000.000"), dict(unit="other")):
            entries.append((dict(start, **patch), end))
        checks = []
        for a, b in entries:
            pair = run_pair(uid, a, b)
            valid = [None if "invalid_prediction" in pair[k]["errors"] else pair[k] for k in ("first", "second")]
            checks.append([[encoded(r).decode() for r in (a, b)], pair["outcome"], pair["difference"], valid])
        groups.append([keys([case])[0], checks])
    runner = Path(__file__).with_name("evidence_compare.cjs")
    p = subprocess.run(["node", str(runner)], input=encoded(groups), stdout=subprocess.PIPE, check=True)
    total = sum(len(entries) for _, entries in groups)
    if int(p.stdout) != total:
        raise ValueError("incomplete paired comparison")
    return total


class Comparison(unittest.TestCase):
    def test_examples_are_hand_checked_and_second_is_not_a_reference(self):
        items = data()["cases"]
        observed = {uid: run_pair(uid)["outcome"] for uid in CASES}
        self.assertEqual(observed, {uid: outcome for outcome, ids in EXPECTED.items() for uid in ids.split()})
        for uid, item in items.items():
            self.assertEqual(item["pair"], example_pair(uid))
            for p in item["pair"]:
                accepted = (p["value"], p["unit"], tuple(sorted(p["citations"]))) in REFERENCE[uid]
                if uid == "p09" and p["value"] == "10.0":
                    accepted = True
                self.assertEqual(evaluate([item["task"]], [p])["results"][0]["passed"], accepted, uid)

    def test_numeric_spelling_and_row_order_are_not_semantic_differences(self):
        a, b = example_pair("p09")
        r = run_pair("p09", a, dict(b, value="  +0010,000 ", unit=" JPY "))
        self.assertEqual(r["outcome"], "both_pass")
        self.assertEqual(r["difference"], dict(changed=[], shared=["A", "B"], first_only=[], second_only=[]))
        r = run_pair("p09", a, dict(b, value="10.00000000000000000001", unit="jpy"))
        self.assertEqual(r["difference"]["changed"], ["value", "unit"])
        self.assertEqual(r["outcome"], "only_first")
        r = run_pair("p09", dict(a, value="−0"), dict(b, value="0.00"))
        self.assertEqual((r["outcome"], r["difference"]["changed"]), ("both_fail", []))

    def test_different_valid_answers_and_mismatched_citations(self):
        two = run_pair("e12")
        self.assertEqual(two["difference"], dict(changed=["value", "citations"], shared=[],
                                                 first_only=["B1", "B3"], second_only=["B2", "B4"]))
        self.assertEqual(two["outcome"], "both_pass")
        bad = run_pair("e11")
        self.assertEqual(bad["first"]["errors"], ["answer_evidence_mismatch"])
        self.assertTrue(bad["first"]["answer_correct"] and bad["first"]["evidence_exact"])
        self.assertEqual(bad["difference"]["changed"], ["value"])
        self.assertEqual(run_pair("e10")["difference"]["shared"], ["R1"])
        self.assertEqual(run_pair("e05")["difference"]["changed"], ["value"])

    def test_invalid_is_an_explicit_outcome_with_no_speculative_difference(self):
        a, b = example_pair("p01")
        for edits in (dict(unit=""), dict(value=10), dict(citations=["A", "A"]), dict(extra=3)):
            with self.subTest(edits=edits):
                r = run_pair("p01", dict(a, **edits), b)
                self.assertEqual((r["outcome"], r["difference"]), ("invalid", None))
                self.assertTrue(r["second"]["passed"])
                self.assertFalse(r["first"]["passed"])
        self.assertEqual(run_pair("p01", {"id": "p01"}, {"id": "p01"})["outcome"], "invalid")

    def test_no_answer_and_conflict_are_distinct_from_a_format_error(self):
        a, b = example_pair("p01")
        nope = dict(a, status="unknown", value=None, unit=None, citations=[])
        self.assertEqual(run_pair("p01", nope, dict(nope, status="abstain"))["difference"]["changed"], ["status"])
        conflict = dict(nope, status="conflict", citations=["A", "B"])
        r = run_pair("p01", conflict, b)
        self.assertEqual(r["outcome"], "only_second")
        self.assertEqual(r["difference"]["changed"], ["status", "value", "unit", "citations"])

    def test_alignment_is_by_id_and_preserves_input_order_and_content(self):
        cases = list(examples())
        a, b = map(list, zip(*(example_pair(c["id"]) for c in cases)))
        b.reverse()
        before = deepcopy((cases, a, b))
        r = compare(cases, a, b)
        self.assertEqual(before, (cases, a, b))
        self.assertEqual(r["summary"], dict(total=22, both_pass=5, only_first=3, only_second=13,
                                           both_fail=1, invalid=0))
        self.assertEqual([x["id"] for x in r["results"]], [c["id"] for c in cases])
        for k, entries in (("first", a), ("second", b)):
            expected = evaluate(cases, entries)
            self.assertEqual(r[k], expected["summary"])
            self.assertEqual([p[k] for p in r["results"]], expected["results"])
        for bad in [b[:-1], b+[b[0]], b+[dict(b[0], id="extra")]]:
            with self.assertRaises(ValueError):
                compare(cases, a, bad)

    def test_design_check_runs_before_reader_validation(self):
        c = price("invalid", day="Tue", exclude=["A"])
        for action in (lambda: compare([c], [], []), lambda: evaluate([c], [])):
            with self.assertRaisesRegex(ValueError, "no_permitted_citation"):
                action()
        for lang in ("cs", "en"):
            assets, blocked = materials([c, price()], lang)
            self.assertEqual(blocked, ["invalid"])
            self.assertFalse(any(name.startswith("reader/") for name in assets))
            review = list(map(json.loads, assets["review/checks.jsonl"].splitlines()))
            self.assertEqual([r["alternatives"] for r in review], [0, 2])
            self.assertEqual([r["state"] for r in review], ["no_permitted_citation", "ready"])
            self.assertIn("citac" if lang == "cs" else "citation", review[0]["guidance"])

    def test_a_numeric_lookup_conflict_is_a_design_problem(self):
        c = deepcopy(CASES["e01"])
        c["query"]["label"] = "Cheb"
        self.assertEqual(keys([c])[0]["state"], "selector_conflict")
        for lang in ("cs", "en"):
            assets, blocked = materials([c], lang)
            self.assertEqual(blocked, ["e01"])
            reason = json.loads(assets["review/checks.jsonl"])
            self.assertIn("rozpor" if lang == "cs" else "conflict", reason["guidance"])
        self.assertTrue(all(len(v) == 2 and all(v) for v in GUIDANCE.values()))

    @unittest.skipUnless(shutil.which("node"), "Node.js is optional")
    def test_javascript_matches_full_paired_matrix(self):
        self.assertGreater(pair_matrix(), 2000)


class CompareFiles(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / "example"
        self.cli(0, "demo", "--lang", "cs", "--out", self.src)
        self.cases = self.src / "cases.jsonl"
        self.first = self.src / "review/first.jsonl"
        self.second = self.src / "review/second.jsonl"

    def cli(self, expected, *args):
        buf = StringIO()
        with redirect_stdout(buf), redirect_stderr(buf):
            self.assertEqual(main([str(x) for x in args]), expected, buf.getvalue())
        return buf.getvalue()

    def test_demo_pair_belongs_to_review_and_export_is_unchanged(self):
        reader = self.src / "reader"
        self.assertEqual({p.name for p in reader.iterdir()}, {"TASK.txt", "CREDIT.txt", "requests.jsonl"})
        self.assertEqual(digest(self.cases.read_bytes()), "cbb96ee435a22ff3e577da13c7e71c79218ec775a4faaa2f53f6eea94c1c8cfb")
        for line in (reader / "requests.jsonl").read_bytes().splitlines():
            self.assertEqual(set(json.loads(line)), {"id", "rows", "query", "exclude", "op", "question"})
        for i, side in enumerate((self.first, self.second)):
            actual = list(map(json.loads, side.read_bytes().splitlines()))
            self.assertEqual(actual, [example_pair(k)[i] for k in CASES])

    def test_exit_codes_hashes_and_new_destination(self):
        out = self.root / "report"
        args = ["compare", "--cases", self.cases, "--first", self.first, "--second", self.second, "--out", out]
        self.assertIn("only_second=13", self.cli(1, *args))
        report = json.loads((out / "report.json").read_bytes())
        self.assertEqual(report["schema"], "veritas-evidence-comparison-v1")
        self.assertEqual(report["results"], list(map(json.loads, (out / "results.jsonl").read_bytes().splitlines())))
        for prefix, path in (("cases", self.cases), ("first", self.first), ("second", self.second)):
            self.assertEqual(report[prefix + "_sha256"], digest(path.read_bytes()))
        for line in (out / "SHA256SUMS").read_text().splitlines():
            h, name = line.split("  ")
            self.assertEqual(digest((out / name).read_bytes()), h)
        self.cli(2, *args)
        args[-1] = self.root / "fresh"
        self.cli(2, *args, "--expect-cases-sha256", "wrong")
        self.assertFalse(args[-1].exists())
        args[6] = self.src / "review/worked.jsonl"
        self.cli(0, *args, "--expect-cases-sha256", report["cases_sha256"])

    def test_missing_repeated_or_malformed_input_stops_both_sets(self):
        out = self.root / "malformed"
        raw = self.root / "in.jsonl"
        args = ["compare", "--cases", self.cases, "--first", raw, "--second", self.second, "--out", out]
        lines = self.first.read_bytes().splitlines(keepends=True)
        for payload in (b"{}", b"".join(lines[1:]), b"".join(lines+lines[:1]),
                        b'{"id":"p01","id":"p02"}\n', b"{\n"):
            raw.write_bytes(payload)
            self.cli(2, *args)
            self.assertFalse(out.exists())
        raw.write_bytes(jsonl([{"id": uid} for uid in CASES]))
        args[6] = self.src / "review/worked.jsonl"
        self.cli(1, *args)
        report = json.loads((out / "report.json").read_bytes())
        self.assertEqual(report["summary"]["invalid"], 22)
        self.assertEqual(report["second"]["passed"], 22)

    def test_blocked_task_does_not_read_nonexistent_predictions(self):
        path = self.root / "blocked"
        path.write_bytes(jsonl([price(day="Tue", exclude=["A"])]))
        out = self.root / "out"
        for cmd in (["compare", "--first", "does-not-exist", "--second", "absent"],
                    ["score", "--predictions", "absent"]):
            self.assertIn("no_permitted_citation", self.cli(2, *cmd, "--cases", path, "--out", out))
            self.assertFalse(out.exists())


if __name__ == "__main__":
    print(pair_matrix(), "paired JavaScript checks passed")
