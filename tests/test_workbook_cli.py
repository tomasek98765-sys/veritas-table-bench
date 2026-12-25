"""Check workbook imports through the public build, check, demo and export commands."""
import contextlib
from datetime import date
import io
import json
from pathlib import Path
import tempfile
import unittest

from veritas.cli import main
from veritas.data import load_suite, read_jsonl

try:
    from openpyxl import Workbook
except ModuleNotFoundError:
    Workbook = None


CSV = 'id,label,value,unit\n001,"Čaj, zelený",-2.5,Kč\nR2,Káva,7.00,Kč\n'


def workbook():
    book = Workbook()
    sheet = book.active
    sheet.title = "Data"
    sheet.append(["id", "label", "value", "unit"])
    sheet.append(["001", "Čaj, zelený", -2.5, "Kč"])
    sheet.append(["R2", "Káva", "7.00", "Kč"])
    return book


class WorkbookCLITests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.csv = self.root / "table.csv"
        self.csv.write_bytes(CSV.encode("utf-8"))
        self.xlsx = self.root / "sešit.xlsx"

    def cli(self, *args, status=0):
        output = io.StringIO()
        with contextlib.redirect_stderr(output), contextlib.redirect_stdout(output):
            result = main(list(map(str, args)))
        self.assertEqual(result, status, output.getvalue())
        return output.getvalue()

    def rejected(self, table, *args):
        target = self.root / "bad"
        message = self.cli("build", "--table", table, "--out", target, *args, status=2)
        self.assertFalse(target.exists())
        self.assertIn("veritas:", message)

    def test_csv_rejects_sheet_option(self):
        self.rejected(self.csv, "--sheet", "Data")

    @unittest.skipUnless(Workbook, "requires openpyxl")
    def test_paired_workbook_is_portable_and_identical_to_csv(self):
        workbook().save(self.xlsx)
        for table, folder in ((self.xlsx, "sheet"), (self.csv, "csv")):
            target = self.root / folder
            self.cli("build", "--table", table, "--lang", "paired", "--out", target)
            text = self.cli("check", "--suite", target, "--require-full-pairing")
            self.assertIn("6 matched queries (answer 2, conflict 2, unknown 2)", text)
        for name in ("questions.jsonl", "gold.jsonl", "documents/custom.csv"):
            self.assertEqual((self.root / "sheet" / name).read_bytes(), (self.root / "csv" / name).read_bytes())

    @unittest.skipUnless(Workbook, "requires openpyxl")
    def test_single_sheet_matches_csv_through_demo(self):
        workbook().save(self.xlsx)
        csv_suite, xlsx_suite = self.root / "csv", self.root / "xlsx"
        for table, target in ((self.csv, csv_suite), (self.xlsx, xlsx_suite)):
            self.cli("build", "--table", table, "--lang", "cs", "--out", target)
        self.xlsx.unlink()  # All subsequent commands must work from the suite alone.
        for path in ("documents/custom.csv", "questions.jsonl", "gold.jsonl"):
            self.assertEqual((csv_suite / path).read_bytes(), (xlsx_suite / path).read_bytes(), path)
        self.assertIn("6 cases", self.cli("check", "--suite", xlsx_suite))
        demo = self.root / "demo"
        self.cli("demo", "--suite", xlsx_suite, "--out", demo)
        report = json.loads((demo / "report.json").read_text(encoding="utf-8"))
        self.assertTrue(report["demo"])
        self.assertEqual(report["runs"][1]["summary"]["passed"], 6)
        self.assertEqual([q["id"] for q in report["cases"]],
                         [q["id"] for q in load_suite(csv_suite).questions])
        self.assertEqual({q["lang"] for q in report["cases"]}, {"cs"})

    @unittest.skipUnless(Workbook, "requires openpyxl")
    def test_multiple_sheets_require_exact_selection_and_export_only_selected_data(self):
        book = workbook()
        private = book.create_sheet("Private", 0)
        private.append(["id", "label", "value", "unit"])
        private.append(["A1", "PRIVATE_ROW", 100, "kg"])
        private.append(["A2", "Another", 200, "kg"])
        book.active = private
        book.save(self.xlsx)
        self.rejected(self.xlsx)
        self.rejected(self.xlsx, "--sheet", "data")
        suite, packet = self.root / "suite", self.root / "packet"
        self.cli("build", "--table", self.xlsx, "--sheet", "Data", "--lang", "cs", "--out", suite)
        self.cli("export", "--suite", suite, "--out", packet)
        files = {f.relative_to(packet).as_posix(): f.read_bytes()
                 for f in packet.rglob("*") if f.is_file()}
        self.assertEqual(set(files), {"TASK.txt", "questions.jsonl", "documents/custom.csv"})
        self.assertEqual(files["documents/custom.csv"], self.csv.read_bytes())
        self.assertEqual(read_jsonl(packet / "questions.jsonl"), load_suite(suite).inputs("text"))
        for content in files.values():
            self.assertNotIn(b"PRIVATE_ROW", content)
        private.sheet_state = "hidden"
        book.active = book["Data"]
        book.save(self.xlsx)
        self.rejected(self.xlsx, "--sheet", "Private")

    @unittest.skipUnless(Workbook, "requires openpyxl")
    def test_invalid_workbook_leaves_no_partial_suite(self):
        for cell, value in (("A1", "ID"), ("A2", 1), ("C2", "=1+2"),
                            ("C2", date(2026, 1, 1)), ("E3", "extra")):
            with self.subTest(cell=cell, value=value):
                book = workbook()
                book.active[cell] = value
                book.save(self.xlsx)
                self.rejected(self.xlsx)
        book = workbook()
        book.active.append(["R3", "Voda", 3, "Kč"])
        book.active.row_dimensions[4].hidden = True
        book.save(self.xlsx)
        self.rejected(self.xlsx)
