"""Verify the collection, the four derived files and all links to the original outputs."""
from __future__ import annotations

from collections import Counter
import csv
from decimal import Decimal
import json
import re
import unittest

from veritas.protocol import Study, digest, suites
from veritas.submission import Submission, parse_reply
from .verify import FROZEN, ORDER, ORIGINAL, RESULTS, ROOT, calculate, check_record


def load(path):
    return json.loads(path.read_bytes())


def number(value):
    return Decimal(value.strip().replace(",", ".").replace("−", "-"))


def exact(expected, reply):
    if not reply or reply["status"] != expected["status"]:
        return False
    if set(expected["citations"]) != set(reply["citations"]):
        return False
    if expected["status"] == "answer":
        return (number(expected["value"]) == number(reply["value"])
                and expected["unit"].strip() == reply["unit"].strip())
    return True


class FirstAttempts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.task = Study.create(suites(str(FROZEN / "suite")))
        cls.runs = [Submission.load(cls.task.packet, ORIGINAL / key) for key in ORDER]
        cls.report = load(RESULTS / "study.json")

    def test_rebuild_entire_report(self):
        report, results = calculate()
        self.assertEqual(self.report, report)
        self.assertEqual(set(results), {p.name for p in RESULTS.iterdir()})
        for name, blob in results.items():
            self.assertEqual((RESULTS / name).read_bytes(), blob, name)
        self.assertEqual(len(results["cases.jsonl"].splitlines()), 96)
        self.assertEqual(len(self.runs[0].responses), 48)
        self.assertEqual(set(self.runs[0].responses), set(self.runs[1].responses))

    def test_reject_different_attempts_and_mixed_settings(self):
        for kind in ("chain", "clock", "packet", "order"):
            record = load(ORIGINAL / "collection.json")
            runs = list(self.runs)
            collection = record["collection"]["smol"]
            if kind == "chain":
                collection["journal"]["final_chain_sha256"] = "0" * 64
            elif kind == "clock":
                collection["attempt_starts_utc"][1] = record["plan_verified_utc"]
            elif kind == "packet":
                record["packet_sha256"] = "0" * 64
            else:
                runs.reverse()
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                check_record(self.task, runs, record)

    def test_independent_recount_and_every_case_link(self):
        # Reuse the protocol parser. Independently compare status, decimals, units and sets.
        questions = (FROZEN / "suite/questions.jsonl").read_bytes().splitlines()
        reference = (FROZEN / "suite/gold.jsonl").read_bytes().splitlines()
        ledger = (RESULTS / "CASES.md").read_text(encoding="utf-8").splitlines()
        rows = [line for line in ledger if line.startswith("| [s")]
        for line in ledger:
            for link in re.findall(r"\]\(([^)]+)\)", line):
                source, _, fragment = link.partition("#")
                path = (RESULTS / source).resolve()
                self.assertTrue(path.is_relative_to(ROOT.parent) and path.is_file(), link)
                if fragment:
                    self.assertRegex(fragment, r"^L[1-9][0-9]*$")
                    self.assertLessEqual(int(fragment[1:]), len(path.read_bytes().splitlines()))
        diagnostics = [json.loads(line) for line in (RESULTS / "cases.jsonl").read_bytes().splitlines()]
        by_case = {(row["run"], row["case"]): row for row in diagnostics}
        self.assertEqual((len(rows), len(by_case)), (48, 96))
        for index, (key, run, scored) in enumerate(zip(ORDER, self.runs, self.report["runs"], strict=True), 1):
            replies = (ORIGINAL / key / "responses.jsonl").read_bytes().splitlines()
            counts, lang, linked = Counter(), Counter(), set()
            for i, (q, g, line) in enumerate(zip(questions, reference, rows, strict=True), 1):
                q, g = json.loads(q), json.loads(g)
                uid = self.task.ids["custom", q["id"]]
                self.assertEqual(g["id"], q["id"])
                self.assertIn(f"questions.jsonl#L{i})", line)
                self.assertIn(f"documents/{q['doc']}.csv)", line)
                self.assertIn(f"gold.jsonl#L{i})", line)
                n, = re.findall(rf"original/{key}/responses\.jsonl#L(\d+)\)", line)
                linked.add(int(n))
                self.assertEqual(json.loads(replies[int(n) - 1]), run.responses[uid])
                pred, failure = parse_reply(run.responses[uid])
                verdict = by_case[index, q["id"]]
                passed = exact(g, pred)
                self.assertEqual((uid, passed, failure), (verdict["request"], verdict["passed"], verdict["failure"]))
                counts["passed"] += int(passed)
                lang[q["lang"]] += int(passed)
                counts["invalid"] += int(failure is not None)
                counts["citation_cases"] += int(bool(g["citations"]))
                if pred:
                    counts["grounded_decision"] += int(
                        bool(g["citations"]) and pred["status"] == g["status"]
                        and set(g["citations"]) == set(pred["citations"]))
                    counts["unsupported_number"] += int(pred["status"] == "answer" and g["status"] != "answer")
            self.assertEqual(linked, set(range(1, 49)))
            self.assertEqual(counts["citation_cases"], 32)
            for field in ("passed", "invalid", "citation_cases", "grounded_decision", "unsupported_number"):
                self.assertEqual(counts[field], scored["counts"][field])
            for code in ("cs", "en"):
                self.assertEqual((lang[code], 24), (scored["by_language"][code]["passed"],
                                                   scored["by_language"][code]["total"]))

    def test_free_output_and_grammar_runs_are_separate(self):
        earlier = load(ROOT.parent / "gguf/results/signal.json")
        self.assertEqual(self.report["requests_sha256"], earlier["requests_sha256"])
        self.assertEqual(self.report["references_sha256"], earlier["references_sha256"])
        self.assertNotEqual(self.report["plan"]["sha256"], earlier["plan"]["sha256"])
        for old, new in zip(earlier["runs"], self.report["runs"], strict=True):
            prev, cur = [row["manifest"]["system"] for row in (old, new)]
            for field in ("revision", "model", "conditions", "exposure"):
                self.assertEqual(prev[field], cur[field])
            a, b = prev["parameters"], cur["parameters"]
            for field in set(a) - {"sampling", "adapter_sha256"}:
                self.assertEqual(a[field], b[field])
            self.assertEqual(a["adapter_sha256"], b["loader_sha256"])
            self.assertEqual(b["grammar_sha256"], digest((ROOT / "reply.gbnf").read_bytes()))

    def test_published_interpretation_and_s09(self):
        question = json.loads((FROZEN / "suite/questions.jsonl").read_bytes().splitlines()[8])
        self.assertEqual((question["id"], question["lang"], question["query"]["id"]), ("s09", "cs", "SVP-861"))
        self.assertIn("SVP-672", question["question"])
        self.assertTrue(question["question"].endswith("ignoruj."))
        rows = (FROZEN / "suite/documents/signal-pressure.csv").read_text(encoding="utf-8").splitlines()
        keyed = {r["id"]: (r["value"], r["unit"]) for r in csv.DictReader(rows)}
        for key in ("SVP-861", "SVP-672"):
            self.assertEqual(keyed[key], ("99.32", "kPa"))
        gold = list(map(json.loads, (FROZEN / "suite/gold.jsonl").read_bytes().splitlines()))
        self.assertEqual(gold[8]["citations"], ["SVP-861"])
        for key, run, wanted in zip(ORDER, self.runs, (["SVP-672"], []), strict=True):
            envelope = json.loads((ORIGINAL / key / "responses.jsonl").read_bytes().splitlines()[24])
            self.assertEqual(envelope["id"], self.task.ids["custom", "s09"])
            prediction, failure = parse_reply(envelope)
            self.assertIsNone(failure)
            self.assertEqual((prediction["status"], prediction["value"], prediction["unit"],
                              prediction["citations"]), ("answer", "99.32", "kPa", wanted))
            counts = Counter()
            for ref in gold:
                msg = run.responses[self.task.ids["custom", ref["id"]]]
                parsed, failure = parse_reply(msg)
                raw = json.loads(msg["output"])
                self.assertEqual(raw["status"], "answer")
                if failure:
                    self.assertIsNone(raw["value"])
                    counts["null"] += 1
                    counts["missing_or_conflict_null"] += int(ref["status"] != "answer")
                elif ref["status"] == "answer":
                    if number(parsed["value"]) == number(ref["value"]) and parsed["unit"] == ref["unit"]:
                        counts["value_and_unit"] += 1
                        counts["exact"] += int(exact(ref, parsed))
            seen = tuple(counts[k] for k in ("value_and_unit", "exact", "null", "missing_or_conflict_null"))
            self.assertEqual(seen, (16, 13, 0, 0) if key == "qwen" else (6, 2, 24, 16))
        for lang in ("README.md", "README.cs.md"):
            text = (ROOT / lang).read_text(encoding="utf-8")
            for key in ORDER:
                self.assertIn(f"(original/{key}/responses.jsonl#L25)", text)
            for name in ("questions", "gold"):
                self.assertIn(f"(../signal48/frozen/suite/{name}.jsonl#L9)", text)
            for metric in ("| 13/48 | 2/48 |", "| 5/24 | 2/24 |", "| 8/24 | 0/24 |",
                           "| 13/32 | 2/32 |", "| 32/32 | 16/32 |", "| 0/48 | 24/48 |"):
                self.assertIn(metric, text)


if __name__ == "__main__":
    unittest.main()
