"""Make a self-contained, private Python regression test. Inputs stay in data files."""
from __future__ import annotations

from pathlib import Path

from .contracts import canonical, check, digest, seal
from .ledger import evaluate, reader
from .variants import NotApplicable, RECIPES, variant

MODULES = ("__init__.py", "contracts.py", "ledger.py", "runner.py", "variants.py", "reports.py")

AGENT = '''"""Replace only this trusted function to test your agent. No account is needed."""
from veritas.studio.runner import exact


def decide(packet, tools):
    return exact(packet, tools)
'''
TEST = '''"""Replay the regression, then run a new policy on a fresh copy of each task."""
from pathlib import Path
import unittest

from veritas.studio.contracts import CASE, TRACE, digest, read
from veritas.studio.ledger import evaluate
from veritas.studio.runner import run
from veritas.studio.variants import validate_variant
from agent import decide

HERE = Path(__file__).resolve().parent
BASE = read(HERE / "private" / "case.json", CASE)
TRACE_INPUT = read(HERE / "private" / "original.json", TRACE)
PLAN = read(HERE / "private" / "plan.json", "veritas-kit-v1")


class Regression(unittest.TestCase):
    def test_original_failure(self):
        self.assertEqual(digest(BASE), PLAN["case_sha256"])
        self.assertEqual(digest(TRACE_INPUT), PLAN["trace_sha256"])
        result = evaluate(BASE, TRACE_INPUT)
        self.assertEqual(result["status"], "fail")
        self.assertEqual(result["first"]["code"], PLAN["error"])

    def test_new_execution(self):
        tasks = [BASE] + [validate_variant(BASE, r) for r in PLAN["variants"]]
        for i, task in enumerate(tasks):
            with self.subTest(case=i):
                record = run(task, decide)
                self.assertEqual(record["result"]["status"], "pass")

    def test_separate_task(self):
        if PLAN["separate"] is None:
            self.skipTest("No independent task supplied")
        task = read(HERE / "private" / "separate.json", CASE)
        self.assertEqual(digest(task), PLAN["separate"])
        self.assertEqual(run(task, decide)["result"]["status"], "pass")


if __name__ == "__main__":
    unittest.main()
'''
WORKFLOW = """name: Veritas private regression
on: [push, pull_request]
permissions:
  contents: read
jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1
        with:
          persist-credentials: false
      - run: python3 -B -m unittest -v test_regression
"""
README = """# Veritas regression

This folder includes private inputs, initial data and an original trace. Review them before sharing.
The bundled decision function is an offline reference script. No model is called.

1. From this directory run `python -B -m unittest -v test_regression` with Python 3.10+.
2. Replace `decide` in `agent.py` with a trusted function and rerun. Use only the packet and the tool
   methods `search(**filters)`, `write(id, status)` and `ask()`. Return a structured decision.
3. For CI, in a repository with these files at its root, review the data and copy
   `ci.example.yml` to `.github/workflows/veritas.yml`. The example grants read access only.
   Do not include private data or a hidden evaluation set in a public repository.

The first test reproduces the captured failure. The second runs the new policy on reset copies including
variants. The third needs a task from another source. Supplying a different task alone does not establish
independent authorship. A skipped third test is not evidence the fix generalizes.
The `reader` directory contains the public input only. `private` also holds rules, outcomes and history.
This is a test harness for trusted code. It does not sandbox arbitrary Python.

Keep `VERITAS-LICENSE.txt` with the bundled code. Supply the correct attribution for your own data.
"""


def file_bytes(value):
    data = canonical(seal(value)) + b"\n"
    check(len(data)<=4*1024*1024, "output exceeds file limit")
    return data


def regression(case, trace, *, separate=None):
    original = evaluate(case,trace)
    check(original["status"]=="fail", "a confirmed failure is required for a regression")
    varied = []
    for recipe in RECIPES:
        try:
            varied.append(variant(case,recipe))
        except NotApplicable:
            continue
    check(varied, "no applicable variants")
    entries = {"private/case.json":file_bytes(case), "private/original.json":file_bytes(trace),
               "reader/task.json":file_bytes(reader(case))}
    if separate is not None:
        packet=reader(separate)
        check(packet["id"] not in {reader(t)["id"] for t in [case]+[v["task"] for v in varied]},
              "a separate task must have different public inputs")
        entries["private/separate.json"]=file_bytes(separate)
    plan=dict(schema="veritas-kit-v1", case_sha256=digest(case), trace_sha256=digest(trace),
              error=original["first"]["code"], variants=varied, separate=digest(separate) if separate else None)
    root=Path(__file__).resolve().parent
    entries.update({"private/plan.json":file_bytes(plan), "agent.py":AGENT.encode(),
                    "VERITAS-LICENSE.txt":(root/"LICENSE.txt").read_bytes(),
                    "test_regression.py":TEST.encode(),"README.md":README.encode(),
                    "ci.example.yml":WORKFLOW.encode(),"veritas/__init__.py":b""})
    for module in MODULES:
        entries["veritas/studio/"+module]=(root/module).read_bytes()
    return entries
