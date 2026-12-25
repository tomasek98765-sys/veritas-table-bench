"""Coverage of comparable CS and EN queries, including genuinely absent selectors."""

from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree

from tests.test_restore import NODE, corrupted_stats, read_in_browser
from tools.recovery_demo import generate
from veritas.cli import main
from veritas.data import load_suite, read_jsonl, write_jsonl
from veritas.languages import alignment, coverage

TABLE = Path(__file__).resolve().parents[1] / "examples/tiny.csv"


class PairedTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, *args, status=0):
        stream = io.StringIO()
        with redirect_stdout(stream), redirect_stderr(stream):
            result = main(list(map(str, args)))
        self.assertEqual(result, status, stream.getvalue())
        return stream.getvalue()

    def build(self, lang="paired", tables=(TABLE,)):
        target = self.root / lang
        self.cli("build", *(arg for path in tables for arg in ("--table", path)),
                 "--lang", lang, "--out", target)
        return load_suite(target)

    def test_no_changes_to_existing_bilingual_files(self):
        suite = self.build("both")
        for filename, digest in (
            ("questions.jsonl", "33bafcd6d4df613d782105546e1d73df61ba31b2b6d5935f6d6aa460418dc442"),
            ("gold.jsonl", "af2c330ea16e629769bb2f4c2f65d9d37327794e9842674d521cd694e223b661"),
        ):
            self.assertEqual(hashlib.sha256((suite.root / filename).read_bytes()).hexdigest(), digest)
        self.assertNotIn("CS/EN", self.cli("check", "--suite", suite.root))
        review = self.cli("check", "--suite", suite.root, "--languages")
        self.assertIn("8 matched queries (answer 4, conflict 4, unknown 0), 8 unmatched cases", review)

    def test_every_pair_has_identical_queries_and_reference_outcomes_in_each_document(self):
        other = self.root / "second.csv"
        other.write_text("id,label,value,unit\nQX0,qxx1,1,m\nqxxx2,Dva,2,m\nA12,Start,3,m\n",
                         encoding="utf-8")
        suite = self.build(tables=(TABLE, other))
        index = alignment(suite.questions)
        self.assertEqual((index["unmatched_cases"], index["ambiguous_cases"]), (0, 0))
        decisions = Counter()
        absent = set()
        for left, right in index["pairs"]:
            cs, en = suite.questions[left], suite.questions[right]
            self.assertEqual((cs["lang"], en["lang"]), ("cs", "en"))
            self.assertEqual((cs["doc"], cs["query"]), (en["doc"], en["query"]))
            for field in ("status", "value", "unit", "citations"):
                self.assertEqual(suite.gold[left][field], suite.gold[right][field])
            status = suite.gold[left]["status"]
            decisions[status] += 1
            if status == "unknown" and cs["doc"] == "table-02":
                absent.update(v for v in cs["query"].values() if v.startswith("QXXXX"))
        self.assertEqual(absent, {"QXXXX0", "QXXXX1", "QXXXX2"})
        self.assertEqual(decisions, {"answer": 7, "conflict": 7, "unknown": 7})
        self.assertEqual(len({q["id"] for q in suite.questions}), 42)

    def test_check_verifies_the_actual_packet_and_exposes_no_gold_to_the_reader(self):
        suite = self.build()
        expected = "12 matched queries (answer 4, conflict 4, unknown 4), 0 unmatched cases"
        self.assertIn(expected, self.cli("check", "--suite", suite.root, "--require-full-pairing"))
        for track in ("text", "structured"):
            packet = self.root / track
            args = ["--suite", suite.root, "--track", track, "--batch-size", 7]
            self.cli("export", *args, "--out", packet)
            check = ["check", *args, "--packet", packet, "--require-full-pairing"]
            self.assertIn(expected, self.cli(*check))
            batch = packet / "batches" / "batch-00001.jsonl"
            rows = read_jsonl(batch)
            self.assertEqual(rows, suite.inputs(track)[:7])
            self.assertFalse({"gold", "status", "pair", "citations"} & rows[0].keys())
            self.assertEqual("query" in rows[0], track == "structured")
            rows[0]["question"] += "?"
            write_jsonl(batch, rows)
            self.assertNotIn("matched queries", self.cli(*check, status=2))

    def test_no_pairs_duplicate_or_missing_counterparts_do_not_pass(self):
        suite = self.build()
        with self.assertRaisesRegex(ValueError, "0 pairs"):
            coverage([], [], require_all=True)
        with self.assertRaisesRegex(ValueError, "3 ambiguous cases"):
            coverage(suite.questions + [suite.questions[0]], suite.gold + [suite.gold[0]],
                     require_all=True)
        self.assertEqual(self.cli("check", "--suite", "all", "--languages").count("CS/EN:"), 4)
        for lang, expect in (("both", "8 unmatched"), ("en", "0 pairs")):
            partial = self.build(lang)
            out = self.root / f"demo-{lang}"
            self.cli("demo", "--suite", partial.root, "--out", out)
            for index, args in enumerate((
                ("check", "--suite", partial.root),
                ("demo", "--suite", partial.root),
                ("score", "--suite", partial.root, "--run", f"old={out}/predictions-2.jsonl"),
                ("compare", out, out, "--suite", partial.root,
                 "--base-run", "ID i název", "--candidate-run", "ID i název"),
                ("restore", out),
            )):
                with self.subTest(lang=lang, command=args[0]):
                    target = self.root / f"invalid-{index}"
                    extra = ["--out", target] if index else []
                    failure = self.cli(*args, "--require-full-pairing", *extra, status=2)
                    self.assertIn(expect, failure)
                    self.assertFalse(target.exists())

    def test_new_failure_on_missing_selector_is_visible_in_anonymous_ci(self):
        suite = self.build()
        demo, score, compare = (self.root / name for name in ("demo", "score", "compare"))
        self.cli("demo", "--suite", suite.root, "--out", demo, "--require-full-pairing")
        complete = demo / "predictions-2.jsonl"
        answers = read_jsonl(complete)
        case = next(q for q, g in zip(suite.questions, suite.gold)
                    if q["lang"] == "cs" and g["status"] == "unknown")
        next(a for a in answers if a["id"] == case["id"]).update(
            status="answer", value="490", unit="Kč", citations=["A12"])
        candidate = self.root / "candidate.jsonl"
        write_jsonl(candidate, answers)
        gates = ["--require-full-pairing", "--fail-on-new-language-difference", "--junit"]
        self.cli("score", "--suite", suite.root, "--track", "text", "--run", f"first={complete}",
                 "--run", f"secret-name={candidate}", "--out", score, *gates, status=1)
        text = self.cli("compare", demo, score, "--suite", suite.root, "--base-run", "ID i název",
                        "--candidate-run", "secret-name", "--summary-only", "--out", compare, *gates, status=1)
        for path in (score, compare):
            result = json.loads((path / "languages.json").read_bytes())
            self.assertEqual(result["aligned"], 12)
            self.assertEqual(result["changes"][0]["new_differences"], 1)
            self.assertEqual(result["runs"][1]["unsafe_only_cs"], 1)
            root = ElementTree.parse(path / "junit.xml").getroot()
            self.assertEqual((root.get("tests"), root.get("failures")), ("12", "1"))
        text += "".join(file.read_text(encoding="utf-8") for file in compare.iterdir())
        for secret in ("secret-name", case["id"], "A12", "Kč", suite.questions[0]["question"]):
            self.assertNotIn(secret, text)

    def test_repeated_interruption_retains_all_language_results(self):
        for paired in (True, False):
            info = generate(self.root / str(paired), lines=1, batch_size=17, paired=paired)
            self.assertEqual(info["received"], [82, 101, 120])
            self.assertEqual(info["identical_batches"], 8)
            self.assertEqual(info["identical_score_files"], 6 if paired else 5)
            self.assertEqual(info.get("paired_queries"), 60 if paired else None)

    def paired_archive(self):
        suite = self.build()
        out = self.root / "demo"
        self.cli("demo", "--suite", suite.root, "--out", out)
        report = json.loads((out / "report.json").read_bytes())
        wrong = deepcopy(report)
        wrong["cases"][0]["id"] = "x" + wrong["cases"][0]["id"][1:]
        return report, [corrupted_stats(report), wrong, dict(report, suite_sha256="0" * 64)]

    def assert_recomputed(self, restored, report):
        for field in ("suite_sha256", "cases", "documents", "changes", "source", "track"):
            self.assertEqual(restored[field], report[field])
        # Only the original demo assigns translations to its two built-in rule names.
        expected = [{k: v for k, v in run.items() if k != "name_en"} for run in report["runs"]]
        self.assertEqual(restored["runs"], expected)

    def test_restore_validates_generator_hint_and_recomputes_statistics(self):
        report, variants = self.paired_archive()
        for i, data in enumerate(variants):
            saved = self.root / "saved.json"
            saved.write_text(json.dumps(data), encoding="utf-8")
            out = self.root / f"restored-{i}"
            self.cli("restore", saved, "--require-full-pairing", "--out", out, status=2 if i else 0)
            if i:
                self.assertFalse(out.exists())
            else:
                restored = json.loads((out / "report.json").read_bytes())
                self.assertFalse(restored["demo"])
                self.assert_recomputed(restored, report)
                self.assertEqual(load_suite(out / "suite").gold, load_suite(self.root / "paired").gold)

    @unittest.skipUnless(NODE, "requires Node.js")
    def test_browser_restore_validates_the_same_evidence(self):
        report, variants = self.paired_archive()
        valid, wrong_prefix, wrong_digest = read_in_browser([json.dumps(v) for v in variants])
        self.assertNotIn("demo", valid["report"])
        self.assert_recomputed(valid["report"], report)
        for bad in (wrong_prefix, wrong_digest):
            self.assertIn("error", bad)
