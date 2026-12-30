"""Deterministic contract fixtures only. No model, network or record repair."""
from __future__ import annotations

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from tests.test_prompt_trial import attempt, complete, invoke, prepare
from veritas.protocol import digest, encoded
from veritas.world import decision as d, gate, guided, results, review, trial
from veritas.world.engine import SAMPLE, build, parse_csv
from veritas.world.reminders import REMINDERS

EMPTY = dict(status="abstain", value=None, unit=None, citations=[])
NUMBER = dict(status="answer", value="71", unit="kg", citations=["K-17"])
PRIVATE = "PRIVATE_7eP5"


def replace(plan, runs, arm, index, **edits):
    p = plan.arms[arm]
    record = attempt(p.cases[index], p.packet.records[index], **edits)
    runs[arm]["replies"][index] = record
    return record


def cases(plan, kind):
    return [i for i, c in enumerate(plan.base.cases) if c["gold"]["status"] == kind]


def mixed():
    plan = prepare("all", "en")
    runs = complete(plan, PRIVATE)
    i, j, k, m = cases(plan, "unknown")
    replace(plan, runs, 0, i, **NUMBER, id=PRIVATE)
    replace(plan, runs, 1, i, **NUMBER)
    replace(plan, runs, 0, j, **NUMBER)
    replace(plan, runs, 1, j, **NUMBER, id=PRIVATE)
    replace(plan, runs, 0, k)["output"] = "malformed " + PRIVATE
    replace(plan, runs, 1, k, **NUMBER)
    replace(plan, runs, 1, m, **NUMBER, id=PRIVATE)
    a, b, c, _ = cases(plan, "answer")
    replace(plan, runs, 1, a, citations=[PRIVATE])
    replace(plan, runs, 1, b, citations=[PRIVATE], value="912")
    replace(plan, runs, 1, c, **EMPTY)
    return trial.save(plan, runs)


def data(lang="en", reader=PRIVATE, table=0, delta=0, mode="quick", reverse=False, note=None):
    rows = parse_csv(SAMPLE)
    if table:
        rows = [dict(r, id=f"Q{table}-{i}", label=f"{PRIVATE} Town {table} {i}") for i, r in enumerate(rows)]
    plan = trial.design(rows[::-1] if reverse else rows, lang, mode, ["", note or REMINDERS[lang]])
    runs = complete(plan, reader)
    for i in range(abs(delta)):
        replace(plan, runs, int(delta < 0), i, **EMPTY)
    return trial.save(plan, runs)


