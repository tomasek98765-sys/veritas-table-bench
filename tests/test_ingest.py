"""Local CSV mappings, document scope and compatibility with other commands."""

import contextlib
import io
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from veritas.cli import main
from veritas.data import load_suite, read_jsonl
from veritas.datasets import create_suite
from veritas.ingest import CsvFormat

ROOT = Path(__file__).resolve().parents[1]
JAN = ROOT / "examples/ceny-leden.csv"
FEB = ROOT / "examples/ceny-unor.csv"
MAPPING = ("--columns", "Kód", "Název", "Cena", "Měna", "--delimiter", "semicolon", "--decimal-comma")
CSV = 'Měna;Kód;Název;Cena;Jiné\nKč;001;"Čaj; s medem";-0,500;LEAVE_OUT\nKč;002;Káva;2,00;x\n'
STANDARD = "id,label,value,unit\n001,Čaj; s medem,-0.500,Kč\n002,Káva,2.00,Kč\n"


def contents(folder):
    return {f.relative_to(folder).as_posix(): f.read_bytes() for f in folder.rglob("*") if f.is_file()}


class ImportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.csv = self.root / "private_name.csv"
        self.csv.write_bytes(CSV.encode("utf-8-sig"))
        self.standard = self.root / "canonical.csv"
        self.standard.write_bytes(STANDARD.encode())

    def cli(self, *args, status=0):
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream), contextlib.redirect_stdout(stream):
            result = main(list(map(str, args)))
        self.assertEqual(result, status, stream.getvalue())
        return stream.getvalue()

    def build(self, name, *args, status=0, lang="both"):
        path = self.root / name
        self.cli("build", "--lang", lang, "--out", path, *args, status=status)
        self.assertEqual(path.exists(), status == 0)
        return path

    def test_explicit_header_reorder_decimal_precision_and_unused_columns(self):
        a = self.build("a", "--table", self.csv, *MAPPING)
        b = self.build("b", "--table", self.standard)
        self.assertEqual(contents(a), contents(b))
        self.assertEqual((a / "documents/custom.csv").read_bytes(), STANDARD.encode())
        self.csv.write_bytes(CSV.replace("LEAVE_OUT", '"hidden\nfield"').encode("cp1250"))
        c = self.build("c", "--table", self.csv, *MAPPING, "--encoding", "cp1250")
        self.assertEqual(contents(b), contents(c))
        self.build("bad", "--table", self.csv, *MAPPING, status=2)

    def test_tsv_and_quoted_decimal_comma(self):
        for delimiter, text in (
            ("tab", STANDARD.replace(",", "\t").replace(".", ",")),
            ("comma", STANDARD.replace("-0.500", '"-0,500"').replace("2.00", '"2,00"')),
        ):
            self.csv.write_bytes(text.encode())
            suite = self.build(delimiter, "--table", self.csv, "--delimiter", delimiter, "--decimal-comma")
            self.assertEqual((suite / "documents/custom.csv").read_bytes(), STANDARD.encode())

    def test_no_guessing_duplicate_or_missing_headers_and_bad_rows(self):
        for opts in ((), ("--delimiter", "semicolon", "--decimal-comma"),
                     MAPPING[:-1], (*MAPPING, "--columns", "Kód", "Kód", "Cena", "Měna"),
                     (*MAPPING, "--columns", "Kód", "Název", "CENA", "Měna")):
            with self.subTest(opts=opts):
                self.build("bad", "--table", self.csv, *opts, status=2)
        for old, new in (("Jiné", "Kód"), ("Jiné", "  "), (";x", ""), (";x", ";x;y"),
                         (";-0,500", ";1.234,56"), ("-0,500", "-0.5"), ("-0,500", "1 000,00"),
                         ("-0,500", "-0,5,0"), ("-0,500", "00,25"), ("-0,500", "1E+3"),
                         (";002;", ";001;"), ("Káva", "ČAJ; s medem"), (";x", ';"x')):
            with self.subTest(new=new):
                self.csv.write_bytes(CSV.replace(old, new).encode())
                self.build("bad", "--table", JAN, "--table", self.csv, *MAPPING, status=2)

    def test_scoped_repeated_questions_and_pairs_with_private_source_paths(self):
        suite = load_suite(self.build("suite", "--table", JAN, "--table", FEB, *MAPPING))
        self.assertEqual(list(suite.documents), ["table-01", "table-02"])
        self.assertEqual(len(suite.questions), 72)
        pairs = Counter(g["pair"] for g in suite.gold if g["pair"])
        self.assertEqual(len(pairs), 24)
        self.assertEqual(set(pairs.values()), {2})
        costs = {(q["doc"], q["lang"]): g["value"] for q, g in zip(suite.questions, suite.gold)
                 if q["query"] == {"id": "A12", "label": "Start"}}
        self.assertEqual(costs, {(doc, lang): cost for lang in ("cs", "en")
                                 for doc, cost in (("table-01", "490.00"), ("table-02", "540.00"))})
        for lang in ("cs", "en", "both"):
            path = self.build(lang, "--table", self.csv, "--table", self.csv, *MAPPING, lang=lang)
            loaded = load_suite(path)
            self.assertEqual(len(loaded.questions), 24 if lang == "both" else 12)
            self.assertEqual(len({q["question"] for q in loaded.questions}), len(loaded.questions) // 2)
            packet = self.root / f"{lang}-packet"
            self.cli("export", "--suite", path, "--out", packet)
            self.assertEqual(read_jsonl(packet / "questions.jsonl"), loaded.inputs("text"))
            for payload in [*contents(path).values(), *contents(packet).values()]:
                for secret in (b"private_name", b"LEAVE_OUT", "Jiné".encode()):
                    self.assertNotIn(secret, payload)

    def test_paths_ignored_but_order_and_values_invalidate_old_predictions(self):
        def build(name, a, b):
            return self.build(name, "--table", a, "--table", b, *MAPPING)

        original = build("original", JAN, FEB)
        self.csv.write_bytes(JAN.read_bytes())
        self.assertEqual(contents(original), contents(build("copy", self.csv, FEB)))
        self.csv.write_bytes(JAN.read_bytes().replace(b"490,00", b"490,01"))
        runs = self.root / "answers"
        self.cli("demo", "--suite", original, "--out", runs)
        for stale in (build("reversed", FEB, JAN), build("changed", self.csv, FEB)):
            msg = self.cli("score", "--suite", stale, "--run", f"A={runs}/predictions-1.jsonl",
                           "--out", self.root / "fail", status=2)
            self.assertIn("ID mismatch", msg)
            self.assertFalse((self.root / "fail").exists())

    def test_multi_document_export_check_and_reader_in_both_tracks(self):
        suite = self.build("suite", "--table", JAN, "--table", FEB, *MAPPING)
        for track in ("text", "structured"):
            packet, replies, score = (self.root / (track + d) for d in ("input", "replies", "result"))
            args = ("--suite", suite, "--track", track)
            self.cli("export", *args, "--batch-size", "7", "--out", packet)
            self.cli("check", *args, "--packet", packet, "--batch-size", "7")
            self.cli("read", "--packet", packet, "--out", replies)
            self.cli("score", *args, "--run", f"both={replies}", "--fail-on-errors",
                     "--breakdown", "doc", "--out", score)
            groups = json.loads((score / "breakdown.json").read_bytes())["groups"]
            self.assertEqual([g["runs"][0]["summary"]["passed"] for g in groups], [36, 36])

    def test_api_unsupported_parameters(self):
        for fmt in (CsvFormat(delimiter="auto"), CsvFormat(encoding="auto"), CsvFormat(columns=("x",))):
            with self.assertRaises(ValueError):
                create_suite(self.standard, self.root, csv_format=fmt)
        with self.assertRaises(ValueError):
            create_suite([], self.root)

    def test_mixed_workbook_and_csv_options(self):
        try:
            from openpyxl import Workbook
        except ModuleNotFoundError:
            self.skipTest("requires openpyxl")
        book = Workbook()
        book.active.title = "Data"
        for row in STANDARD.splitlines():
            book.active.append(row.split(","))
        path = self.root / "two.xlsx"
        book.save(path)
        book.close()
        self.build("only_xlsx", "--table", path, *MAPPING, status=2)
        self.build("no_sheet", "--table", path, "--sheet", "Missing", "--table", self.csv, *MAPPING, status=2)
        mixed = self.build("mixed", "--table", path, "--sheet", "Data", "--table", self.csv, *MAPPING)
        both = self.build("both", "--table", self.standard, "--table", self.standard)
        self.assertEqual(contents(mixed), contents(both))
