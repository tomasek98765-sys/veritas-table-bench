"""Pair counts, exploratory archive checks and a private registered comparison."""

from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from experiments import criteria, criteria_plot
from tools import compare_checks as compare
from veritas.protocol import Study, digest, encoded, suites
from veritas.study import example, example_system
from veritas.study_metrics import score
from veritas.submission import Submission

from .test_fresh_study import build

ROOT = Path(__file__).resolve().parents[1]
PIN = "42f17d2011d54e7d353861ef2b522a116511896b7349321415c5a13798efa646"


class PairedChecks(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.study = Study.create(suites(str(build(self.root / "source"))))
        self.runs = [example(self.study.packet, method) for method in ("id", "both")]
        self.out = self.root / "out"

    def test_cells_disagree_only_when_the_lead_strictly_changes_side(self):
        rows = [dict(first="exact", second="failed"), dict(first="failed", second="failed"),
                dict(first="failed", second="citation_set"), dict(first="failed", second="citation_format")]
        result = compare.paired(rows)
        self.assertEqual(result["exact"], dict(first=1, second=0, first_minus_second=1, first_only=1,
                                               second_only=0, neither=3, both=0))
        self.assertEqual(result["valid"]["first_minus_second"], 0)
        self.assertEqual(result["ignore_citations"]["first_minus_second"], -1)
        self.assertTrue(result["reversal"])
        self.assertFalse(compare.paired(rows[:-1])["reversal"])
        with self.assertRaises(ValueError):
            compare.paired([])

    def test_identical_replies_stay_visible_for_two_distinct_readers(self):
        rows = list(self.runs[1].responses.values())
        runs = [Submission.create(self.study.packet, example_system(m), rows) for m in ("id", "both")]
        _, cases = score(self.study, runs)
        result, paired = compare.compare(self.study, runs, cases)
        self.assertTrue(result["identical_responses"])
        self.assertIn(b"Check provenance", compare.markdown(result))
        self.assertTrue(all(row["first"] == row["second"] for row in paired))
        self.assertFalse(result["all"]["reversal"])

    def test_reject_same_identity_different_settings_and_missing_or_flipped_verdicts(self):
        _, cases = score(self.study, self.runs)
        with self.assertRaisesRegex(ValueError, "distinct"):
            compare.compare(self.study, [self.runs[0]] * 2, cases)
        runs = deepcopy(self.runs)
        runs[0].system["interface"] = "different"
        with self.assertRaisesRegex(ValueError, "different reader"):
            compare.compare(self.study, runs, cases)
        with self.assertRaisesRegex(ValueError, "number"):
            compare.compare(self.study, self.runs, cases[:-1])
        cases[-1]["passed"] = not cases[-1]["passed"]
        with self.assertRaisesRegex(ValueError, "disagree"):
            compare.compare(self.study, self.runs, cases)

    def test_changed_format_and_wrong_rows_remain_distinguishable_and_private(self):
        rows = deepcopy(list(self.runs[1].responses.values()))
        numeric = [r for r in rows if json.loads(r["output"])["status"] == "answer"]
        for row, value in zip(numeric, (["private-reference"], ["x", "x"], 1), strict=False):
            reply = json.loads(row["output"])
            reply["citations"] = value
            row["output"] = encoded(reply).decode()
        numeric[3].update(outcome="timeout", output=None)
        runs = [self.runs[0], Submission.create(self.study.packet, example_system("both"), rows)]
        snapshots = [run.bytes() for run in runs]
        _, cases = score(self.study, runs)
        self.out.mkdir()
        result = compare.write(self.out, self.study, runs, cases)
        self.assertEqual([run.bytes() for run in runs], snapshots)
        self.assertEqual({p.name for p in self.out.iterdir()}, set(compare.FILES))
        for file in self.out.iterdir():
            for content in (b"private-reference", b"XJ7", b"Vinice", b"ID and label"):
                self.assertNotIn(content, file.read_bytes())
        raw = (self.out / "pairs.jsonl").read_bytes()
        self.assertEqual(result["pairs_sha256"], digest(raw))
        pairs = {r["request"]: r for r in map(json.loads, raw.splitlines())}
        self.assertEqual([pairs[item["id"]]["second"] for item in numeric[:4]],
                         ["citation_set", "citation_format", "citation_format", "failed"])
        self.assertEqual([result["all"][k]["second"] for k in compare.RULES], [14, 15, 17])
        self.assertEqual(result["all"]["total"], 18)
        for group in ("by_language", "by_expected"):
            self.assertEqual(sum(r["total"] for r in result[group].values()), 18)

    def test_public_review_reuses_registered_task_and_rejects_an_unseen_claim(self):
        root = ROOT / "experiments" / "order" / "original"
        args = ["--task", "order-1512", "--first", str(root / "window"), "--second", str(root / "gru"),
                "--out", str(self.out)]
        with redirect_stdout(StringIO()) as buffer:
            self.assertEqual(compare.main(args), 0)
        self.assertIn("ignore_citations 1481 1510 of 1512", buffer.getvalue())
        report = json.loads((self.out / "checks.json").read_bytes())
        self.assertEqual(report["all"]["exact"]["first_minus_second"], -65)
        with self.assertRaisesRegex(ValueError, "outside"):
            compare.review("order-1512", root / "window", root / "gru", root / "window" / "invalid")
        root = ROOT / "experiments" / "districts" / "original"
        with self.assertRaisesRegex(ValueError, "public"):
            compare.review("districts-576", root / "window", root / "gru", self.root / "unexpected")
        self.assertFalse((self.root / "unexpected").exists())

    def test_district_chart_is_local_and_checked_against_the_run(self):
        from xml.etree import ElementTree
        stats = criteria.entry("Districts-576", self.root)
        for lang, suffix in (("en", ""), ("cs", ".cs")):
            xml = criteria_plot.render(stats, lang)
            chart = ElementTree.fromstring(xml)
            self.assertEqual(xml, (ROOT / "docs" / "demo" / ("criteria" + suffix + ".svg")).read_bytes())
            self.assertEqual(chart.attrib["role"], "img")
            self.assertFalse(any(tag.tag.endswith(("script", "image")) for tag in chart.iter()))
            self.assertIn(b"Window 507", xml)
            self.assertIn(b"GRU 432", xml)
        stats["all"]["exact"]["first"] += 1
        with self.assertRaisesRegex(ValueError, "effect"):
            criteria_plot.render(stats, "cs")

    def test_eight_historical_pairs_and_all_twelve_target_omissions(self):
        with redirect_stdout(StringIO()):
            results = criteria.verify(self.out)
        self.assertEqual(len(results), 8)
        # Both language versions must reproduce every row of the complete table.
        for article in ("criteria.md", "criteria.cs.md"):
            doc = (ROOT / "docs" / article).read_text(encoding="utf-8")
            self.assertIn(PIN, doc)
            for name in criteria.ARCHIVES:
                group = results[name]["all"]
                counts = [f"{group[rule]['first']} · {group[rule]['second']}" for rule in compare.RULES]
                line, = [line for line in doc.splitlines() if line.startswith("| " + name + " |")]
                self.assertTrue(line.endswith(f"| {group['total']} | " + " | ".join(counts) + " |"))
        self.assertEqual({k for k, v in results.items() if v["all"]["reversal"]}, {"Districts-576"})
        checks = results["Districts-576"]["all"]
        self.assertEqual([checks[r]["first_minus_second"] for r in compare.RULES], [-31, -13, 3])
        self.assertEqual([checks[r]["neither"] for r in compare.RULES], [112, 54, 48])
        directory = self.out / "Districts-576"
        breakdown = json.loads((directory / "subsets.json").read_bytes())
        blocks = list(breakdown["leave_one_pair_out"].values())
        self.assertEqual(len(blocks), 12)
        self.assertTrue(all(b["total"] == 528 and b["reversal"] for b in blocks))
        for rule, bounds in zip(compare.RULES, ((-36, -20), (-17, -7), (1, 6)), strict=True):
            effects = [b[rule]["first_minus_second"] for b in blocks]
            self.assertEqual((min(effects), max(effects)), bounds)
        self.assertEqual(breakdown["style"]["excluded"]["exact"]["first_minus_second"], 0)
        self.assertEqual(breakdown["style"]["direct"]["ignore_citations"]["first_minus_second"], -13)
        self.assertEqual(digest((self.out / "SHA256SUMS").read_bytes()), PIN)
        rows = [json.loads(line) for line in (directory / "pairs.jsonl").read_bytes().splitlines()]
        rows[0]["first"] = "changed"
        with self.assertRaisesRegex(ValueError, "independent check"):
            criteria.district_subsets(rows)
