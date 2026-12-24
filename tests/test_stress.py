"""Audit the published stress files independently of the prompt generator."""

import csv
import json
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

from veritas.data import load_suite
from veritas.scoring import evaluate

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "stress"
CODE = r"\b[A-Z]-[0-9]+\b"
LABEL = {"en": r"“([^”]+)”", "cs": r"„([^“]+)“"}


def read(name):
    lines = (SUITE / name).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


class StressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.questions = read("questions.jsonl")
        cls.gold = {g["id"]: g for g in read("gold.jsonl")}
        cls.docs = {}
        for path in (SUITE / "documents").glob("*.csv"):
            with path.open(encoding="utf-8", newline="") as src:
                cls.docs[path.stem] = {r["id"]: r for r in csv.DictReader(src)}

    def test_exact_rebuild(self):
        def files(root):
            return {p.relative_to(root): p.read_bytes() for p in root.rglob("*")
                    if p.is_file() and p.suffix in (".csv", ".jsonl")}

        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, "-I", ROOT / "tools" / "build_stress.py",
                            "--out", tmp], check=True)
            actual, expected = files(Path(tmp)), files(SUITE)
            self.assertEqual(actual.keys(), expected.keys())
            for name in actual:
                self.assertEqual(actual[name], expected[name], str(name))

    def test_distinct_inputs_and_balance(self):
        self.assertEqual(len(self.docs), 8)
        self.assertEqual({len(rows) for rows in self.docs.values()}, {20})
        self.assertEqual(len(self.questions), 320)
        self.assertEqual(len({q["question"] for q in self.questions}), 320)
        self.assertEqual(len({(q["query"]["id"], q["query"]["label"]) for q in self.questions}), 320)
        self.assertEqual({q["id"] for q in self.questions}, self.gold.keys())
        self.assertEqual(len(self.gold), 320)
        counts = defaultdict(Counter)
        evidence = defaultdict(set)
        for q in self.questions:
            self.assertRegex(q["id"], r"^s-[a-f0-9]{16}$")
            g = self.gold[q["id"]]
            counts[q["doc"], q["lang"]][g["status"]] += 1
            evidence[g["status"]].add((q["doc"], frozenset(g["citations"])))
        for doc in self.docs:
            for lang in ("cs", "en"):
                self.assertEqual(counts[doc, lang], {"answer": 8, "conflict": 8, "unknown": 4})
        for status in ("answer", "conflict"):
            self.assertEqual(len(evidence[status]), 128)

    def test_reconstruct_from_exact_cells_and_score(self):
        # Resolve ID and label separately, without reading gold or using the builder.
        predictions = []
        missing = Counter()
        equal_conflicts = 0
        for q in self.questions:
            rows = self.docs[q["doc"]]
            code, label = q["query"]["id"], q["query"]["label"]
            named = [k for k, row in rows.items() if row["label"] == label]
            self.assertLessEqual(len(named), 1)
            value = unit = None
            if code not in rows or not named:
                self.assertNotEqual(code in rows, bool(named))
                missing[q["doc"], q["lang"], "label" if not named else "id"] += 1
                status, citations = "unknown", []
            elif code in named:
                status, citations = "answer", [code]
                value, unit = rows[code]["value"], rows[code]["unit"]
            else:
                status, citations = "conflict", [code, named[0]]
                cells = {(Decimal(rows[key]["value"]), rows[key]["unit"]) for key in citations}
                equal_conflicts += len(cells) == 1
            predictions.append(dict(id=q["id"], status=status, value=value,
                                    unit=unit, citations=citations))

        self.assertEqual(missing, {(d, lang, field): 2 for d in self.docs
                                   for lang in ("cs", "en") for field in ("id", "label")})
        self.assertGreater(equal_conflicts, 0)
        suite = load_suite(SUITE)
        self.assertTrue(all("query" not in q for q in suite.inputs("text")))
        self.assertEqual(suite.inputs("structured"), self.questions)
        result = evaluate(suite.gold, predictions)["summary"]
        self.assertEqual((result["passed"], result["pairs_passed"]), (320, 128))
        for p in predictions:
            g = self.gold[p["id"]]
            # Scoring allows decimal equivalents. Frozen gold also preserves scale.
            self.assertEqual(p["value"], g["value"])
            self.assertEqual(p["unit"], g["unit"])

    def test_exact_pair_edits(self):
        pairs = defaultdict(list)
        for q in self.questions:
            g = self.gold[q["id"]]
            if g["status"] == "unknown":
                self.assertIsNone(g["pair"])
            else:
                self.assertRegex(g["pair"], r"^p-[0-9a-f]{16}$")
                pairs[g["pair"]].append(q)
        self.assertEqual(len(pairs), 128)
        changes = Counter()
        for members in pairs.values():
            a, b = members
            self.assertEqual((a["doc"], a["lang"]), (b["doc"], b["lang"]))
            self.assertEqual({self.gold[q["id"]]["status"] for q in members}, {"answer", "conflict"})
            changed = [key for key in ("id", "label") if a["query"][key] != b["query"][key]]
            self.assertEqual(len(changed), 1)
            key = changed[0]
            changes[a["doc"], a["lang"], key] += 1
            pattern, group = (CODE, 0) if key == "id" else (LABEL[a["lang"]], 1)
            mentions = [m for m in re.finditer(pattern, a["question"])
                        if m.group(group) == a["query"][key]]
            self.assertEqual(len(mentions), 1)
            start, end = mentions[0].span(group)
            self.assertEqual(a["question"][:start] + b["query"][key] + a["question"][end:],
                             b["question"])
        self.assertEqual(changes, {(d, lang, field): 4 for d in self.docs
                                   for lang in ("cs", "en") for field in ("id", "label")})

    def test_literal_targets_and_excluded_data(self):
        order = Counter()
        contexts = set()
        prefixes = 0
        for q in self.questions:
            text, lang, target = q["question"], q["lang"], q["query"]
            rows = self.docs[q["doc"]]
            names = {r["label"]: key for key, r in rows.items()}
            prefixes += any(name != target["label"] and name.startswith(target["label"]) for name in names)
            codes = re.findall(CODE, text)
            labels = re.findall(LABEL[lang], text)
            self.assertEqual(codes.count(target["id"]), 1)
            self.assertEqual(labels.count(target["label"]), 1)
            code_pos = next(m.start() for m in re.finditer(CODE, text) if m[0] == target["id"])
            name_pos = next(m.start() for m in re.finditer(LABEL[lang], text) if m[1] == target["label"])
            order[lang, name_pos < code_pos] += 1

            codes.remove(target["id"])
            labels.remove(target["label"])
            stripped = re.sub(CODE + "|" + LABEL[lang], "", text)
            readings = re.findall(r"-?\d+(?:\.\d+)? [a-zA-Zµ°]+", stripped)
            contexts.add((len(codes), len(labels), len(readings)))
            if codes or labels:
                extras = set(codes) | {names[name] for name in labels}
                self.assertEqual(len(extras), 1)
                row = rows[extras.pop()]
                self.assertNotEqual(row["id"], target["id"])
                self.assertNotEqual(row["label"], target["label"])
                if readings:
                    self.assertEqual(readings, [f"{row['value']} {row['unit']}"])
        self.assertEqual(order, {(lang, first): 80 for lang in ("cs", "en") for first in (True, False)})
        self.assertGreater(prefixes, 0)
        self.assertEqual(contexts, {(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0),
                                    (1, 0, 1), (0, 1, 1), (1, 1, 1)})


if __name__ == "__main__":
    unittest.main()
