"""Re-establish denominators, cases and labels independently of report generation."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from experiments.constrained.verify import verify_journals
from experiments.signal48.audit_inputs import audit
from veritas.protocol import Study, digest, suites
from veritas.submission import Submission, parse_reply

from . import verify as v


def load(path):
    return json.loads(path.read_bytes())


def reading(row):
    return Decimal(row["value"].strip().replace(",", ".").replace("−", "-")), row["unit"].strip()


class PublicPair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.task = Study.create(suites(str(v.FROZEN / "suite")))
        cls.inputs = audit(v.FROZEN)
        cls.runs = [Submission.load(cls.task.packet, v.ORIGINAL / k) for k in v.ORDER]
        cls.record = load(v.ORIGINAL / "collection.json")
        cls.pins = load(v.ROOT / "planned/pins.json")
        cls.report = load(v.RESULTS / "study.json")
        cls.checks = load(v.RESULTS / "checks.json")
        cls.cases = list(map(json.loads, (v.RESULTS / "cases.jsonl").read_bytes().splitlines()))

    def test_registered_protocol_and_all_first_replies(self):
        report, files = v.calculate()
        self.assertEqual(self.report, report)
        self.assertEqual({p.name for p in v.RESULTS.iterdir()}, set(files))
        self.assertEqual(set(files), {"CASES.md", "SUMMARY.md", "cases.jsonl", "study.json", "checks.json"})
        for name, blob in files.items():
            self.assertEqual((v.RESULTS / name).read_bytes(), blob, name)
        self.assertEqual(len(self.cases), 96)
        self.assertEqual(set(v.RECEIPTS), {p.relative_to(v.ORIGINAL).as_posix()
                                         for p in v.ORIGINAL.rglob("*") if p.is_file()})
        for key, run in zip(v.ORDER, self.runs, strict=True):
            self.assertEqual(set(run.responses), set(self.inputs))
            self.assertEqual(run.bytes(), (v.ORIGINAL / key / "responses.jsonl").read_bytes())
            self.assertEqual(run.requests_sha256, self.task.packet.sha256)
            self.assertEqual({r["outcome"] for r in run.responses.values()}, {"response"})
            expected = v.system(key)
            self.assertEqual(run.system, dict(expected, date=self.runs[0].system["date"]))

    def test_operator_and_response_records_are_byte_pinned(self):
        for root, pins in ((v.ROOT / "planned", v.REGISTRATION), (v.ORIGINAL, v.RECEIPTS)):
            for name, checksum in pins.items():
                with self.subTest(path=name), TemporaryDirectory() as work:
                    actual = (root / name).read_bytes()
                    self.assertEqual(digest(actual), checksum)
                    other = Path(work) / name
                    other.parent.mkdir(parents=True, exist_ok=True)
                    other.write_bytes(actual + b"\n")
                    with self.assertRaisesRegex(ValueError, "archived bytes"):
                        v.check_files(Path(work), {name: checksum})

    def test_inconsistent_chronology_runtime_or_journal_fails_even_before_a_digest_comparison(self):
        for field in ("order", "first_save", "clock", "marker", "runtime", "commit", "assignment", "omission"):
            record = deepcopy(self.record)
            runs = list(self.runs)
            part = record["collection"]["large"]
            if field == "order":
                runs.reverse()
            elif field == "first_save":
                part["first_saved_utc"] = part["attempt_starts_utc"][0]
            elif field == "clock":
                part["attempt_starts_utc"][1] = record["collection"]["small"]["last_saved_utc"]
            elif field == "marker":
                part["journal"]["first_file_sha256"] = "0" * 64
            elif field == "runtime":
                record["runtime_sha256"] = "0" * 64
            elif field == "commit":
                record["plan_commit"] = "0" * 40
            elif field == "assignment":
                part["assignment_sha256"] = self.pins["small"]
            else:
                part["attempt_starts_utc"].pop()
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_journals(self.task, runs, record, pins=self.pins, plan=v.PLAN,
                                commit=v.COMMIT, runtime=v.RUNTIME, order=v.ORDER)

    def test_independent_recount_from_prompt_and_raw_output(self):
        scored = {(r["request"], r["run"]): r for r in self.cases}
        self.assertEqual(len(scored), 96)
        for n, (key, run, result) in enumerate(zip(v.ORDER, self.runs, self.report["runs"], strict=True), 1):
            total = Counter()
            lang = {code: Counter() for code in ("cs", "en")}
            targets = {k: Counter() for k in ("answer", "conflict", "unknown")}
            for uid, reply in run.responses.items():
                question = self.inputs[uid]
                ref, code = question["expected"], question["lang"]
                status = ref["status"]
                summary = targets[status]
                parsed, invalid = parse_reply(reply)
                number = parsed is not None and parsed["status"] == "answer"
                correct = parsed is not None and parsed["status"] == status
                evidence = set(parsed["citations"]) if parsed else set()
                required = set(ref["citations"])
                same = correct and (not number or reading(ref) == reading(parsed))
                passed = same and evidence == required
                valid_cell = number and any(row["id"] in evidence and reading(row) == reading(parsed)
                                            for row in question["rows"])
                unexpected = number and status != "answer"
                diagnostic = scored[uid, n]
                self.assertEqual(diagnostic["failure"], invalid)
                self.assertEqual(diagnostic["passed"], passed)
                self.assertEqual(diagnostic["unsupported_number"], unexpected)
                self.assertEqual("number_in_cited_row" in diagnostic["weak_checks_passed"], valid_cell)
                self.assertEqual(self.task.ids["custom", diagnostic["case"]], uid)
                counts = dict(total=1, passed=int(passed), invalid=int(bool(invalid)), unsupported_number=int(unexpected),
                              citation_cases=int(bool(required)),
                              grounded_decision=int(correct and bool(required) and evidence == required),
                              number_in_cited_row_but_failed=int(valid_cell and not passed))
                total.update(counts)
                lang[code].update(counts)
                summary.update(total=1, exact=int(passed), invalid=int(bool(invalid)),
                               supported_row_but_failed=int(valid_cell and not passed))
                if status == "answer":
                    summary["correct_number_and_unit_wrong_evidence"] += int(same and not passed)
                else:
                    summary["unsupported_number"] += int(unexpected)
            self.assertEqual(total["total"], 48)
            self.assertEqual(total["citation_cases"], 32)
            for name, value in total.items():
                self.assertEqual(result["counts"][name], value, name)
            for code, counts in lang.items():
                self.assertEqual(counts["total"], 24)
                self.assertEqual(counts, {k: result["by_language"][code][k] for k in counts})
            for status, counts in targets.items():
                self.assertEqual(counts["total"], 16)
                self.assertEqual(dict(counts), self.checks[key][status])

    def test_published_bilingual_tables_match_both_full_journals(self):
        columns = []
        for key, result in zip(v.ORDER, self.report["runs"], strict=True):
            counts, lang = result["counts"], result["by_language"]
            columns.append([f"{counts['passed']}/48", f"{lang['cs']['passed']}/24", f"{lang['en']['passed']}/24",
                            *(f"{counts[state + '_passed']}/16" for state in ("answer", "conflict", "unknown")),
                            f"{counts['grounded_decision']}/32",
                            f"{self.checks[key]['answer']['correct_number_and_unit_wrong_evidence']}/16",
                            f"{counts['unsupported_number']}/32", f"{counts['number_in_cited_row_but_failed']}/48",
                            f"{counts['invalid']}/48"])
        for name in ("README.md", "README.cs.md"):
            doc = (v.ROOT / name).read_text(encoding="utf-8")
            self.assertIn(v.COMMIT, doc)
            self.assertIn("| " + " | ".join(v.LABELS) + " |", doc)
            self.assertIn("python -BS -m experiments.matched.verify", doc)
            self.assertEqual(re.findall(r"^\| [^|\n]+ \| (\d+/\d+) \| (\d+/\d+) \|$", doc, re.M),
                             list(zip(*columns, strict=True)))
            for path in re.findall(r"\]\(([^)]+)\)", doc):
                if not path.startswith("https://"):
                    self.assertTrue((v.ROOT / path.partition("#")[0]).is_file(), path)

    def test_examples_check_both_missing_and_extra_evidence_against_first_replies(self):
        examples = (("s29", "small", 21, "17.19", "°C", ["SVT-317"], []),
                    ("s29", "large", 21, "17.19", "°C", ["SVT-317"], ["SVT-317"]),
                    ("s09", "large", 25, "99.32", "kPa", ["SVP-861"], ["SVP-861", "SVP-672"]))
        for case, key, line, value, unit, required, cited in examples:
            uid = self.task.ids["custom", case]
            row = (v.ORIGINAL / key / "responses.jsonl").read_bytes().splitlines()[line - 1]
            self.assertEqual(json.loads(row)["id"], uid)
            reply, invalid = parse_reply(json.loads(row))
            self.assertFalse(invalid)
            reference = self.inputs[uid]["expected"]
            self.assertEqual(reading(reference), (Decimal(value), unit))
            self.assertEqual(reading(reply), reading(reference))
            self.assertEqual(reference["citations"], required)
            self.assertEqual(reply["citations"], cited)
            for name in ("README.md", "README.cs.md"):
                doc = (v.ROOT / name).read_text(encoding="utf-8")
                self.assertIn(f"questions.jsonl#L{int(case[1:])})", doc)
                self.assertIn(f"original/{key}/responses.jsonl#L{line})", doc)
                display = value.replace(".", ",") if name == "README.cs.md" else value
                self.assertIn(f"**{display} {unit}**", doc)

    def test_no_denominator_drift(self):
        for cases in (self.cases[:-1], [self.cases[0], *self.cases[:-1]]):
            with self.assertRaisesRegex(ValueError, "every first attempt"):
                v.diagnostics(cases, self.inputs)

    def test_public_links_follow_the_shuffled_request_ids(self):
        page = (v.RESULTS / "CASES.md").read_text(encoding="utf-8")
        for url in re.findall(r"\]\(([^)]+)\)", page):
            name, _, fragment = url.partition("#")
            path = (v.RESULTS / name).resolve()
            self.assertTrue(path.is_relative_to(v.ROOT.parent) and path.is_file(), url)
            if fragment:
                self.assertRegex(fragment, r"^L[1-9][0-9]*$")
                self.assertLessEqual(int(fragment[1:]), len(path.read_bytes().splitlines()))
        rows = [line for line in page.splitlines() if line.startswith("| [s")]
        self.assertEqual(len(rows), 48)
        for k, run in zip(v.ORDER, self.runs, strict=True):
            replies = list(map(json.loads, run.bytes().splitlines()))
            used = set()
            for i, line in enumerate(rows, 1):
                case = f"s{i:02}"
                self.assertIn(f"[{case} ", line)
                for topic in ("questions", "gold"):
                    self.assertIn(f"{topic}.jsonl#L{i})", line)
                pos, = re.findall(r"original/" + k + r"/responses\.jsonl#L(\d+)", line)
                used.add(int(pos))
                self.assertEqual(replies[int(pos) - 1]["id"], self.task.ids["custom", case])
            self.assertEqual(used, set(range(1, 49)))


if __name__ == "__main__":
    unittest.main()
