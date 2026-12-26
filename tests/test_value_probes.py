"""Black-box and contract tests of the simulated excluded-cell diagnostic."""

from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from decimal import Decimal
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools import key_review
from tools import value_cases as source, value_probe as probe, value_probe_demo as demo, value_probe_report as report
from veritas.data import read_jsonl
from veritas.protocol import digest, encoded, unpack
from veritas.study_metrics import score
from veritas.submission import Submission


class ValueCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = TemporaryDirectory()
        cls.addClassCleanup(cls.work.cleanup)
        cls.study, cls.pairs = source.build(demo.TABLE, Path(cls.work.name) / "suite")
        cls.original, cls.defect = demo.responses(cls.study.packet)
        cls.select = cls.pairs[0]
        cls.keys = [cls.select["ids"][arm] for arm in source.ARMS]

    def evaluate(self, run):
        primary, cases = score(self.study, [run])
        summary, blob = report.review(self.study, self.pairs, run, primary["runs"][0], cases, 1)
        self.assertEqual(digest(blob), summary["groups_sha256"])
        self.assertEqual(sum(summary["all"]["patterns"].values()), 24)
        return summary, list(map(json.loads, blob.splitlines()))

    def modified(self, index, **fields):
        records = deepcopy(self.defect.responses)
        rec = records[self.keys[index]]
        if "outcome" in fields:
            rec.update(fields)
        else:
            rec["output"] = encoded(dict(json.loads(rec["output"]), **fields)).decode()
        return Submission.create(self.study.packet, self.defect.system, list(records.values()))

    def test_build_recreates_all_control_groups_independent_of_order(self):
        with TemporaryDirectory() as work:
            fresh, mapping = source.build(demo.TABLE, Path(work) / "fresh")
            self.assertEqual(self.pairs, mapping)
            self.assertEqual(self.study.packet.sha256, fresh.packet.sha256)
            source.validate(fresh, list(reversed(mapping)))
        self.assertEqual((len(self.study.packet.records), len(self.pairs)), (96, 24))
        self.assertEqual(len({r["id"] for r in self.study.packet.records}), 96)
        docs = {r["id"]: unpack(r)[1] for r in self.study.packet.records}
        for pair in self.pairs:
            a, b, c, d = [docs[pair["ids"][k]] for k in source.ARMS]
            self.assertEqual(a, b)
            self.assertEqual(c, d)
            (left, right), = [(x, y) for x, y in zip(a, c, strict=True) if x != y]
            self.assertEqual(left, dict(right, value=left["value"]))
            self.assertEqual(left["id"], pair["other"])
            self.assertEqual(len(left["value"].split(".")[1]), len(right["value"].split(".")[1]))

    def test_mixed_precision_and_full_decimal_equality(self):
        for a,b in (("4", "0.30"), ("-0.00", "1.2000"), ("-1.1", "3"),
                    ("0.3000000000000000000000000000000000000001", "0.3000000000000000000000000000000000000002")):
            x,y = source.variants(a,b)
            self.assertEqual((Decimal(a),Decimal(b)), (Decimal(x),Decimal(y)))
            self.assertEqual(len(x.partition(".")[2]), len(y.partition(".")[2]))
            self.assertNotEqual(a,x)
            self.assertNotEqual(Decimal(x), Decimal(y))

    def test_custom_source_keeps_visible_punctuation_and_bom(self):
        raw = ('id,label,value,unit\r\n"X) 17","Javor, červený",0.0007,kg\r\n'
               '"Y/16","Javor",-12.600,kg\r\n"Z.0","Smrk",22,kg\r\n"Ø 3","Topol",12.6,kg\r\n').encode("utf-8-sig")
        with TemporaryDirectory() as work:
            study, _ = source.build(raw, Path(work) / "suite")
            primary, _ = score(study, list(demo.responses(study.packet)))
            self.assertEqual([r["counts"]["passed"] for r in primary["runs"]], [96, 80])

    def test_review_sheet_preserves_prompts_without_controls_or_reference_data(self):
        with TemporaryDirectory() as work:
            table = Path(work) / "test.csv"
            target = Path(work) / "prepared"
            table.write_bytes(demo.TABLE.replace(b"Alder", b"</script><div>X</div>"))
            fields = probe.prepare(table, target, lang="cs")
            sheet = (target / "Review.html").read_bytes()
            self.assertIn(b'<html lang="cs"', sheet)
            self.assertNotIn(b"</script><div>X", sheet)
            data = json.loads(sheet.split(b'<script id="data" type="application/json">')[1].split(b"</script>")[0])
            self.assertEqual(data["requests_sha256"], fields["requests_sha256"])
            self.assertEqual(len(data["cases"]), fields["questions"])
            self.assertEqual(set(data["cases"][0]), {"id","doc","lang","question","table","prompt_sha256"})
            self.assertTrue((target / "suite/gold.jsonl").is_file())
            self.assertNotIn(b'"shared_1"', sheet)

    def test_unseen_claim_cannot_reuse_demo_identities_after_a_value_edit(self):
        systems = [dict(demo.systems()[0], exposure="unseen")]
        with TemporaryDirectory() as tmp:
            table = Path(tmp) / "source.csv"
            table.write_bytes(demo.TABLE.replace(b"19.1", b"19.2"))
            target = Path(tmp) / "plan"
            with self.assertRaisesRegex(ValueError, "overlap the supplied demonstration"):
                probe.plan(table, systems, target)
            self.assertFalse(target.exists())

    def test_reject_incomplete_review_before_issuing_an_assignment(self):
        with TemporaryDirectory() as tmp:
            table = Path(tmp) / "source.csv"
            table.write_bytes(demo.TABLE)
            review = Path(tmp) / "empty.json"
            review.write_bytes(encoded(dict(schema=key_review.SCHEMA, requests_sha256=self.study.packet.sha256,
                                            entries=[])))
            target = Path(tmp) / "unapproved"
            with self.assertRaisesRegex(ValueError, "unresolved key review"):
                probe.plan(table, demo.systems(), target, key_review=review)
            self.assertFalse(target.exists())

    def test_insufficient_contrasts_and_unicode_collisions_fail(self):
        for data in (demo.TABLE.split(b"M-44")[0], demo.TABLE.replace(b"kg", b"kg2", 1),
                     demo.TABLE.replace(b"Alder", b"Birch"),
                     demo.TABLE.replace(b"Alder", "Á".encode()).replace(b"Birch", "A\u0301".encode()),
                     demo.TABLE.replace(b"Alder", "„Alder“".encode()),
                     b"id,label,value,unit\nA,a,1.0,kg\nB,b,1.00,kg\nC,c,1,kg\nD,d,1,kg\n"):
            with self.subTest(data=data), self.assertRaises(ValueError), TemporaryDirectory() as work:
                source.build(data, Path(work)/"test")
        with patch.object(source, "MAX_BYTES", 64), TemporaryDirectory() as work, self.assertRaises(ValueError):
            source.build(demo.TABLE, Path(work)/"small")

    def test_missing_duplicate_reversed_controls_or_wrong_roles_fail_closed(self):
        for what in ("missing","duplicate","reverse","expected","other","target","lang"):
            mapping = deepcopy(self.pairs)
            p = mapping[0]
            if what == "missing":
                mapping.pop()
            elif what == "duplicate":
                mapping.append(p)
            elif what == "reverse":
                p["ids"] = dict(zip(source.ARMS, reversed(list(p["ids"].values())), strict=True))
            else:
                p[what] = "incorrect"
            with self.subTest(what=what), self.assertRaises(ValueError):
                source.validate(self.study, mapping)

    def test_normalized_spelling_and_response_order_do_not_create_instability(self):
        summary, records = self.evaluate(self.modified(0, value="+12,4000", unit=" kg "))
        self.assertEqual(summary["by_status"]["answer"]["follows_excluded"], 8)
        self.assertFalse(records[0]["unstable"])
        run = Submission.create(self.study.packet, self.defect.system, list(reversed(list(self.defect.responses.values()))))
        self.assertEqual(self.evaluate(run), self.evaluate(self.defect))

    def test_distinguish_instability_wrong_rows_and_unrelated_numeric_errors(self):
        for changes in (dict(citations=["M-22"]), dict(value="13.7"), dict(unit="mg")):
            data, rows = self.evaluate(self.modified(2, **changes))
            self.assertTrue(rows[0]["lost"] and rows[0]["unstable"])
            self.assertFalse(rows[0]["follows_excluded"])
            self.assertEqual(data["all"]["follows_excluded"], 7)
        data, rows = self.evaluate(self.modified(2, value="12.40"))
        self.assertFalse(rows[0]["lost"])
        self.assertTrue(rows[0]["unstable"])
        self.assertEqual(data["all"]["patterns"]["1110"], 1)

    def test_invalid_and_timed_out_calls_stay_in_denominator(self):
        for changes in (dict(citations=["M-11","M-11"]),dict(outcome="response",output="{" ),
                        dict(outcome="timeout", output=None)):
            data, rows = self.evaluate(self.modified(3, **changes))
            self.assertEqual(data["questions"], 96)
            self.assertTrue(rows[0]["unavailable"] and rows[0]["lost"])
            self.assertFalse(rows[0]["follows_excluded"])
            self.assertIsNone(rows[0]["within_distinct_change"])
            self.assertEqual(data["all"]["within_distinct_change_available"], 23)
            self.assertEqual(probe.gate({"readers":[data]}, require_stable=True), 1)

    def test_reconciles_every_primary_case_not_only_the_aggregate(self):
        primary, cases = score(self.study,[self.defect])
        before, after = [next(r for r in cases if r["request"] == k) for k in self.keys[::2]]
        before["passed"], after["passed"] = after["passed"], before["passed"]
        with self.assertRaisesRegex(ValueError, "control verdict"):
            report.review(self.study, self.pairs, self.defect, primary["runs"][0], cases, 1)

    def test_rules_and_ci_gates_have_different_roles(self):
        first, _ = self.evaluate(self.original)
        second, _ = self.evaluate(self.defect)
        self.assertEqual((first["strict_passed"],second["strict_passed"]), (96,80))
        self.assertEqual((first["all"]["follows_excluded"],second["all"]["follows_excluded"]), (0,8))
        data = {"readers":[first,second]}
        self.assertEqual(probe.gate(data), 0)
        self.assertEqual(probe.gate(data,require_stable=True), 0)
        self.assertEqual(probe.gate(data,fail_on_follow=True), 1)
        self.assertEqual(probe.gate(data,fail_on_loss=True), 1)
        self.assertEqual(probe.gate({"readers":[first]},fail_on_loss=True,fail_on_follow=True), 0)


