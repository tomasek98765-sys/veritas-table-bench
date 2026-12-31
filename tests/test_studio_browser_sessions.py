"""Independent offline JavaScript replay must match every observable field."""

from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import unittest

from veritas.studio import comparison as cp, sessions as s, tables
from veritas.studio.contracts import Invalid, read
from veritas.studio.examples import task
from veritas.studio.webpage import protocol
from tests.test_studio_comparison import item
from tests.test_studio_sessions import CFG, FINISH, SEARCH, WRITE, scripted, tiny

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tests" / "studio_sessions.cjs"


def run_node(items):
    result = subprocess.run(["node", str(SCRIPT)], input=json.dumps({"protocol": protocol(), "items": items},
                            ensure_ascii=False).encode(), cwd=ROOT, capture_output=True, timeout=90)
    if result.returncode:
        raise AssertionError(result.stderr.decode("utf8", errors="replace")[:2000])
    return [json.loads(line) for line in result.stdout.splitlines()]


def examples():
    good = tables.solution(tiny())
    for arg in [good, dict(good, citations=["B"]), dict(good, status="other"), {}, "nonsense",
                '{"value":"43","value":"42"}', dict(good, citations=["F"]), "[]"]:
        yield tiny(), s.collect(tiny(), CFG, scripted(arg))
    for c in [tiny(), task()]:
        yield c, s.collect(c, CFG, scripted(s.completion("{}", None)))
        for stop in s.TERMINALS:
            out = s.completion(None if stop in s.UNAVAILABLE else "{}", "script", finish=stop)
            yield c, s.collect(c, CFG, scripted(out))
    wrong = dict(WRITE, id="F-182")
    question = dict(op="finish", action="clarify", id=None, citations=[])
    for group, steps, opts in (
        ("single", [SEARCH, WRITE, FINISH], {}),
        ("single", [WRITE, SEARCH, dict(op="finish", action="unavailable", id=None, citations=[])],
         {"failures": [1]}),
        ("single", [WRITE, SEARCH, WRITE, FINISH], {"failures": [1]}),
        ("single", [wrong, dict(wrong, status="open"), SEARCH, WRITE, FINISH], {}),
        ("single", [SEARCH, WRITE, WRITE, FINISH], {"failures": [2]}),
        ("single", [SEARCH, wrong, s.completion(None, None, finish="server")], {}),
        ("single", [SEARCH, SEARCH, SEARCH, SEARCH, SEARCH, SEARCH], {}),
        ("single", [dict(op="search", where={"incorrect": "name"})], {}),
        ("single", [dict(op="write", id="bad", status="invalid")], {}),
        ("single", [dict(op="ask", id="bad")], {}),
        ("single", [dict(op="finish", action="paid", id=0, citations=[])], {}),
        ("two", [SEARCH, dict(op="ask"), WRITE, FINISH], {"clarification": "F-184"}),
        ("two", [SEARCH, dict(op="ask"), question], {}),
        ("two", [SEARCH, question], {"clarification": "F-184"}),
        ("none", [SEARCH, dict(op="finish", action="missing", id=None, citations=[])], {}),
    ):
        case = task(group)
        yield case, s.collect(case, CFG, scripted(*steps), **opts)
    for name in ("table", "invoice"):
        folder = ROOT / "experiments" / "studio_preview" / "original"
        yield read(folder/(name+"-case.json")), read(folder/(name+".json"))


@unittest.skipUnless(shutil.which("node"), "JavaScript parity requires Node.js")
class ReplayTests(unittest.TestCase):
    def test_records(self):
        items = [dict(task=c, record=r) for c, r in examples()]
        outputs = run_node(items)
        self.assertEqual(len(items), len(outputs))
        for vector, out in zip(items, outputs):
            self.assertEqual(s.replay(vector["task"], vector["record"]), out)

    def test_detect_mismatch(self):
        base = task()
        r = s.collect(base, CFG, scripted(SEARCH, WRITE, FINISH))
        corrupted = []
        for edit in [
            lambda row: row["turns"][0]["tool"].update(ok=False),
            lambda row: row["turns"][0]["output"].update(content="{}"),
            lambda row: row["turns"][2].update(messages_sha256="0"*64),
            lambda row: row["result"].update(state_ok=False),
            lambda row: row["initial"].reverse(),
            lambda row: row["evidence"]["after"][0].update(status="paid"),
            lambda row: row["observed_state"].reverse(),
            lambda row: row["config"].update(temperature="3"),
            lambda row: row["controls"].update(failures=[True]),
            lambda row: row.update(started_utc="2026-02-31T12:23:44+00:00"),
            lambda row: row["turns"].append(row["turns"][-1]),
            lambda row: row.update(protocol="unsafe"),
        ]:
            bad = deepcopy(r)
            edit(bad)
            with self.assertRaises(Invalid):
                s.replay(base, bad)
            corrupted.append(dict(invalid=True, task=base, record=bad))
        self.assertEqual(run_node(corrupted), [None]*len(corrupted))

    def test_compare_every_score_and_interval(self):
        items = [item(k, *v) for k, v in enumerate([("pass", "pass"), ("pass", "fail"),
                 ("fail", "pass"), ("invalid", "invalid"), ("incomplete", "pass")])]
        data = cp.bundle(items)
        vectors = [dict(pair=data)]
        for fault in [dict(data, cases=items[::-1]+[items[0]]), dict(data, cases=[]),
                      dict(data, cases=[dict(items[0], left=items[0]["right"])])]:
            vectors.append(dict(pair=fault, invalid=True))
        self.assertEqual(run_node(vectors), [cp.analyze(data), None, None, None])

    def test_all_initial_pilot_prompts(self):
        from experiments.bench20.collect import cases, config, ARMS
        vectors = [dict(task=c["task"], cfg=config(arm), initial=True) for c in cases() for arm in ARMS]
        self.assertEqual(run_node(vectors), [s.messages(d["task"], d["cfg"]) for d in vectors])


if __name__ == "__main__":
    unittest.main()
