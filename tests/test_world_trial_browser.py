"""Lock the browser and Python trial protocols to identical inputs and outcomes."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import unittest

from tools.world.portable import core, script_data
from veritas.protocol import encoded, digest
from veritas.world import LANGUAGES, diagnostics, guided, trial
from veritas.world.engine import SAMPLE, parse_csv
from veritas.world.reminders import REMINDERS

from tests.test_prompt_trial import attempt, complete


def controls(plan):
    runs = complete(plan, "private")
    for i, c in enumerate(plan.base.cases):
        a, b = [arm.packet.records[i] for arm in plan.arms]
        status = c["gold"]["status"]
        if status == "answer":
            runs[0]["replies"][i] = attempt(c, a, id="K-17", citations=[c.get("echo", c["id"])])
            if c["gold"]["citations"] == ["K-36"]:
                runs[1]["replies"][i] = attempt(c, b, citations=["K-22", "ZZZ"])
        if status == "conflict":
            runs[0]["replies"][i] = attempt(c, a, citations=c["gold"]["citations"][:1])
            runs[1]["replies"][i] = attempt(c, b, status="answer", value="1", unit="kg", citations=["K-17"])
        if status == "unknown":
            runs[1]["replies"][i].update(outcome="timeout", output=None)
    return runs


def identity(p, runs):
    raw = trial.save(p, runs)
    base, report = trial.evaluate(raw)
    details = diagnostics.details(base.base, runs, report)
    return dict(raw=digest(raw), verdicts=digest(encoded(report["runs"])), details=digest(encoded(details["cases"])))


def fixture(code, mode):
    plan = trial.design(parse_csv(SAMPLE), code, mode, ["", REMINDERS[code]])
    runs = controls(plan)
    replies = [[{k: row[k] for k in ("outcome", "output")} for row in pair]
               for pair in zip(*(run["replies"] for run in runs), strict=True)]
    retest = trial.regressions(trial.save(plan, runs), 0)
    return dict(code=code, mode=mode, replies=replies, pin=plan.pin, check=identity(plan, runs),
                retest=digest(trial.save(retest, retest.blank())))


@unittest.skipUnless(shutil.which("node"), "requires Node")
class BrowserTrial(unittest.TestCase):
    def execute(self, payload):
        script = core() + "\nconst fixture=" + script_data(payload) + ";\n"
        script += Path(__file__).with_name("world_trial.cjs").read_text(encoding="utf-8")
        check = subprocess.run(["node", "-"], input=script.encode(), capture_output=True, timeout=110)
        self.assertEqual(check.returncode, 0, check.stderr.decode(errors="replace")[:2000])
        return json.loads(check.stdout)

    def test_hashes_effects_and_retests_for_all_84_combinations(self):
        checks = [fixture(lang, mode) for lang in LANGUAGES for mode in guided.ALL_MODES]
        self.assertEqual(self.execute(dict(rows=parse_csv(SAMPLE), checks=checks)), 84)

    def test_reduced_trials_keep_controls_and_exclude_prior_replies(self):
        reduced = []
        for mode in guided.ALL_MODES:
            p = trial.design(parse_csv(SAMPLE), "cs", mode, ["Pokyn\n💬 {qid}", ""])
            for status in ("answer", "conflict", "unknown"):
                runs = complete(p)
                index = next(i for i, c in enumerate(p.base.cases) if c["gold"]["status"] == status)
                runs[0]["replies"][index].update(output="private-reply")
                q = trial.regressions(trial.save(p, runs), 0)
                data = trial.save(q, complete(q))
                reduced.append([data.decode(), digest(encoded(trial.evaluate(data)[1]["runs"]))])
        self.assertEqual(self.execute(dict(rows=parse_csv(SAMPLE), reduced=reduced)), 18)
