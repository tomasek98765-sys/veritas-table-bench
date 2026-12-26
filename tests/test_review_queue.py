"""Conditional interval proof, conservative name matching, isolation, replay and privacy tests."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import BytesIO, StringIO
import itertools
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools import queue_app as app, queue_example as ambiguity
from veritas.review import excluded_phrases as phrases, queue_rules as rules, review_queue as cli
from veritas.protocol import _request, Requests, digest, encoded
from veritas.study import example_system
from veritas.submission import Submission


def word(text, value):
    return re.search(r"(?<!\w)" + re.escape(value) + r"(?!\w)", text) is not None


def label(text, value):
    """Use literal regex first. For folded-only matches try every plausible whole raw span."""
    if word(text, value):
        return True
    fold = lambda s: " ".join(s.casefold().split())
    wanted = fold(value)
    if wanted not in fold(text):
        return False
    starts = [m.start() for m in re.finditer(r"(?<!\w)(?=\S)", text)]
    ends = [m.start() for m in re.finditer(r"(?<=\S)(?!\w)", text)]
    return any(i < j and fold(text[i:j]) == wanted for i in starts for j in ends)


TABLE = [dict(id="K-17", label="Elm", value="45.40", unit="kg"),
         dict(id="K-23", label="Maple", value="51.30", unit="kg")]
CLAUSE = " Exclude “Maple” (code K-23)."
SECRET = "Private-token-should-never-be-printed"


def reply(req, kind, output=None):
    raw = dict(id=req["id"], status=kind, value=None, unit=None, citations=[])
    if kind == "answer":
        raw.update(value="51,3", unit="kg", citations=["K-23"])
    if kind == "conflict":
        raw.update(citations=["K-17", "K-23"])
    return dict(id=req["id"], prompt_sha256=req["prompt_sha256"], outcome="response",
                output=encoded(raw).decode() if output is None else output)


def sample(items):
    requests, results = [], []
    for text, kind, *raw in items:
        req = _request(dict(doc="fictional", question=text, lang="en"), TABLE)
        requests.append(req)
        results.append(reply(req,kind,*raw))
    packet = Requests.create(requests)
    return packet, Submission.create(packet, dict(example_system("both"), date="2026-12-26"), results)


def read(data):
    return [json.loads(line) for line in data.splitlines()]


class ReviewRules(unittest.TestCase):
    def test_same_visible_inputs_reach_both_endpoints(self):
        record = ambiguity.example()
        self.assertEqual(record["scores"], [1, 3])
        self.assertEqual(record["totals"]["review"], 2)
        self.assertEqual(record["totals"]["groups"]["unknown_to_review"], 2)
        self.assertEqual(len(set(record["references_sha256"])),2)

    def test_all_rows_across_orientations_and_boundaries(self):
        for text, reason in [
                ("XK-17 Elm", "no_table_id"), ("K-17 Elmwood", "no_table_label"),
                ("XK-17 Elmwood", "neither_present"), ("K-17 Maple", "both_possible"),
                ("K-17 (maple)", "both_possible"), ("K-17 X-7 K-23", "no_table_label"),
                ("K-23_ Elm", "no_table_id"), ("K-23 Elm Map", "both_possible")]:
            bucket, why = rules.unknown(text,TABLE)
            self.assertEqual(why,reason,text)
            self.assertEqual(bucket, "unknown_to_review" if why=="both_possible" else "absence")

    def test_unicode_case_expansions_and_exact_id_against_independent_spans(self):
        for code, name, candidate in itertools.product(
                ["7","D-ß","A+B","é"], ["ß","ss","S","İ","Ústí nad Labem","C++","Σ","é"],
                ["SS", "S", "ß", "Straße", "i̇", "úSTÍ   NAD Labem", "C++", "ς", "é", "é"]):
            table = [dict(TABLE[0], id=code, label=name)]
            for text in (f"{candidate} ({code})", f"{candidate} X{code}", f"_{candidate} {code}"):
                bucket, why = rules.unknown(text,table)
                a, b = word(text,code), label(text,name)
                self.assertEqual(bucket == "unknown_to_review", a and b, (text,name,code))
                if not a:
                    self.assertIn(why, ["no_table_id","neither_present"])

    def test_exclusion_only_when_declared_and_clear(self):
        packet, run = sample([
            ("Mass of Ash (K-17)?"+CLAUSE,"unknown"),
            ("Mass of Elm (X-17)?"+CLAUSE,"unknown"),
            ("Mass of Elm (K-17)?"+CLAUSE,"unknown"),
            ("Mass of Ash (X-17)?"+CLAUSE,"answer"),
            ("Mass of Ash (X-18)?"+CLAUSE+CLAUSE,"unknown")])
        profile = phrases.Profile.load()
        pin = phrases.receipt(phrases.plan(packet,profile)[0])
        base, _ = rules.screen(packet,run)
        self.assertEqual(base["totals"]["groups"]["unknown_to_review"],4)
        after, rows = rules.screen(packet,run,profile=profile,pin=pin)
        self.assertEqual(after["totals"]["groups"],
                         dict(finding=0, conditional_finding=1, absence=2,unknown_to_review=2,other_to_review=0))
        self.assertEqual(after["totals"]["absence_reasons"],dict(no_table_id=1,no_table_label=1,neither_present=0))
        uncertain, = [r for r in read(rows) if r["position"]=="ambiguous"]
        self.assertEqual(uncertain["group"],"unknown_to_review")
        for kwargs in ({"profile":profile},{"pin":pin},{"profile":profile,"pin":"0"*64}):
            with self.assertRaises(ValueError):
                rules.screen(packet,run,**kwargs)

    def test_finding_absence_order_and_empty_languages(self):
        packet, run = sample([
            ("Mass of Elm (K-17)?", "unknown"), ("Mass of Elm (K-23)?", "conflict"),
            ("Mass of Ash (X-99)?", "unknown"), ("Mass of Maple (K-23)?", "answer"),
            ("Elm and Maple, K-23?", "unknown"), ("Item K-23?", "abstain"),
            ("X-5?", "unknown", "bad JSON")])
        info, body = rules.screen(packet,run)
        self.assertEqual(info["totals"]["groups"], dict(finding=2, conditional_finding=0, absence=1,
                                                       unknown_to_review=2, other_to_review=2))
        self.assertEqual(info["languages"]["cs"]["review"],0)
        self.assertEqual((info["totals"]["lower"],info["totals"]["upper"]), (1,5))
        self.assertFalse(info["reference_used"] or info["official_score"] or info["assumption_verified"])
        queued = sorted((r for r in read(body) if r["rank"]),key=lambda r:r["rank"])
        self.assertEqual([r["group"] for r in queued], ["unknown_to_review"]*2+["other_to_review"]*2)
        self.assertEqual([r["rank"] for r in queued], [1,2,3,4])
        self.assertEqual(queued,sorted(queued,key=lambda r:(r["decision"]!="unknown",r["request"])))
        self.assertEqual(len(cli.files(info,body)["review.tsv"].splitlines()),5)
        with self.assertRaisesRegex(ValueError,"decision details"):
            cli.files(info,body+b"\n")

    def test_no_review_does_not_imply_all_correct(self):
        packet, run = sample([("Mass of Ash (X17)?", "unknown"), ("Mass of Elm (K-17)?","answer")])
        info, data = rules.screen(packet,run)
        t = info["totals"]
        self.assertEqual((t["lower"],t["upper"],t["review"],t["findings"]),(1,1,0,1))
        self.assertEqual(len(cli.files(info,data)["review.tsv"].splitlines()),1)

    def test_mismatch_and_duplicate_rejected(self):
        packet, run = sample([("Mass of Elm (X-7)?","unknown")])
        item, = run.responses.values()
        with self.assertRaises(ValueError):
            Submission.create(packet,run.system,[item,item])
        other = deepcopy(packet)
        other.records[0]["prompt"] += "."
        with self.assertRaises(ValueError):
            rules.screen(other,run)
        del run.responses[item["id"]]
        with self.assertRaises(ValueError):
            rules.screen(packet,run)


class QueueApp(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.packet, self.run = sample([(SECRET + " Elm (K-17)?", "unknown", "=HYPERLINK(" + SECRET + ")"),
                                        ("Ash (K-17)?"+CLAUSE, "unknown")])
        self.input = self.base / "reader.zip"
        self.packet.write_zip(self.input)
        self.run_dir = self.base / "run"
        self.run_dir.mkdir()
        self.run.write(self.run_dir)
        self.profile = phrases.DEFAULT
        self.basic = ["--packet",str(self.input),"--run",str(self.run_dir)]

    def invoke(self, args, folder, *, ok=True):
        stdout, stderr = StringIO(), StringIO()
        out = self.base / folder
        with redirect_stdout(stdout), redirect_stderr(stderr):
            command = [*args,"--out",str(out)]
            if ok:
                self.assertEqual(cli.main(command),0)
            else:
                with self.assertRaises(SystemExit) as exc:
                    cli.main(command)
                self.assertEqual(exc.exception.code,2)
                self.assertFalse(out.exists())
        self.assertNotIn(SECRET,stdout.getvalue()+stderr.getvalue())
        return out

    def test_no_raw_output_by_default_and_explicit_single_record(self):
        out = self.invoke(["screen",*self.basic],"queue")
        files = {f.name:f.read_bytes() for f in out.iterdir()}
        self.assertEqual(set(files),{"queue.json","decisions.jsonl","review.tsv","findings.tsv","README.md"})
        self.assertFalse(any(SECRET.encode() in x or b"HYPERLINK" in x or b"Elm" in x for x in files.values()))
        uid, = [x["id"] for x in self.packet.records if SECRET in x["prompt"]]
        cmd = ["inspect",*self.basic,"--request",uid,"--queue-sha256"]
        self.invoke(cmd+["0"*64],"mismatch",ok=False)
        dest = self.invoke(cmd+[digest(files["queue.json"])],"single")
        result = json.loads((dest/"private-record.json").read_bytes())
        self.assertIn(SECRET,result["question"]["question"])
        self.assertEqual(result["response"],self.run.responses[uid])
        self.assertEqual(set(result),{"decision","queue_sha256","question","response","rows","schema"})

    def test_profile_and_early_failures_do_not_leave_a_partial_report(self):
        plan = self.invoke(["plan","--packet",str(self.input),"--profile",str(self.profile)],"plan")
        args = ["screen",*self.basic,"--profile",str(self.profile),"--plan-sha256"]
        self.invoke(args+["0"*64],"changed-plan",ok=False)
        folder = self.invoke(args+[digest((plan/"plan.json").read_bytes())],"run-with-plan")
        self.assertEqual(json.loads((folder/"queue.json").read_bytes())["totals"]["review"],0)
        self.invoke(["screen",*self.basic],"run/unsafe",ok=False)
        with (self.run_dir/"responses.jsonl").open("ab") as file:
            file.write(b"\n")
        self.invoke(["screen",*self.basic],"edited",ok=False)
        self.input.write_bytes(b"not a zip")
        self.invoke(["screen",*self.basic],"broken",ok=False)

    def test_no_spreadsheet_formula_in_tsv(self):
        row = dict.fromkeys(cli.COLUMNS,"valid_name")
        for test in ("=9+9"," -9","@abc","+1","-2","x\ty","abc\nx"):
            with self.assertRaises(ValueError):
                cli.tsv([dict(row,request=test)])

    def test_standalone_program_matches_module_under_isolated_python(self):
        data = app.build()
        self.assertEqual(data,app.build())
        with ZipFile(BytesIO(data)) as z:
            self.assertEqual(sorted(z.namelist()),sorted(app.parts()))
            self.assertEqual(len(z.namelist()),24)
            for name in z.namelist():
                self.assertTrue(name=="LICENSE" or name.endswith(".py"))
                self.assertFalse(re.search(r"weights|examples|experiments|fixtures",name))
            self.assertNotIn(b"REFERENCES",z.read("veritas/territories.py"))
        archive = self.base / app.PROGRAM
        archive.write_bytes(data)
        script = self.base / "veritas.py"
        script.write_text("raise ValueError('do not import this')",encoding="utf-8")
        args = ["screen",*self.basic]
        result = subprocess.run([sys.executable,"-IBS",str(archive),*args,"--out","isolated"],cwd=self.base,
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode,0,result.stderr)
        expected = self.invoke(args,"module")
        self.assertEqual({p.name:p.read_bytes() for p in (self.base/"isolated").iterdir()},
                         {p.name:p.read_bytes() for p in expected.iterdir()})


if __name__ == "__main__":
    unittest.main()