class RegisteredProbe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = TemporaryDirectory()
        cls.addClassCleanup(cls.work.cleanup)
        cls.root = Path(cls.work.name) / "demo"
        with redirect_stdout(io.StringIO()):
            cls.exit = probe.main(["demo", "--out", str(cls.root), "--fail-on-follow"])
        cls.pin = (cls.root / "PLAN-SHA256.txt").read_text().strip()
        cls.plan = cls.root / "plan"
        cls.table = cls.root / "fictional.csv"
        cls.runs = [cls.root / ("reader-"+str(i)) for i in (1,2)]

    def test_failing_gate_keeps_the_complete_report_and_the_raw_records(self):
        self.assertEqual(self.exit, 1)
        results = self.root / "report"
        data = json.loads((results / "value-check.json").read_bytes())
        self.assertTrue(data["practice"])
        self.assertEqual(data["plan_sha256"],self.pin)
        self.assertEqual(len(read_jsonl(results/"standard/cases.jsonl")),192)
        self.assertEqual(len(read_jsonl(results/"reader-2.jsonl")),24)
        self.assertTrue((results/"standard/review.html").is_file())
        self.assertIn("Scripted", (results/"VALUES.md").read_text(encoding="utf-8"))
        self.assertTrue((self.runs[1]/"responses.jsonl").is_file())

    def test_assignments_are_identical_and_do_not_contain_control_labels(self):
        contents = []
        for i in (1,2):
            assignment = self.plan / "registration" / f"reader-{i}"
            self.assertEqual({p.name for p in assignment.iterdir()}, {"assignment.json","Reader.zip"})
            with ZipFile(assignment/"Reader.zip") as book:
                self.assertEqual(set(book.namelist()), {"Reader/TASK.txt","Reader/packet.json","Reader/requests.jsonl"})
                raw = book.read("Reader/requests.jsonl")
                for name in (b"shared_1",b"distinct_2",b"follows_excluded",b"controls.json",b'"query":'):
                    self.assertNotIn(name,raw)
                contents.append(raw)
        self.assertEqual(*contents)

    def test_changed_source_map_pin_or_method_never_delivers_a_report(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/"bad"
            other=Path(tmp)/"other.csv"
            other.write_bytes(self.table.read_bytes().replace(b"12.5",b"12.7"))
            with self.assertRaises(ValueError):
                probe.score(other,self.plan,self.pin,self.runs,out)
            with self.assertRaises(ValueError):
                probe.score(self.table,self.plan,"1"*64,self.runs,out)
            path=self.plan/probe.MAP
            original=path.read_bytes()
            try:
                path.write_bytes(encoded(list(reversed(json.loads(original))))+b"\n")
                with self.assertRaisesRegex(ValueError,"control assignment"):
                    probe.score(self.table,self.plan,self.pin,self.runs,out)
            finally:
                path.write_bytes(original)
            with patch.dict(report.INTERPRETATION,{"lost":"different criterion"}),self.assertRaises(ValueError):
                probe.score(self.table,self.plan,self.pin,self.runs,out)
            self.assertFalse(out.exists())

    def test_plan_recheck_and_outside_submission_requirement(self):
        actual, record = probe.check(self.table,self.plan,self.pin)
        self.assertEqual(actual["questions"], 96)
        self.assertEqual(record["language_pairs"]["pairs"],48)
        self.assertTrue((self.root / "practice-suite/gold.jsonl").is_file())
        with self.assertRaisesRegex(ValueError,"outside"):
            probe.score(self.table,self.plan,self.pin,[self.plan/"registration/reader-1"],self.root/"invalid")
        with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as exc:
            probe.main(["demo","--out",str(self.root)])
        self.assertEqual(exc.exception.code,2)
