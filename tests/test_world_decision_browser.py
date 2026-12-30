"""Independent browser arithmetic and strict re-scoring must match Python byte for byte."""
from __future__ import annotations

import json
import shutil
import subprocess
import unittest

from tools.world.portable import core, script_data
from veritas.protocol import encoded, digest
from veritas.world import LANGUAGES, decision, guided, review, trial

from tests.test_prompt_trial import complete, prepare
from tests.test_world_decision import data, mixed
from tests.test_world_trial_browser import controls


def checked(js, payload):
    script = core() + "\nconst fixture=" + script_data(payload) + ";\n" + js
    p = subprocess.run(["node", "--experimental-global-webcrypto", "-"], input=script.encode(),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=100)
    if p.returncode:
        raise AssertionError(p.stderr.decode()[-800:])
    return json.loads(p.stdout)


@unittest.skipUnless(shutil.which("node"), "requires Node")
class Browser(unittest.TestCase):
    def test_rates_and_rounding(self):
        points = [[i, n] for n in range(1, 84) for i in range(n + 1)] + [[0, 0], [1, 1200], [399, 600]]
        got = checked("process.stdout.write(JSON.stringify(fixture.map(([a,b])=>WorldDecision.wilson(a,b))))", points)
        self.assertEqual(got, [decision.wilson(k, n) for k, n in points])

    def test_trials_guided_retest_failures_and_all_languages(self):
        records = [mixed()]
        for i, lang in enumerate(LANGUAGES):
            plan = prepare(("quick", "all", "stress", "stress-six")[i % 4], lang)
            raw = trial.save(plan, controls(plan))
            records.append(raw)
            retest = trial.regressions(raw, 0, plan.notes[1])
            records.append(trial.save(retest, controls(retest)))
        p = prepare("stress-all")
        runs = complete(p)
        records.append(guided.save(p.base, p.mode, [runs[0]] * 5))
        got = checked(r"""
(async()=>{
  const answers=[];
  for(const text of fixture) {
    const state=await WorldGuided.restore(text),result=WorldGuided.evaluate(state);
    answers.push(await WorldCore.sha(WorldCore.canonical(WorldDecision.summary({state,result}))));
  }
  process.stdout.write(JSON.stringify(answers));
})();
""", [r.decode() for r in records])
        self.assertEqual(got, [digest(encoded(review.assess([r]))) for r in records])

    def test_balanced_and_invalid_grids(self):
        grid = [data(a, b, t, 2 if t else -1)
                for t in (0, 1) for a in ("en", "cs") for b in ("X", "Y")]
        grids = [grid, grid[::-1], [data(), data("cs", delta=-1)], [data(), data(reader="B", delta=3)],
                 [data(), data(reverse=True)], [data(), data()], grid[:-1], [data(), data(reader="")],
                 [data(), data("cs", reader="B")], [data(), data(note="x")], [data(), data(mode="six")],
                 [data(reader="Å"), data("cs", reader="A\u030a")], [], [b"{"]]
        answers = checked(r"""
(async()=>{
  const answers=[];
  for(const texts of fixture) {
    try { answers.push(await WorldDecision.grid(texts)); }
    catch(e) { if(!["gridMismatch","testDamaged"].includes(e.code)) throw e; answers.push(null); }
  }
  process.stdout.write(JSON.stringify(answers));
})();
""", [[r.decode() for r in group] for group in grids])
        self.assertEqual(answers, [review.compare(test) for test in grids[:4]] + [None] * (len(grids)-4))
