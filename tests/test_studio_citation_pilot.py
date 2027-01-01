"""Integrity, scope and cross-runtime checks for the two synthetic pilot challenges."""
from __future__ import annotations

from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import StringIO
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from experiments.bench20 import citation_cases as pilot
from tests.test_studio_browser_sessions import run_node
from veritas.studio import Invalid, comparison, sessions, tables, webpage
from veritas.studio.contracts import canonical, digest, loads, read, seal, unseal, write


def contrast(data, arm):
    return comparison.bundle(comparison.pair(row["task"], [row["runs"]["small"]], [row["runs"][arm]])
                             for row in data["tasks"])


class CitationPilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = pilot.audit(read(pilot.RECORDS, pilot.SCHEMA))
        cls.plan = pilot.checked_plan()

    def test_asset_is_separate_and_first_attempts_are_bound_to_plan(self):
        self.assertEqual(sha256(pilot.PLAN.read_bytes()).hexdigest(),
                         "c376aefbe07bb102b1d399ad4eaa1ba6342549f11e370768cff2f82771d06cc1")
        self.assertEqual(digest(self.data), webpage.CITATION_SHA256)
        self.assertEqual(self.data["plan_sha256"], digest(self.plan))
        self.assertEqual(self.plan["families"], [["counter-total"], ["pass-01", "pass-02"]])
        self.assertEqual(self.plan["exposure"], "synthetic-development")
        old = read(webpage.WEB / "pilot.json", "veritas-pilot-captures-v1")
        self.assertEqual(digest(old), webpage.PILOT_SHA256)
        self.assertEqual(sum(len(x["runs"]) for x in old["tasks"]), 90)
        inputs = {r["case_sha256"] for r in self.plan["assignments"]}
        self.assertEqual(len(inputs), 3)
        self.assertTrue(inputs.isdisjoint(digest(x["item"]["task"]) for x in old["tasks"]))
        seen = set()
        for row, assignment in zip(self.data["tasks"], self.plan["assignments"], strict=True):
            c, runs = row["task"], row["runs"]
            self.assertEqual(runs["small"]["initial"], runs["large"]["initial"])
            self.assertNotEqual(runs["small"]["initial"], runs["reminder"]["initial"])
            for arm, rec in runs.items():
                self.assertEqual((rec["repeat"], len(rec["turns"])), (1, 1))
                self.assertEqual(rec["config"], self.plan["arms"][arm])
                self.assertEqual(digest(rec["initial"]), assignment["initial_sha256"][arm])
                self.assertEqual(rec["result"]["origin"], "model")
                self.assertEqual(rec["result"]["mode"], "fresh")
                self.assertEqual(rec["turns"][0]["output"]["model"], rec["config"]["model"])
                self.assertEqual(loads(rec["initial"][1]["content"].encode()), tables.reader(c))
                self.assertNotIn(c["id"], canonical(rec["initial"]).decode())
                seen.add(digest(rec))
        self.assertEqual(len(seen), 9)

    def test_protocol_errors_are_ungraded_on_subdimensions(self):
        counts = Counter()
        for item in self.data["tasks"]:
            for rec in item["runs"].values():
                r = sessions.replay(item["task"], rec)
                self.assertEqual(r["status"], "fail")
                code = r["first"]["code"]
                counts[code] += 1
                flags = r["value_ok"], r["unit_ok"], r["citations_ok"]
                self.assertEqual(flags, {"invalid_reply": (None, None, None),
                                         "wrong_value": (False, True, False),
                                         "date_exception": (True, True, False)}[code])
        self.assertEqual(counts, {"wrong_value": 3, "invalid_reply": 3, "date_exception": 3})
        total, first, second = self.data["tasks"]
        self.assertEqual([total["runs"][k]["evidence"]["answer"]["value"] for k in pilot.ARMS],
                         ["100", "280", "120"])
        for request, bad in ((first, "R1"), (second, "R2")):
            r = request["runs"]["large"]
            self.assertEqual(r["evidence"]["answer"], dict(status="answer", value="90", unit="CZK",
                                                          citations=["R1", "R2"]))
            self.assertEqual(r["result"]["first"]["row"], bad)

    def test_documented_csv_commands_reconstruct_all_three_model_inputs(self):
        manual = (pilot.ROOT / "docs" / "studio-tables.md").read_text(encoding="utf-8")
        orders = [
            "examples/studio/counters.csv --op sum --selector group --match counter --proof all --out runs/counters",
            *[f'examples/studio/passes.csv --selector label --match "Day pass" --proof one --as-of {day} '
              f'--except-on R1=2026-06-01 --except-on R2=2026-06-02 --out runs/day-{i}'
              for i, day in enumerate(pilot.DAYS, 1)],
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for args, row in zip(orders, self.data["tasks"], strict=True):
                self.assertIn("python -BS -m veritas.studio table " + args, manual)
                flags = shlex.split(args)
                out = Path(tmp) / flags[-1]
                subprocess.run([sys.executable, "-BS", "-m", "veritas.studio", "table", *flags[:-1], str(out)],
                               cwd=pilot.ROOT, check=True, timeout=30, capture_output=True)
                saved = read(out/"case.json")
                self.assertEqual(read(out/"reader/task.json"), tables.reader(row["task"]))
                self.assertEqual(read(out/"key.json")["groups"], [tables.solution(row["task"])["citations"]])
                for arm, rec in row["runs"].items():
                    self.assertEqual(sessions.messages(saved, pilot.config(arm)), rec["initial"])

    def test_reports_do_not_leak_questions_or_hide_citation_errors(self):
        for other, axis in (("large", "model"), ("reminder", "instruction")):
            result = comparison.analyze(contrast(self.data, other))
            self.assertEqual((result["axis"], result["total"], result["repeats"]), (axis, 3, 1))
            self.assertEqual(result["paired"]["neither"], 3)
            export = canonical(result)
            for raw in (b"R1", b"R2", b"R3", b"2026-06", b"Day pass", b"Qwen", b"qwen", b"counter-total"):
                self.assertNotIn(raw, export)
            self.assertIn(b"date_exception", export)

    def test_sealing_alone_cannot_validate_changed_conditions_or_grades(self):
        altered = deepcopy(self.data)
        altered["tasks"][1]["runs"]["large"]["result"]["status"] = "pass"
        with self.assertRaises(Invalid):
            unseal(dict(seal(self.data), content=altered))
        for change in (
                lambda d: d["tasks"].reverse(),
                lambda d: d["tasks"].pop(),
                lambda d: d["tasks"][1]["runs"].pop("large"),
                lambda d: d["tasks"][1]["runs"].update(extra=d["tasks"][1]["runs"]["small"]),
                lambda d: d["tasks"][1]["runs"].update(large=d["tasks"][2]["runs"]["large"]),
                lambda d: d["tasks"][1]["task"]["query"].update(as_of="2026-06-02"),
                lambda d: d["tasks"][0]["runs"]["large"]["turns"][0]["output"].update(content="{}"),
                lambda d: d["tasks"][1]["runs"]["small"].update(repeat=2),
                lambda d: d["tasks"][2]["runs"]["small"]["result"].update(status="pass"),
                lambda d: d["tasks"][1]["runs"]["large"]["initial"][0].update(content="answer"),
                lambda d: d.update(plan_sha256="b"*64)):
            data = deepcopy(self.data)
            change(data)
            with self.assertRaises(Invalid):
                pilot.audit(unseal(seal(data)))

    def test_incomplete_or_gapped_runs_stop_before_loading_weights(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = pilot.replication_plan()
            write(root/"plan.json", spec)
            self.assertEqual(pilot._prefix(root, spec), 0)
            with self.assertRaises(Invalid):
                pilot.recordings(root)
            interrupted = root/"small"/"counter-total"
            interrupted.mkdir(parents=True)
            with patch.object(pilot, "GGUFChat") as engine:
                engine.runtime_name.return_value = pilot.RUNTIME
                with self.assertRaises(Invalid):
                    pilot.collect(root, root/"no-weights")
                engine.assert_not_called()
            interrupted.rename(root/"small"/"pass-01")
            with patch.object(pilot, "_capture"):
                with self.assertRaisesRegex(Invalid, "out-of-order"):
                    pilot._prefix(root, spec)

    def test_replication_is_separate_and_reuses_no_original_journal(self):
        spec = pilot.replication_plan()
        self.assertEqual(spec, dict(self.plan, studio=pilot.__version__,
                                    replication_of_sha256=digest(self.plan)))
        self.assertNotEqual(digest(spec), digest(self.plan))
        with tempfile.TemporaryDirectory() as tmp, patch.object(pilot, "GGUFChat") as engine:
            root = Path(tmp)
            engine.runtime_name.return_value = pilot.RUNTIME
            write(root/"plan.json", self.plan)
            with self.assertRaisesRegex(Invalid, "wrong output directory"):
                pilot.collect(root, root/"no-weights")
            engine.assert_not_called()
            with self.assertRaisesRegex(Invalid, "missing first attempts"):
                pilot.recordings(root)
            self.assertEqual(read(root/"plan.json", pilot.PLAN_TYPE), self.plan)
            # Feed existing test fixtures through the journal machinery without inference.
            request = engine.return_value.__enter__.return_value
            request.side_effect = [deepcopy(row["runs"][arm]["turns"][0]["output"])
                                   for arm in pilot.ARMS for row in self.data["tasks"]]
            folder = root/"replica"
            with redirect_stdout(StringIO()):
                pilot.collect(folder, root/"no-weights")
                pilot.collect(folder, root/"no-weights")
            self.assertEqual(request.call_count, 9)
            self.assertEqual(read(folder/"plan.json", pilot.PLAN_TYPE), spec)
            replica = pilot.recordings(folder)
            self.assertEqual(replica["plan_sha256"], digest(spec))
            with self.assertRaises(Invalid):
                pilot.audit(replica)
            with self.assertRaises(Invalid):
                pilot.audit(self.data, replication=True)
            replica["tasks"][0]["runs"]["small"]["studio"] = "0.0.0"
            with self.assertRaisesRegex(Invalid, "unexpected capture conditions"):
                pilot.audit(replica, replication=True)

    @unittest.skipUnless(shutil.which("node"), "requires Node for independent replay")
    def test_javascript_rechecks_prompts_sessions_comparisons_and_tampering(self):
        items, expected = [], []
        for row in self.data["tasks"]:
            for rec in row["runs"].values():
                items.append(dict(task=row["task"], record=rec))
                expected.append(sessions.replay(row["task"], rec))
                items.append(dict(task=row["task"], cfg=rec["config"], initial=True))
                expected.append(rec["initial"])
        for arm in ("large", "reminder"):
            bundle = contrast(self.data, arm)
            items.append(dict(pair=bundle))
            expected.append(comparison.analyze(bundle))
        bad = deepcopy(items[6])
        bad["task"]["query"]["as_of"] = "2026-06-02"
        items.append(dict(bad, invalid=True))
        self.assertEqual(run_node(items), expected+[None])

    def test_preview_only_changes_default_entry_and_keeps_csp(self):
        html = webpage.build(citation_preview=True)
        self.assertEqual(html.count(b'<body data-start="/benchmark/citations">'), 1)
        self.assertEqual(html.replace(b'<body data-start="/benchmark/citations">', b"<body>"), webpage.build())
        self.assertIn(webpage.CITATION_SHA256.encode(), html)
        self.assertIn(webpage.PILOT_SHA256.encode(), html)


if __name__ == "__main__":
    unittest.main()
