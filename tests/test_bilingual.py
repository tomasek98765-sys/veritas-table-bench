"""Cross-language generation and disjoint, additive report sections."""

from collections import Counter
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from tools.replay import PANELS, comparison
from veritas.cli import main
from veritas.data import load_suite, read_jsonl, validate_rows
from veritas.report import breakdown

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / "examples/tiny.csv"


class BilingualTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, *args, status=0):
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream), contextlib.redirect_stdout(stream):
            code = main(list(map(str, args)))
        self.assertEqual(code, status, stream.getvalue())
        return stream.getvalue()

    def build(self, lang, name, table=TABLE):
        folder = self.root / name
        self.cli("build", "--table", table, "--lang", lang, "--out", folder)
        return load_suite(folder)

    def test_existing_monolingual_packets_are_stable(self):
        # Frozen question files from 0.3.0.dev1, including case IDs.
        for lang, digest in (
            ("cs", "dfb8ff59f5c245d694da48e6cd10e8acb82eeecb30339de69ea1a0d48262577a"),
            ("en", "ef177f9d215a92aff3f6fcdb50810b0970eb81d7b27dc0ae6aa977350f009020"),
        ):
            packet = self.build(lang, lang).root / "questions.jsonl"
            self.assertEqual(hashlib.sha256(packet.read_bytes()).hexdigest(), digest)

    def test_bilingual_balance_and_unique_pairs(self):
        suite = self.build("both", "new")
        repeated = self.build("both", "copy")
        self.assertEqual(suite.questions, repeated.questions)
        self.assertEqual(suite.gold, repeated.gold)
        self.assertEqual(len({q["id"] for q in suite.questions}), 24)
        counts = Counter((q["lang"], g["status"]) for q, g in zip(suite.questions, suite.gold))
        self.assertEqual(counts, {(lang, status): 4 for lang in ("cs", "en")
                                  for status in ("answer", "conflict", "unknown")})
        pairs = Counter(g["pair"] for g in suite.gold if g["pair"])
        self.assertEqual(len(pairs), 8)
        self.assertEqual(set(pairs.values()), {2})
        for lang in ("cs", "en"):
            mono = self.build(lang, lang)
            self.assertEqual({q["question"] for q in mono.questions},
                             {q["question"] for q in suite.questions if q["lang"] == lang})
        out = self.root / "packet"
        self.cli("export", "--suite", suite.root, "--out", out)
        packet = read_jsonl(out / "questions.jsonl")
        self.assertEqual(packet, suite.inputs("text"))
        self.assertFalse(any("query" in row or "pair" in row for row in packet))

    def test_breakdown_is_additive_on_every_published_suite(self):
        for name in PANELS:
            report = comparison(name)
            for by in ("lang", "doc"):
                split = breakdown(report, by)
                self.assertEqual(split["suite_sha256"], report["suite_sha256"])
                groups = split["groups"]
                self.assertEqual([g[by] for g in groups], sorted({c[by] for c in report["cases"]}))
                for i, original in enumerate(report["runs"]):
                    for key, count in original["summary"].items():
                        self.assertEqual(sum(g["runs"][i]["summary"][key] for g in groups), count)
                for i, delta in enumerate(report["changes"]):
                    for key in ("new_unsafe", "resolved_unsafe", "regressed", "fixed"):
                        self.assertEqual(sum(g["changes"][i][key] for g in groups), len(delta[key]))
                self.assertNotIn(report["cases"][0]["id"], json.dumps(split))
        with self.assertRaises(ValueError):
            breakdown(report, "unknown")

    def test_breakdown_file_and_exit_codes(self):
        suite = self.build("both", "suite")
        demo, score, compare = (self.root / name for name in ("demo", "score", "compare"))
        msg = self.cli("demo", "--suite", suite.root, "--breakdown", "lang", "--out", demo)
        self.assertIn("cs | ID i název | 12/12 exact", msg)
        self.cli("score", "--suite", suite.root, "--run", f"old={demo}/predictions-2.jsonl",
                 "--run", f"new={demo}/predictions-1.jsonl", "--track", "text",
                 "--fail-on-new-unsafe", "--out", score, "--breakdown", "doc", status=1)
        self.cli("compare", demo, score, "--base-run", "ID i název", "--candidate-run", "new",
                 "--suite", suite.root, "--out", compare, "--breakdown", "lang", "--junit",
                 "--fail-on-new-unsafe", status=1)
        doc = json.loads((score / "breakdown.json").read_text(encoding="utf-8"))
        self.assertEqual(doc["groups"][0]["changes"][0]["new_unsafe"], 12)
        lang = json.loads((compare / "breakdown.json").read_text(encoding="utf-8"))
        self.assertEqual([g["changes"][0]["new_unsafe"] for g in lang["groups"]], [6, 6])
        self.assertTrue((compare / "junit.xml").is_file())

    def test_large_bilingual_suite_and_missing_term_collisions(self):
        path = self.root / "inventory.csv"
        path.write_text("id,label,value,unit\nNEUVEDENO0,UNLISTED1,1,kg\n" +
                        "".join(f"R{i},Row {i},-{i}.5,kg\n" for i in range(1, 200)),
                        encoding="utf-8")
        suite = self.build("both", "large", path)
        self.assertEqual(len(suite.questions), 1200)
        self.assertEqual(Counter(q["lang"] for q in suite.questions), {"en": 600, "cs": 600})
        self.assertEqual(len(set(g["id"] for g in suite.gold)), 1200)
        result = self.cli("demo", "--suite", suite.root, "--track", "structured",
                          "--out", self.root / "results")
        self.assertIn("1200/1200", result)

    def test_duplicate_errors_reference_first_offending_row(self):
        rows = [["A", "Čaj   plus", "5", "kg"], ["B", "čaj plus", "7", "kg"]]
        with self.assertRaisesRegex(ValueError, "Data:3: .*label repeats row 2"):
            validate_rows(iter(rows), "Data")
