"""Control data for the public replay and display. These are software fixtures."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

from tools.world import anchor, portable
from veritas.protocol import digest

from . import analysis, collect, receipts, tables, verify
from .test_audit import controls


def check_browser(test, result):
    data = anchor.pack(result)
    script = portable.core() + "\nconst AnchorData=" + portable.script_data(data) + ";\n"
    for src in ("insights.js", "anchor_ui.js"):
        script += (portable.HERE / src).read_text(encoding="utf-8") + "\n"
    script += Path(__file__).with_name("check_browser.cjs").read_text(encoding="utf-8")
    run = subprocess.run(["node", "-"], input=script.encode(), capture_output=True, timeout=90)
    test.assertEqual(run.returncode, 0, run.stderr.decode(errors="replace")[:2000])
    test.assertEqual(json.loads(run.stdout), dict(attempts=720, accepted=30, totals=data["total"]))


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        plans, _, routing = receipts.frozen()
        fake = {k: ["Rule " + k, "", ""] for k in receipts.MODELS}
        outputs = {k: controls(routing, kind) for k, kind in zip(
            receipts.MODELS, ("rule", "empty", "wrong", "unsafe", "evidence"), strict=True)}
        for (_, arm), (n, req, ref) in routing.items():
            if arm == "B" and ref["expected"]["status"] == "answer":
                outputs["B"][n - 1] = outputs["A"][n - 1]
            if arm == "A" and ref["expected"]["status"] != "answer":
                outputs["B"][n - 1] = outputs["C"][n - 1].replace(
                    json.loads(req["prompt"].splitlines()[-1])["rows"][0]["id"], ref["case"])
            if arm == "B" and ref["expected"]["status"] == "conflict":
                outputs["A"][n - 1] = "control"
        with patch.dict(collect.MODELS, fake):
            cls.result = analysis.replay(plans, routing, outputs, {})

    def test_examples_are_distinct_and_bound_to_the_correct_raw_reply(self):
        rows = list(tables.examples(self.result["verdicts"]))
        self.assertEqual([x[0] for x in rows], ["gain", "loss", "new", "masked", "evidence", "swap"])
        self.assertEqual(len(set(n for _, n, _ in rows)), len(rows))
        pin = digest(verify.documents(self.result)["results.json"])
        for lang in ("cs", "en"):
            doc = tables.report(self.result, lang).decode()
            self.assertIn(pin, doc)
            self.assertEqual(doc.count("](verdicts.jsonl#L"), len(rows))
            for _, n, r in rows:
                self.assertIn(f"](verdicts.jsonl#L{n})", doc)
                self.assertIn(f"&set={r['language']}&case={r['case']}#{lang}", doc)
                for k in "AB":
                    self.assertIn(f"](original/{r['model']}/journal.jsonl#L{2 * r[k]['attempt']})", doc)

    @unittest.skipUnless(shutil.which("node"), "requires Node")
    def test_all_js_pairs_rebuilt_and_changed_inputs_rejected(self):
        check_browser(self, self.result)

    def test_even_a_single_inconsistent_aggregate_or_reassigned_trial_is_rejected(self):
        data = anchor.pack(self.result)
        self.assertEqual(data["total"]["resolved_to_invalid"], 48)
        self.assertEqual(data["total"]["new_unsafe"], 48)
        self.assertEqual(data["total"]["fixed"], 24)
        self.assertEqual(data["total"]["lost"], 24)
        for key in ("new_unsafe", "resolved_to_invalid", "fixed"):
            r = deepcopy(self.result)
            r["summary"]["total"]["changes"][key] += 1
            with self.assertRaises(ValueError):
                anchor.pack(r)
        r = deepcopy(self.result)
        r["sessions"]["C/ferries/cs"] = r["sessions"]["C/ferries/en"]
        with self.assertRaises(ValueError):
            anchor.pack(r)
        r["sessions"].pop("C/ferries/cs")
        with self.assertRaises(ValueError):
            anchor.pack(r)