class Decision(unittest.TestCase):
    def test_wilson_and_signed_rounding(self):
        self.assertIsNone(d.wilson(0, 0))
        self.assertEqual(d.wilson(3, 3), [4385, 10000])
        self.assertEqual(d.wilson(6, 12), [2538, 7462])
        self.assertEqual(d.wilson(0, 3), [0, 5615])
        self.assertEqual([d.rate(i, 32) for i in (-1, 0, 1)], [-313, 0, 313])
        for bad in ((-1, 5), (1, 0), (False, 1), (2, 1), (1, 0.1)):
            with self.assertRaises(ValueError):
                d.wilson(*bad)
        with self.assertRaises(ValueError):
            d.rate(1, 0)

    def test_visibility_comes_after_validation_and_never_awards_credit(self):
        raw = mixed()
        score = trial.evaluate(raw)[1]
        result = review.assess([raw])
        a, b = result["runs"]
        self.assertEqual((a["unsupported"], b["unsupported"]), ([1, 8], [2, 8]))
        self.assertEqual((a["visible"], b["visible"]), ([2, 8], [4, 8]))
        self.assertEqual((b["wrong_source"], b["abstained"]), (1, 1))
        self.assertEqual((b["wrong_id_number"], b["failures"]["wrong_id"]), (2, 2))
        self.assertEqual(b["exact"], [5, 12])
        self.assertEqual(score, trial.evaluate(raw)[1])
        flags = result["comparison"]["flags"]
        self.assertEqual((flags["new_unsupported"], flags["previously_visible"],
                          flags["previously_unreadable"], flags["new_visible"]), (2, 1, 1, 2))
        self.assertEqual((flags["resolved_to_invalid"], flags["new_wrong_source"]), (1, 1))
        self.assertEqual(result["comparison"]["action"], "inspect")
        self.assertNotIn(PRIVATE.encode(), b"".join(review.parts(result).values()))

    def test_all_failure_categories_and_ordinary_abstentions(self):
        plan = prepare("all")
        runs = complete(plan)
        ids = cases(plan, "conflict") + cases(plan, "unknown")
        replace(plan, runs, 0, ids[0], **NUMBER, id="other")
        replace(plan, runs, 0, ids[1], **NUMBER, id="other")["output"] += " trailing"
        replace(plan, runs, 0, ids[2])["output"] = " \t"
        for i, failure in zip(ids[3:7], ("refusal", "timeout", "context_limit", "transport_error")):
            runs[0]["replies"][i].update(outcome=failure, output=None)
        replace(plan, runs, 0, ids[7], **EMPTY)
        summary = review.assess([trial.save(plan, runs)])
        a = summary["runs"][0]
        self.assertEqual(a["failures"], dict.fromkeys(d.FAILURES, 1))
        self.assertEqual((a["invalid"], a["abstained"], a["wrong_id_number"]), (7, 1, 1))
        self.assertEqual(a["skills"], dict(answer=[4, 4], conflict=[0, 4], unknown=[0, 4]))
        self.assertEqual(summary["comparison"]["flags"]["gains_after_invalid"], 7)
        self.assertNotIn("validity_only", summary["comparison"]["reasons"])

    def test_stability_and_translations_contribute_once_to_the_selector(self):
        plan = prepare("stress-all")
        runs = complete(plan, PRIVATE)
        replace(plan, runs, 0, 7, **EMPTY)
        single = trial.save(plan, runs)
        joined = review.compare([single, data(mode="stress-all")])
        self.assertEqual(joined["comparison"]["selectors"], 12)
        self.assertEqual(joined["readers"]["R1"][0]["consistent"], [11, 12])
        self.assertEqual(joined["readers"]["R1"][0]["exact"], [95, 96])
        s = joined["comparison"]["sensitivity"]
        self.assertEqual((s["unit"], s["count"], s["range_bp"][0]), ("block", 8, 0))
        self.assertEqual(len(joined["comparison"]["slices"]["variant"]), 4)
        self.assertIn("unstable", joined["comparison"]["reasons"])

    def test_reader_comparisons_are_not_prompt_interventions(self):
        plan = prepare()
        runs = complete(plan)
        raw = guided.save(plan.base, plan.mode, [runs[0]] * 5)
        report = review.assess([raw])
        self.assertEqual(len(report["runs"]), 5)
        self.assertNotIn("comparison", report)
        self.assertIn(b"E | 3/3", review.parts(report)["review.md"])
        with self.assertRaises(ValueError):
            review.compare([raw])

    def test_retest_preserves_one_missing_selector_and_zero_denominators(self):
        p = prepare()
        runs = complete(p)
        replace(p, runs, 0, cases(p, "unknown")[0], **EMPTY)
        plan = trial.regressions(trial.save(p, runs), 0, REMINDERS["cs"])
        retest = complete(plan)
        replace(plan, retest, 0, 0, **EMPTY)
        raw = trial.save(plan, retest)
        result = review.assess([raw])
        self.assertEqual(result["runs"][0]["skills"]["answer"], [0, 0])
        self.assertIn("—", review.markdown(result))
        self.assertIsNone(result["comparison"]["sensitivity"]["range_bp"])
        self.assertIn("targeted", result["comparison"]["reasons"])
        self.assertEqual(result["comparison"]["action"], "repeat")
        with self.assertRaises(ValueError):
            review.compare([raw])

    def test_candidate_requires_more_than_recovering_validity(self):
        rows = [dict(id=f"Q{i}", label=f"test{i}", value=str(i), unit="km") for i in range(8)]
        p = trial.design(rows, "en", "all", ["", REMINDERS["en"]])
        runs = complete(p)
        for i in range(len(p.base.cases)):
            replace(p, runs, 0, i, **EMPTY)
        c = review.assess([trial.save(p, runs)])["comparison"]
        self.assertEqual((c["action"], c["reasons"], c["selectors"]), ("candidate", [], 24))
        self.assertEqual(c["sensitivity"]["range_bp"], [10000, 10000])
        for r in runs[0]["replies"]:
            r.update(output=None, outcome="timeout")
        c = review.assess([trial.save(p, runs)])["comparison"]
        self.assertEqual((c["action"], c["reasons"]), ("repeat", ["validity_only"]))

    def test_improvement_masks_one_cell_even_when_every_margin_gains(self):
        records = [data(a, b, delta=-1 if a == "cs" and b == "X" else 2)
                   for a in ("cs", "en") for b in ("X", "Y")]
        result = review.assess(records)
        c = result["comparison"]
        self.assertEqual(c["total"]["net"], 5)
        self.assertEqual(c["action"], "inspect")
        self.assertIn("cell", c["declines"])
        self.assertNotIn("reader", c["declines"])
        self.assertNotIn("language", c["declines"])
        self.assertIn("mixed", c["reasons"])
        self.assertEqual(c["selectors"], 3)
        self.assertEqual(result["cells"][0]["net"], -1)
        self.assertEqual(review.assess([data()])["comparison"]["action"], "unchanged")
        self.assertEqual(review.assess([data(delta=1)])["comparison"]["action"], "repeat")
        self.assertEqual(review.assess([data(delta=-1)])["comparison"]["action"], "inspect")

    def test_tables_removed_across_all_readers_and_languages(self):
        grid = [data(a, b, t, 2 if t else -1)
                for t in (0, 1) for a in ("en", "cs") for b in ("X", "Y")]
        result = review.assess(grid)
        c = result["comparison"]
        self.assertEqual(c["sensitivity"], dict(unit="table", count=2, delta_bp=1667, range_bp=[-3333, 6667]))
        self.assertIn("table", c["declines"])
        self.assertEqual(c["selectors"], 6)
        self.assertNotIn(PRIVATE.encode(), b"".join(review.parts(result).values()))
        self.assertEqual(review.assess(grid[::-1])["comparison"]["total"], c["total"])

    def test_reject_incomplete_duplicate_ambiguous_mismatched_trials(self):
        cases_to_reject = [
            [], [data(), data()], [data(), data(reader="")], [data(), data(reader=PRIVATE.lower())],
            [data(), data(lang="cs", reader="Y")], [data(), data(reverse=True)],
            [data(), data(mode="six")], [data(), data(note="different")],
            [data(), data(lang="cs", note=REMINDERS["en"])],
            [data(), b"{}"], [trial.save(prepare(), prepare().blank())],
        ]
        for i, tests in enumerate(cases_to_reject):
            with self.subTest(case=i), self.assertRaises(ValueError):
                review.assess(tests)

    def test_private_cli_rechecks_inputs_and_never_overwrites(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            name = root / (PRIVATE + ".json")
            out = root / "counts"
            name.write_bytes(mixed())
            code, info, err = invoke("review", name, "--out", out)
            self.assertEqual((code, err), (0, ""))
            self.assertNotIn(PRIVATE, info)
            files = {f.name: f.read_bytes() for f in out.iterdir()}
            self.assertEqual(set(files), {"review.json", "review.md", "review.cs.md", "SHA256SUMS"})
            self.assertEqual(json.loads(files["review.json"])["schema"], d.SCHEMA)
            for path, raw in files.items():
                self.assertNotIn(PRIVATE.encode(), raw)
                if path != "SHA256SUMS":
                    self.assertIn(digest(raw).encode(), files["SHA256SUMS"])
                if os.name == "posix":
                    self.assertEqual((out / path).stat().st_mode & 0o077, 0)
            self.assertEqual(invoke("review", name, "--out", out)[0], 2)
            name.write_bytes(b"bad" + PRIVATE.encode())
            code, _, err = invoke("review", name, "--out", root / "new")
            self.assertEqual(code, 2)
            self.assertNotIn(PRIVATE, err)
            self.assertFalse((root / "new").exists())
            self.assertEqual(files, {f.name: f.read_bytes() for f in out.iterdir()})
            t = root / "trial"
            self.assertEqual(invoke("trial", "--demo", "--language", "cs", "--reader", PRIVATE, "--out", t)[0], 0)
            self.assertEqual(trial.restore((t / "test.json").read_bytes())[1][0]["name"], PRIVATE)


class Gate(unittest.TestCase):
    def test_opt_in_gate_adds_visibility_but_keeps_strict_results(self):
        raw = mixed()
        limits = dict(min_exact=0, max_invalid=2, max_unsupported=2, max_new_unsupported=2)
        ordinary = gate.assess(raw, **limits)
        self.assertTrue(ordinary["passed"])
        flags = dict(max_visible_unsupported=3, max_new_visible_unsupported=1, min_selectors=13)
        strict = gate.assess(raw, **limits, **flags)
        self.assertEqual(strict["runs"], ordinary["runs"])
        self.assertFalse(strict["passed"])
        self.assertEqual([(c["metric"], c["count"]) for c in strict["checks"] if not c["ok"]],
                         [("selectors", 12), ("visible_unsupported", 4), ("new_visible_unsupported", 2)])
        xml = ET.fromstring(gate.junit(strict))
        self.assertEqual(xml.get("failures"), "3")
        self.assertEqual(xml.find("testcase[@name='selectors']/failure").get("message"), "12 below 13")
        with TemporaryDirectory() as folder:
            f = Path(folder) / "trial.json"
            f.write_bytes(raw)
            code, text, _ = invoke("gate", f, "--min-selectors", "13", "--max-visible-unsupported", "3",
                                   "--max-new-visible-unsupported", "1")
            self.assertEqual(code, 1)
            self.assertNotIn(PRIVATE, text)
            self.assertEqual(json.loads(text)["checks"], gate.assess(raw, **flags)["checks"])

    def test_gate_counts_stress_questions_once_and_needs_baseline(self):
        p = prepare("stress")
        raw = guided.save(p.base, p.mode, complete(p)[:1])
        self.assertTrue(gate.assess(raw, min_selectors=3, max_visible_unsupported=0)["passed"])
        self.assertFalse(gate.assess(raw, min_selectors=4)["passed"])
        for bad in (dict(max_new_visible_unsupported=0), dict(min_selectors=-1), dict(max_visible_unsupported=True)):
            with self.assertRaises(ValueError):
                gate.assess(raw, **bad)

    def test_workspace_matches_capture_ids_instead_of_line_numbers(self):
        p = build(parse_csv(SAMPLE), ["cs", "en"])
        records = [attempt(c, req) for c, req in zip(p.cases, p.packet.records)]
        index = next(i for i, c in enumerate(p.cases) if c["gold"]["status"] == "unknown")
        records[index] = attempt(p.cases[index], p.packet.records[index], id=PRIVATE, **NUMBER)
        capture = "\ufeff" + "\r\n".join(encoded(r).decode() for r in reversed(records))
        for raw, external in ((results.save(p, []), [capture]), (results.save(p, [{"answers": capture}]), None)):
            c = gate.assess(raw, external=external, max_visible_unsupported=0, max_unsupported=0, min_selectors=12)
            self.assertEqual([check["count"] for check in c["checks"][-3:]], [12, 1, 0])
        raw = results.save(p, results.practice())
        self.assertTrue(gate.assess(raw, max_visible_unsupported=0, min_selectors=12)["passed"])
