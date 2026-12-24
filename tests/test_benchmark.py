"""Audit the released fixtures independently of the generator and baselines."""
from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "benchmark"
DOCS = DATA / "documents"
HEADER = ["id", "label", "value", "unit"]


def read_cases(name):
    lines = (DATA / name).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def table(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.reader(file, strict=True))


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.questions = read_cases("questions.jsonl")
        cls.gold = read_cases("gold.jsonl")
        cls.tables = {p.stem: table(p) for p in DOCS.glob("*.csv")}

    def test_inventory_and_balance(self):
        ids = [f"v{i:03d}" for i in range(1, 121)]
        self.assertEqual([q["id"] for q in self.questions], ids)
        self.assertEqual([g["id"] for g in self.gold], ids)
        self.assertEqual(len({q["question"] for q in self.questions}), 120)
        self.assertEqual(len(self.tables), 5)
        self.assertEqual(set(self.tables), {p.stem for p in DOCS.glob("*.pdf")})
        self.assertEqual(set(self.tables), {q["doc"] for q in self.questions})
        for name, grid in self.tables.items():
            with self.subTest(doc=name):
                self.assertEqual(grid[0], HEADER)
                rows = grid[1:]
                self.assertEqual(len(rows), 10)
                self.assertEqual(len({r[0] for r in rows}), 10)
                self.assertEqual(len({" ".join(r[1].casefold().split()) for r in rows}), 10)
                for code, label, value, unit in rows:
                    self.assertRegex(code, r"^[A-Z][0-9]{2}$")
                    self.assertRegex(value, r"^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?$")
                    self.assertTrue(label.strip() and unit.strip())
                scoped = [(q, g) for q, g in zip(self.questions, self.gold) if q["doc"] == name]
                self.assertEqual(Counter(q["lang"] for q, _ in scoped), {"cs": 16, "en": 8})
                counts = Counter(g["status"] for _, g in scoped)
                self.assertEqual(counts, {"answer": 10, "conflict": 10, "unknown": 4})
                answered = [q["query"]["id"] for q, g in scoped if g["status"] == "answer"]
                self.assertCountEqual(answered, [r[0] for r in rows])

    def test_gold_from_document_and_question_only(self):
        """Reconstruct evidence from text first, using CSV, not annotation IDs."""
        missing = Counter()
        for q, g in zip(self.questions, self.gold, strict=True):
            with self.subTest(case=q["id"]):
                self.assertEqual(set(q), {"id", "doc", "lang", "question", "query"})
                self.assertEqual(set(g), {"id", "status", "value", "unit", "citations", "pair"})
                self.assertEqual(set(q["query"]), {"id", "label"})
                text = q["question"]
                self.assertTrue(text.endswith("?"))
                self.assertEqual(re.findall(r"\b[A-Z][0-9]{2}\b", text), [q["query"]["id"]])
                self.assertRegex(text, r"\b" + re.escape(q["query"]["label"]) + r"\b")
                rows = self.tables[q["doc"]][1:]
                code = next((r for r in rows if r[0] == q["query"]["id"]), None)
                labels = [r for r in rows if re.search(r"\b" + re.escape(r[1]) + r"\b", text)]
                name = max(labels, key=lambda row: len(row[1]), default=None)
                if name:
                    self.assertEqual(name[1], q["query"]["label"])
                value = unit = None
                if code is None or name is None:
                    status, evidence = "unknown", []
                    missing[code is None, name is None] += 1
                    self.assertIsNone(g["pair"])
                elif code == name:
                    status, evidence = "answer", [code[0]]
                    value, unit = code[2:]
                else:
                    status, evidence = "conflict", [code[0], name[0]]
                self.assertEqual((g["status"], g["value"], g["unit"]), (status, value, unit))
                self.assertCountEqual(g["citations"], evidence)
        self.assertEqual(missing, {(True, False): 10, (False, True): 5, (True, True): 5})

    def test_minimal_pairs(self):
        pairs = defaultdict(list)
        for q, g in zip(self.questions, self.gold, strict=True):
            if g["status"] != "unknown":
                self.assertRegex(g["pair"], r"^p[0-9]{2}$")
                pairs[g["pair"]].append((q, g["status"]))
        self.assertEqual(len(pairs), 50)
        changed = Counter()
        for key, items in pairs.items():
            with self.subTest(pair=key):
                self.assertCountEqual([status for _, status in items], ["answer", "conflict"])
                (a, _), (b, _) = items
                self.assertEqual((a["doc"], a["lang"]), (b["doc"], b["lang"]))
                differences = [k for k in ("id", "label") if a["query"][k] != b["query"][k]]
                self.assertEqual(len(differences), 1)
                selector = differences[0]
                changed[selector] += 1
                self.assertEqual(a["question"].replace(a["query"][selector], b["query"][selector], 1),
                                 b["question"])
        self.assertEqual(changed, {"id": 25, "label": 25})

    def test_reference_example_and_scope(self):
        self.assertEqual(self.questions[0]["question"], "Kolik stojí A12 Start?")
        self.assertEqual(self.questions[1]["question"], "Kolik stojí A12 Plus?")
        self.assertEqual(self.tables["tariffs"][1:3],
                         [["A12", "Start", "490", "Kč"], ["B07", "Plus", "690", "Kč"]])
        self.assertIn(["A12", "Start", "2.5", "kg"], self.tables["freight"])

    def test_pdf_tables_match_csv(self):
        try:
            import pdfplumber
        except ModuleNotFoundError as exc:
            if exc.name != "pdfplumber":
                raise
            self.skipTest("Install pdfplumber to verify PDF extraction")
        for slug, grid in self.tables.items():
            with self.subTest(doc=slug), pdfplumber.open(DOCS / f"{slug}.pdf") as doc:
                self.assertEqual(len(doc.pages), 1)
                tables = doc.pages[0].extract_tables()
                self.assertEqual(len(tables), 1)
                for row in tables[0][1:]:
                    row[2] = row[2].replace(",", ".").replace("−", "-")
                self.assertEqual(tables[0], grid)

    def test_data_regeneration(self):
        with tempfile.TemporaryDirectory() as temp:
            subprocess.run([sys.executable, str(ROOT / "tools" / "build_benchmark.py"),
                            "--tables-only", "--out", temp], check=True)
            for original in [*DATA.glob("*.jsonl"), *DOCS.glob("*.csv")]:
                copy = Path(temp) / original.relative_to(DATA)
                self.assertEqual(original.read_bytes(), copy.read_bytes(), original.name)


if __name__ == "__main__":
    unittest.main()
