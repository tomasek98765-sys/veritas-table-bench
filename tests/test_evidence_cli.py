"""Exercise the actual files produced and consumed by the alternative evidence CLI."""
from contextlib import redirect_stdout, redirect_stderr
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from veritas.evidence import main, jsonl
from veritas.evidence_examples import price
from veritas.protocol import digest


class EvidenceCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.demo = self.root / "example"

    def run_cli(self, status, *argv):
        stream = StringIO()
        with redirect_stdout(stream), redirect_stderr(stream):
            ret = main(list(map(str, argv)))
        self.assertEqual(ret, status, stream.getvalue())
        return stream.getvalue()

    def check_export(self, folder):
        names = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()} - {"SHA256SUMS"}
        expected = {p: sha256((folder / p).read_bytes()).hexdigest() for p in names}
        lines = (folder / "SHA256SUMS").read_text().splitlines()
        self.assertEqual(len(lines), len(names))
        self.assertEqual({name: h for h, name in (line.split("  ", 1) for line in lines)}, expected)

    def test_isolated_reader_packet_and_exact_pins(self):
        self.run_cli(0, "demo", "--lang", "cs", "--out", self.demo)
        self.check_export(self.demo)
        reader = self.demo / "reader"
        self.assertEqual({p.name for p in reader.iterdir()}, {"TASK.txt", "requests.jsonl", "CREDIT.txt"})
        qs = list(map(json.loads, (reader / "requests.jsonl").read_bytes().splitlines()))
        self.assertEqual(len(qs), 22)
        for q in qs:
            self.assertEqual(set(q), {"id", "rows", "query", "exclude", "op", "question"})
        self.assertIn("Necituj B", qs[1]["question"])
        path = self.demo / "cases.jsonl"
        work = self.demo / "review/worked.jsonl"
        stable = digest(path.read_bytes())
        out = self.root / "report"
        args = ("score", "--cases", path, "--expect-cases-sha256", stable, "--predictions", work)
        first = self.run_cli(0, *args, "--out", out)
        self.assertIn("passed=22", first)
        self.check_export(out)
        self.run_cli(2, *args, "--out", out)
        self.check_export(out)
        path.write_bytes(path.read_bytes().replace(b"Wed", b"Tue", 1))
        self.assertIn("different questions", self.run_cli(2, *args, "--out", self.root / "changed"))
        self.assertFalse((self.root / "changed").exists())

    def test_reorder_predictions_invalid_and_bad_answer_remain_in_denominator(self):
        self.run_cli(0, "demo", "--out", self.demo)
        rows = list(map(json.loads, (self.demo / "review/worked.jsonl").read_bytes().splitlines()))
        rows[0]["citations"] = ["B", "B"]
        rows[1]["citations"] = ["B"]
        rows[2]["unit"] = "USD"
        predicted = self.root / "my.jsonl"
        predicted.write_bytes(jsonl(reversed(rows)))
        out = self.root / "out"
        self.run_cli(1, "score", "--cases", self.demo / "cases.jsonl", "--predictions", predicted, "--out", out)
        payload = json.loads((out / "report.json").read_bytes())
        self.assertEqual(payload["summary"]["total"], 22)
        self.assertEqual(payload["summary"]["invalid"], 1)
        self.assertEqual(payload["summary"]["passed"], 19)
        self.assertEqual(payload["summary"]["answer_correct"], 20)
        a, b, c = payload["results"][:3]
        self.assertEqual(a["errors"], ["invalid_prediction"])
        self.assertIn("duplicate", a["problem"])
        self.assertTrue(b["answer_correct"])
        self.assertIn("excluded_citation", b["errors"])
        self.assertTrue(c["evidence_exact"])
        self.assertFalse(c["joint"])
        self.check_export(out)

    def test_unsolvable_questions_block_the_whole_packet_and_cannot_be_scored(self):
        src = self.root / "custom.jsonl"
        src.write_bytes(jsonl([price(), price("r", "R"), price("s", day="Tue", exclude=["A"])]))
        self.run_cli(2, "prepare", "--cases", src, "--out", self.demo)
        self.check_export(self.demo)
        self.assertFalse((self.demo / "reader").exists())
        self.assertEqual(json.loads((self.demo / "inventory.json").read_bytes())["blocked"], ["r", "s"])
        pin = self.root / "invalid.jsonl"
        pin.write_bytes(jsonl([{"id": uid} for uid in ("r", "s", "p01")]))
        out = self.root / "out"
        notice = self.run_cli(2, "score", "--cases", src, "--predictions", pin, "--out", out)
        self.assertIn("no_rule", notice)
        self.assertFalse(out.exists())

    def test_damaged_json_and_ambiguous_mappings_never_publish_a_partial_score(self):
        tasks, raw = self.root / "t", self.root / "p"
        tasks.write_bytes(jsonl([price()]))
        answer = jsonl([dict(id="p01", status="answer", value="10", unit="JPY", citations=["B"])])
        for record in (b"", b"\xff", b'{"id":"p01","id":"p01"}', b'{"id":"p01","nested":{"x":1,"x":1}}',
                       b'{"id":"p01","x":NaN}', b"{}", b'{"id":"p02"}', answer + answer, answer + b"\n"):
            raw.write_bytes(record)
            self.run_cli(2, "score", "--cases", tasks, "--predictions", raw, "--out", self.demo)
            self.assertFalse(self.demo.exists())
        raw.write_bytes(b"\xef\xbb\xbf" + answer.replace(b"\n", b"\r\n"))
        self.run_cli(0, "score", "--cases", tasks, "--predictions", raw, "--out", self.demo)

    def test_guides_contain_a_working_question_and_one_conditional_reply(self):
        docs = Path(__file__).resolve().parents[1] / "docs"
        for code, name in (("cs", "evidence.cs.md"), ("en", "evidence.md")):
            text = (docs / name).read_text(encoding="utf-8")
            task, reply = [json.loads(part.split("\n~~~", 1)[0]) for part in text.split("~~~json\n")[1:]]
            self.assertEqual(reply["citations"], ["B"])
            given = self.root / (code + ".jsonl")
            given.write_bytes(jsonl([reply]))
            for denied in (False, True):
                uid = code + ("-denied" if denied else "-permitted")
                with self.subTest(uid=uid):
                    source, packet, output = (self.root / (uid + tail) for tail in (".jsonl", "-input", "-output"))
                    source.write_bytes(jsonl([dict(task, exclude=["B"]) if denied else task]))
                    self.run_cli(0, "prepare", "--cases", source, "--lang", code, "--out", packet)
                    self.check_export(packet)
                    self.run_cli(int(denied), "score", "--cases", packet / "cases.jsonl", "--predictions",
                                 given, "--out", output)
                    self.check_export(output)
                    row = json.loads((output / "results.jsonl").read_bytes())
                    self.assertTrue(row["answer_correct"])
                    self.assertEqual(row["passed"], not denied)
                    self.assertEqual(row["excluded"], ["B"] if denied else [])

    def test_prepared_custom_table_round_trips_without_overwriting(self):
        path = self.root / "questions.jsonl"
        single = price("sample", "Q", "Mon")
        single["rows"][2]["value"] = "12.5"
        path.write_bytes(jsonl([single]))
        self.run_cli(0, "prepare", "--cases", path, "--out", self.demo)
        key = json.loads((self.demo / "review/keys.jsonl").read_bytes())
        self.assertEqual(key["alternatives"], [dict(citations=["C"], value="12.5", unit="JPY")])
        self.assertFalse((self.demo / "review/worked.jsonl").exists())
        self.run_cli(2, "demo", "--out", self.demo)
        self.check_export(self.demo)
