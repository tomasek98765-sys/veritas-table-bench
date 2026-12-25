"""Cross-language alignment, comparison, anonymous exports and CI contracts."""

from collections import defaultdict
import contextlib
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from xml.etree import ElementTree

from tools.language_demo import generate
from tools.prices import orders
from tools.replay import PANELS, comparison
from veritas.baselines import demo_runs
from veritas.cli import main
from veritas.data import load_suite, write_jsonl
from veritas.languages import alignment, counts_only, diagnose, summary
from veritas.report import build_report

ROOT = Path(__file__).resolve().parents[1]
NODE = os.environ.get("VERITAS_NODE") or shutil.which("node")
GATE = "--fail-on-language-difference"


def selector(lang, doc="source", uid="A", label="Čaj Plus"):
    return {"lang": lang, "doc": doc, "query": {"id": uid, "label": label}}


def varied(suite):
    """Inject known mistakes into a copy of a deterministic structured run."""
    clean = demo_runs(suite, "structured")[1][1]
    predictions = deepcopy(clean)
    by_id = {p["id"]: p for p in predictions}
    pairs = defaultdict(list)
    for i, j in alignment(suite.questions)["pairs"]:
        cs, en = (by_id[suite.questions[n]["id"]] for n in (i, j))
        pairs[cs["status"]].append((cs, en))
    a, c, u = (pairs[s] for s in ("answer", "conflict", "unknown"))
    a[0][0]["value"] = "−0000,000"
    a[0][1]["value"] = "+0.0"  # Same wrong answer despite different spellings.
    a[1][1]["value"] += ("000000000000000000000001" if "." in a[1][1]["value"]
                          else ".000000000000000000000001")
    a[2][0].update(unit="private-unit", citations=["private-citation"])
    a[3][0]["unit"] = "  " + a[3][0]["unit"] + " "
    c[0][1]["citations"].reverse()
    c[1][0].update(status="answer", value="789", unit="Kč", citations=c[1][0]["citations"][:1])
    u[0][1].update(status="answer", value="22", unit="Kč", citations=["Z"])
    u[1][0].update(status="abstain")
    # Two distinct failures, neither an unsafe answer.
    a[4][0].update(status="unknown", value=None, unit=None, citations=[])
    a[4][1].update(status="abstain", value=None, unit=None, citations=[])
    return clean, predictions


class AlignmentTests(unittest.TestCase):
    def test_exact_document_and_id_casefolded_label_and_cs_first(self):
        cases = [selector("en", label="ČAJ   plus"), selector("cs", doc="other"),
                 selector("cs", uid="a"), selector("cs"), selector("cs", label="Straße"),
                 selector("en", label="STRASSE")]
        self.assertEqual(alignment(cases),
                         {"pairs": [[3, 0], [4, 5]], "unmatched_cases": 2, "ambiguous_cases": 0})

    def test_duplicate_selectors_never_create_arbitrary_pairs(self):
        cases = [selector(lang, doc="a") for lang in ("cs", "en", "en")]
        cases.extend([selector("en", doc="b")] * 2)
        cases.extend([selector(s, doc="c") for s in ("cs", "cs", "en", "en")])
        self.assertEqual(alignment(cases),
                         {"pairs": [], "unmatched_cases": 2, "ambiguous_cases": 7})

    def test_fixed_suite_coverage(self):
        for name in PANELS:
            with self.subTest(suite=name):
                result = diagnose(comparison(name))
                self.assertEqual(result["aligned"], 2 if name == "reference" else 0)
                self.assertEqual(2 * result["aligned"] + result["unmatched_cases"], result["total"])
                self.assertEqual(result["ambiguous_cases"], 0)


class LanguageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.sample = orders(self.root / "orders")
        self.suite = load_suite(self.root / "orders/suite")
        self.clean, self.changed = varied(self.suite)

    def cli(self, *args, status=0):
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream), contextlib.redirect_stdout(stream):
            code = main(list(map(str, args)))
        self.assertEqual(code, status, stream.getvalue())
        return stream.getvalue()

    def report(self):
        return build_report(self.suite, [("first-private", self.clean), ("second-private", self.changed)],
                            track="structured")

    def test_outcomes_numeric_equivalence_risk_and_overlap(self):
        data = self.report()
        before = deepcopy(data)
        result = diagnose(data)
        self.assertEqual(data, before)
        self.assertEqual(result["schema"], "veritas-languages-v1")
        self.assertEqual((result["aligned"], result["total"]), (30, 60))
        left, right = result["runs"]
        self.assertEqual((left["both_passed"], left["different"]), (30, 0))
        expected = dict(both_passed=23, cs_only=2, en_only=3, both_failed=2, same_failed=1,
                        different=6, unsafe_only_cs=1, unsafe_only_en=1, status_changed=4,
                        value_changed=1, unit_changed=1, citations_changed=3)
        self.assertEqual({k: right[k] for k in expected}, expected)
        self.assertEqual(sorted(p["unsafe_only"] for p in right["pairs"] if p["unsafe_only"]), ["cs", "en"])
        self.assertIn(["unit", "citations"], [p["differences"] for p in right["pairs"]])
        self.assertEqual(counts_only(result)["runs"][1], {"name": "run-2", **expected})

    @unittest.skipUnless(NODE, "Node.js required for browser parity tests")
    def test_browser_and_python_compare_the_same_pairs_and_download_identical_counts(self):
        reports = [self.report(), self.sample, *(comparison(name) for name in PANELS)]
        data = subprocess.check_output([NODE, str(ROOT / "tests/browser_languages.cjs")],
                                       input=json.dumps(reports).encode(), timeout=20)
        for report, actual in zip(reports, json.loads(data), strict=True):
            result = diagnose(report)
            self.assertEqual(actual["index"], [alignment(report["cases"])["pairs"],
                                              result["unmatched_cases"], result["ambiguous_cases"]])
            self.assertEqual(actual["counts"], counts_only(result))
            for pairs, run in zip(actual["runs"], result["runs"], strict=True):
                self.assertEqual(pairs, run["pairs"])

    def test_walkthrough_is_reproducible_and_returns_actionable_examples(self):
        out = self.root / "walkthrough"
        result = generate(out)
        self.assertEqual(result, json.loads((out / "languages.json").read_text(encoding="utf-8")))
        raw = json.loads((out / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(diagnose(raw), result)
        self.assertEqual([sum(item["passed"] for item in r["items"].values()) for r in raw["runs"]], [60, 51])
        left, right = result["runs"]
        self.assertEqual((left["both_passed"], left["different"]), (30, 0))
        expected = dict(both_passed=23, cs_only=3, en_only=2, both_failed=2, same_failed=1,
                        different=6, unsafe_only_cs=1, unsafe_only_en=1, status_changed=3,
                        value_changed=1, unit_changed=1, citations_changed=3)
        self.assertEqual(counts_only(result)["runs"][1], {"name": "run-2", **expected})
        brief = summary(result)
        self.assertIn("status 3, value 1, unit 1, citations 3", brief)
        self.assertIn("(+1 more)", brief)
        changed = [p for p in right["pairs"] if p["differences"]]
        for pair in changed[:5]:
            self.assertIn(f'{pair["cs"]} / {pair["en"]}', brief)
        self.assertNotIn(changed[-1]["cs"], brief)
        self.assertNotIn(changed[0]["en"], summary(counts_only(result)))
        self.assertEqual(generate(self.root / "repeat"), result)
        self.assertEqual((out / "report.html").read_bytes(), (self.root / "repeat/report.html").read_bytes())

    def score(self, name, *options, status=0):
        out = self.root / name
        args = ["score", "--suite", self.suite.root, "--track", "structured", "--out", out]
        for run in self.report()["runs"]:
            path = self.root / (run["name"] + ".jsonl")
            write_jsonl(path, (item["prediction"] for item in reversed(list(run["items"].values()))))
            args.extend(["--run", f'{run["name"]}={path}'])
        return out, self.cli(*args, *options, status=status)

    def test_junit_and_exit_code_cover_different_responses_without_counting_same_failures(self):
        out, stdout = self.score("diagnostic", "--languages", "--junit")
        self.assertIn("6 responses differ", stdout)
        self.assertEqual(json.loads((out / "languages.json").read_text(encoding="utf-8")), diagnose(self.report()))
        self.assertEqual(ElementTree.parse(out / "junit.xml").getroot().get("tests"), "120")
        gated, _ = self.score("gated", GATE, "--junit", status=1)
        tree = ElementTree.parse(gated / "junit.xml").getroot()
        self.assertEqual((tree.get("tests"), tree.get("failures")), ("60", "6"))
        self.assertEqual(len(tree.findall(".//failure[@type='language_difference']")), 6)
        self.assertNotIn("private-unit", (gated / "junit.xml").read_text(encoding="utf-8"))
        self.assertEqual((out / "languages.json").read_bytes(), (gated / "languages.json").read_bytes())
        for check, total in (("--fail-on-errors", 180), ("--fail-on-new-unsafe", 120),
                             ("--fail-on-regression", 120)):
            folder, _ = self.score(check, GATE, "--junit", check, status=1)
            xml = ElementTree.parse(folder / "junit.xml").getroot()
            self.assertEqual(len(xml.findall(".//testcase")), total)
            self.assertEqual(int(xml.get("failures")), len(xml.findall(".//failure")))
            self.assertEqual(len(xml.findall(".//failure[@type='language_difference']")), 6)

    def test_counts_only_omits_names_case_ids_and_evidence_in_all_outputs(self):
        out, console = self.score("summary", "--summary-only", GATE, "--junit", status=1)
        self.assertEqual({p.name for p in out.iterdir()}, {"summary.json", "languages.json", "junit.xml"})
        content = console + "".join(p.read_text(encoding="utf-8") for p in out.iterdir())
        for private in ["first-private", "second-private", "private-unit", "private-citation",
                        self.suite.questions[0]["id"], self.suite.questions[0]["question"], str(self.root)]:
            self.assertNotIn(private, content)
        self.assertIn("pair-00001", content)
        self.assertEqual(json.loads((out / "languages.json").read_text(encoding="utf-8")),
                         counts_only(diagnose(self.report())))

    def test_comparison_and_restore_recompute_the_same_results(self):
        scored, _ = self.score("scored", "--languages")
        expected = json.loads((scored / "languages.json").read_text(encoding="utf-8"))
        for command, args in (("compare", [scored, scored, "--base-run", "first-private",
                                           "--candidate-run", "second-private"]), ("restore", [scored])):
            out = self.root / command
            self.cli(command, *args, "--suite", self.suite.root, GATE, "--out", out, status=1)
            self.assertEqual(json.loads((out / "languages.json").read_text(encoding="utf-8")), expected)

    def test_no_matches_fail_closed_for_gate_but_allow_informational_reports(self):
        out = self.root / "empty"
        self.assertIn("No comparable responses", self.cli("demo", "--languages", "--out", out))
        result = json.loads((out / "languages.json").read_text(encoding="utf-8"))
        self.assertEqual((result["aligned"], result["unmatched_cases"]), (0, 120))
        dest = self.root / "no-pairs"
        msg = self.cli("score", "--run", f"base={out}/predictions-2.jsonl",
                       GATE, "--junit", "--out", dest, status=2)
        self.assertIn("needs at least one matched", msg)
        self.assertFalse(dest.exists())

    def test_same_wrong_predictions_can_pass_the_consistency_check(self):
        out = self.root / "consistent"
        self.cli("restore", self.root / "orders", "--suite", self.suite.root, GATE, "--out", out, "--junit")
        result = json.loads((out / "languages.json").read_text(encoding="utf-8"))
        self.assertEqual([r["same_failed"] for r in result["runs"]], [17, 11])
        self.assertEqual(ElementTree.parse(out / "junit.xml").getroot().get("failures"), "0")
