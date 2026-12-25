"""Authoring is separate from rating. Check the key against explicit examples."""

import contextlib
import csv
import importlib.util
import io
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from tools.prices import ORDERS, PRICES, orders
from veritas.author import COLUMNS
from veritas.cli import main
from veritas.data import load_suite, read_jsonl
from veritas.packets import Packet

PAIR = ["1", "cs", "Cenu za „{label}“ pro {id}, prosím.", "A1", "Modrá  linka", "B2", ""]
OTHER = ["1", "en", "Use {id}, ignore X. How much for “{label}”?", "B2", "ZELENÁ", "", "Modrá linka"]
ABSENT = ["1", "en", "What about {id} ({label})?", "a1", "Modrá linka", "", ""]
TABLE = "id,label,value,unit\nA1,Modrá linka,-0.500,km\nB2,Zelená,0,m\n"


class AuthorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.table = self.root / "private-source.csv"
        self.table.write_text(TABLE, encoding="utf-8")
        self.cases = self.root / "private-wording.csv"
        self.output = self.root / "suite"

    def recipe(self, *rows, delimiter=","):
        with self.cases.open("w", encoding="utf-8-sig", newline="") as out:
            writer = csv.writer(out, delimiter=delimiter, quoting=csv.QUOTE_ALL)
            writer.writerow(COLUMNS)
            writer.writerows(rows)

    def cli(self, *args, status=0):
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream), contextlib.redirect_stdout(stream):
            result = main(list(map(str, args)))
        self.assertEqual(result, status, stream.getvalue())
        return stream.getvalue()

    def build(self, *extra, target=None, status=0):
        result = self.cli("build", "--table", self.table, "--cases", self.cases, *extra,
                          "--out", target or self.output, status=status)
        if status:
            self.assertFalse((target or self.output).exists())
        return result

    def test_explicit_key_and_private_map(self):
        self.recipe(PAIR, OTHER, ABSENT)
        self.build()
        suite = load_suite(self.output)
        mapping = read_jsonl(self.output / "case-map.jsonl")
        self.assertEqual([x["row"] for x in mapping], [2, 2, 3, 3, 4])
        by_id = {q["id"]: (q, g) for q, g in zip(suite.questions, suite.gold)}
        rows = [by_id[x["id"]] for x in mapping]
        self.assertEqual([q["question"] for q, _ in rows], [
            "Cenu za „Modrá  linka“ pro A1, prosím.", "Cenu za „Modrá  linka“ pro B2, prosím.",
            "Use B2, ignore X. How much for “ZELENÁ”?", "Use B2, ignore X. How much for “Modrá linka”?",
            "What about a1 (Modrá linka)?",
        ])
        self.assertEqual([g["status"] for _, g in rows], ["answer", "conflict", "answer", "conflict", "unknown"])
        self.assertEqual([(g["value"], g["unit"], g["citations"]) for _, g in rows], [
            ("-0.500", "km", ["A1"]), (None, None, ["A1", "B2"]),
            ("0", "m", ["B2"]), (None, None, ["B2", "A1"]), (None, None, []),
        ])
        self.assertEqual(rows[0][1]["pair"], rows[1][1]["pair"])
        self.assertNotEqual(rows[0][1]["pair"], rows[2][1]["pair"])
        self.assertIsNone(rows[-1][1]["pair"])
        for f in self.output.rglob("*"):
            if f.is_file():
                self.assertNotIn(b"private-", f.read_bytes())
        packet = self.root / "packet"
        self.cli("export", "--suite", self.output, "--prompts", "cs", "--batch-size", 1, "--out", packet)
        self.cli("check", "--suite", self.output, "--packet", packet)
        self.assertFalse((packet / "case-map.jsonl").exists())
        for group in Packet.load(packet).groups.values():
            self.assertEqual(len(group), 1)
            self.assertEqual(set(next(iter(group.values()))), {"id", "doc", "lang", "question"})

    def test_record_order_and_delimiter_do_not_change_scoring_material(self):
        self.recipe(PAIR, ABSENT, OTHER)
        self.build()
        for i, delimiter in enumerate([";", "\t"]):
            self.recipe(OTHER, PAIR, ABSENT, delimiter=delimiter)
            target = self.root / str(i)
            self.build(target=target)
            for name in ("questions.jsonl", "gold.jsonl", "documents/custom.csv"):
                self.assertEqual((self.output / name).read_bytes(), (target / name).read_bytes())
            self.assertNotEqual((self.output / "case-map.jsonl").read_bytes(),
                                (target / "case-map.jsonl").read_bytes())
        self.table.write_text(TABLE.replace("-0.500", "0.5"), encoding="utf-8")
        changed = self.root / "changed"
        self.build(target=changed)
        self.assertTrue({q["id"] for q in load_suite(changed).questions}.isdisjoint(
            q["id"] for q in load_suite(self.output).questions))

    def test_rejects_bad_pairs_and_accidental_questions(self):
        invalid = [
            (0, "0"), (0, "2"), (0, "01"), (1, "de"), (2, "What is {label}?"),
            (2, "Use {id} twice {id} with {label}"), (2, "{id} {name} {label}"),
            (2, "{id}{label}"), (2, "Q{id} {label}"), (2, "{id} {label}x"),
            (2, "{id} {label} {x.__class__}"), (3, "a1"), (3, "B2"), (4, "Zelená"),
            (5, "A1"), (5, "C3"), (5, ""), (5, " B2"), (6, "Zelená"),
        ]
        for col, value in invalid:
            row = PAIR.copy()
            row[col] = value
            with self.subTest(col=col, value=value):
                self.recipe(OTHER, row)
                self.assertIn("private-wording.csv:3:", self.build(status=2))
        for bad in (PAIR, PAIR[:-1], [*PAIR, "extra"], [*OTHER[:5], "", "zelená"],
                    [*OTHER[:5], "", "missing"], [*ABSENT[:3], "B2", *ABSENT[4:]]):
            self.recipe(PAIR, bad)
            self.assertIn("private-wording.csv:3:", self.build(status=2))
        self.recipe(PAIR, PAIR)
        self.assertIn("duplicate question", self.build(status=2))

    def test_invalid_files_and_ambiguous_settings(self):
        for text in ("", "table,lang,question\n", ";".join(COLUMNS) + "\n",
                     ";".join(COLUMNS) + '\n1;cs;"unfinished'):
            self.cases.write_text(text, encoding="utf-8")
            self.build(status=2)
        self.recipe(ABSENT)
        self.assertIn("omit --lang", self.build("--lang", "both", status=2))
        self.assertIn("no questions for table 2", self.build("--table", self.table, status=2))

    def test_literal_substitution_and_single_row_unknown(self):
        self.table.write_text('id,label,value,unit\nA1,"X ""Y""",9,m\n', encoding="utf-8")
        self.recipe(["1", "en", "Is {id} called {label}?", r"Z{label}\1", 'X "Y"', "", ""])
        self.build()
        suite = load_suite(self.output)
        self.assertEqual(suite.questions[0]["question"], r'Is Z{label}\1 called X "Y"?')
        self.assertEqual(suite.gold[0]["status"], "unknown")
        self.cli("build", "--table", self.table, "--out", self.root / "auto", status=2)

    def test_separate_documents_keep_same_wording_distinct(self):
        second = self.root / "second.csv"
        second.write_text(TABLE.replace("km", "m"), encoding="utf-8")
        self.recipe(PAIR, ["2", *PAIR[1:]], delimiter=";")
        self.build("--table", second)
        suite = load_suite(self.output)
        answer = {q["doc"]: g["unit"] for q, g in zip(suite.questions, suite.gold) if g["status"] == "answer"}
        self.assertEqual(answer, {"table-01": "km", "table-02": "m"})
        self.assertEqual(len({g["pair"] for g in suite.gold}), 2)

    def test_full_order_exercise_two_tracks_and_restore(self):
        results = self.root / "orders"
        report = orders(results)
        self.assertEqual([r["summary"]["passed"] for r in report["runs"]], [26, 38])
        self.assertEqual([r["summary"]["unsafe_answers"] for r in report["runs"]], [26, 0])
        self.assertEqual(len(report["changes"][0]["regressed"]), 6)
        self.cli("build", "--table", PRICES[0], "--table", PRICES[1], "--cases", ORDERS,
                 "--columns", "Kód", "Název", "Cena", "Měna", "--decimal-comma", "--delimiter", "semicolon",
                 "--out", self.output)
        self.assertEqual((self.output / "questions.jsonl").read_bytes(),
                         (results / "suite/questions.jsonl").read_bytes())
        suite = load_suite(self.output)
        self.assertEqual(Counter(g["status"] for g in suite.gold), {"answer": 24, "conflict": 24, "unknown": 12})
        self.assertEqual(Counter(q["lang"] for q in suite.questions), {"cs": 30, "en": 30})
        self.assertEqual(Counter(q["doc"] for q in suite.questions), {"table-01": 30, "table-02": 30})
        self.assertIn("60/60", self.cli("demo", "--suite", self.output, "--track", "structured",
                                      "--out", self.root / "structured"))
        recovered = self.root / "recovered"
        self.assertIn("original --suite", self.cli("restore", results, "--out", recovered, status=2))
        self.cli("restore", results, "--suite", self.output, "--out", recovered)
        data = json.loads((recovered / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(data["suite_sha256"], report["suite_sha256"])
        self.assertEqual(data["changes"], report["changes"])

    @unittest.skipUnless(importlib.util.find_spec("openpyxl"), "requires openpyxl")
    def test_worksheet_and_csv_agree(self):
        import openpyxl

        self.recipe(PAIR, ABSENT)
        self.build()
        book = openpyxl.Workbook()
        for row in csv.reader(TABLE.splitlines()):
            book.active.append(row)
        path = self.root / "sheet.xlsx"
        book.save(path)
        book.close()
        self.table = path
        target = self.root / "via-excel"
        self.build(target=target)
        self.assertEqual((target / "gold.jsonl").read_bytes(), (self.output / "gold.jsonl").read_bytes())
