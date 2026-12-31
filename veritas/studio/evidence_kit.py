"""Turn a verified first response into a standalone test, retaining the original evidence."""

from __future__ import annotations

from pathlib import Path

from . import ledger, sessions, table_variants, tables, variants
from .contracts import LEDGER, TABLE, check, digest
from .kit import AGENT, MODULES, WORKFLOW, file_bytes
from .reference import verified

SUBSET = MODULES + ("tables.py", "table_variants.py", "reference.py", "sessions.py", "evidence_kit.py", "kit.py")

READER = '''"""Replace this trusted function with your own reader. No provider is called."""
from veritas.studio.contracts import CASE
from veritas.studio.reference import reference


def decide(packet):
    # This is the independent SQL reference solver, supplied as a wiring check.
    # Never report it as a new model run or evidence that a specific model was fixed.
    key = reference(dict(packet, id="input", schema=CASE))
    return dict(status=key["status"], value=key["value"], unit=key["unit"], citations=key["groups"][0])
'''

TEST = '''"""First reproduce the original failure. Then test the current replacement on separate inputs."""
import unittest
from pathlib import Path

from agent import decide
from veritas.studio import runner, tables
from veritas.studio.contracts import CASE, TABLE, canonical, digest, read
from veritas.studio.evidence_kit import check_failure, recipes, verify_transfer

HERE = Path(__file__).resolve().parent / "private"
BASE = read(HERE / "case.json", CASE)
EVIDENCE = read(HERE / "original.json")
PLAN = read(HERE / "plan.json", "veritas-evidence-test-v1")


class Regression(unittest.TestCase):
    def test_recorded_failure(self):
        self.assertEqual(digest(BASE), PLAN["case_sha256"])
        self.assertEqual(digest(EVIDENCE), PLAN["original_sha256"])
        first = check_failure(BASE, EVIDENCE)
        self.assertEqual(first, PLAN["first"])

    def check_replacement(self, task, controls):
        if task["rules"] == TABLE:
            output = decide(tables.reader(task))
            grade = tables.score(task, tables.response(task, output, "scripted"))
        else:
            grade = runner.run(task, decide, **controls)["result"]
        reason = grade["first"]["code"] if grade["first"] else grade["status"]
        self.assertEqual(grade["status"], "pass", reason)

    def test_replacement(self):
        controls = EVIDENCE.get("controls", {})
        children = recipes(BASE, controls)
        self.assertEqual(canonical(children), canonical(PLAN["variants"]))
        self.check_replacement(BASE, controls)
        for record in children:
            with self.subTest(recipe=record["recipe"]):
                self.check_replacement(record["task"], controls)

    def test_transfer(self):
        if PLAN["separate"] is None:
            self.skipTest("No separate input supplied. Transfer remains untested.")
        other = read(HERE / "separate.json", CASE)
        self.assertEqual(digest(other), PLAN["separate"])
        verify_transfer(BASE, PLAN["variants"], other)
        self.check_replacement(other, {})


if __name__ == "__main__":
    unittest.main()
'''

README = """# Local regression from an observed failure

Keep this directory private. It contains original user data, model output or manual evidence
and configuration. There is no live API connection. Run `python -BS -m unittest -v test_regression`
with Python 3.10+ and SQLite. A passing first test means the **original mistake is still
reproducible from the record**. It does not rerun or repair a model.

The bundled `agent.py` is a scripted wiring check. Replace only `decide` with your own trusted
function. A table reader receives a public packet and returns a structured answer. An invoice
agent receives a packet and disposable search, write and ask tools. The input is copied for
every test. A new execution of the replacement must pass on the original and the generated
variants. The base and its variants retain failure-injection settings when present. A broken
tool may make a definite pass impossible. An incomplete result never passes this check.

The transfer test runs on a separately supplied input without fault injection. It is skipped
when that input is absent. Choose a new source before tuning the replacement. Different inputs
alone do not establish independent authorship, and a passing script says nothing about a live
model. Store private data outside public repositories. Review the read-only example in
`ci.example.yml` before adding it to a private GitHub Actions workflow. No workflow is installed
automatically. Do not execute code from an untrusted kit.

Retain `VERITAS-LICENSE.txt` with the bundled code. Input data and recordings keep their
own terms. For tables derived from the Veritas development collection, keep the enclosed
collection credit with the data, outside the reader request. Supply any other applicable
credits separately.
"""


def check_failure(case, record):
    if record.get("schema") == sessions.SESSION:
        verdict = sessions.replay(case, record)
        check(record["reason"] not in sessions.UNAVAILABLE, "select an uninterrupted observation")
    else:
        check(case.get("rules") == TABLE and record.get("schema") == tables.ANSWER,
              "expected a table response or a complete session")
        check(verified(case)["state"] == "ready", "correct the task before exporting a test")
        verdict = tables.score(case, record)
    check(verdict["status"] == "fail" and verdict["first"], "expected a verified failure")
    return verdict["first"]


def recipes(case, controls):
    generator = table_variants if case["rules"] == TABLE else variants
    children = []
    for name in generator.RECIPES:
        try:
            item = generator.variant(case, name)
        except variants.NotApplicable:
            continue
        if controls.get("clarification") is not None:
            choices = ledger.matches(item["task"])
            if len(choices) < 2 or controls["clarification"] not in choices:
                continue
        children.append(item)
    check(children, "there are no applicable variations under these controls")
    return children


def _identity(task):
    """Also reject trivial permutations of identical public inputs."""
    packet = (tables if task["rules"] == TABLE else ledger).reader(task)
    del packet["id"]
    for k in ("rows", "links"):
        if k in packet:
            packet[k].sort(key=lambda row: row["id"])
    for k in ("allow", "exclude"):
        if packet.get(k):
            packet[k].sort()
    return digest(packet)


def verify_transfer(base, children, other):
    check(other.get("rules") == base["rules"] and base["rules"] in (TABLE, LEDGER),
          "transfer case requires the same rules")
    if other["rules"] == TABLE:
        check(verified(other)["state"] == "ready", "blocked transfer case")
    else:
        check(variants.reference(other) == ledger.matches(other), "invoice oracles disagree")
    check(_identity(other) not in {_identity(c) for c in [base]+[r["task"] for r in children]},
          "provide a separate input, not a known variant")


def evidence_test(case, record, *, separate=None):
    first = check_failure(case, record)
    varied = recipes(case, record.get("controls", {}))
    if separate is not None:
        verify_transfer(case, varied, separate)
    plan = dict(schema="veritas-evidence-test-v1", case_sha256=digest(case), original_sha256=digest(record),
                first=first, variants=varied, separate=digest(separate) if separate else None)
    root = Path(__file__).resolve().parent
    table = case["rules"] == TABLE
    packet = (tables if table else ledger).reader(case)
    files = {"private/case.json": file_bytes(case), "private/original.json": file_bytes(record),
             "reader/task.json": file_bytes(packet), "private/plan.json": file_bytes(plan),
             "agent.py": (READER if table else AGENT).encode(), "test_regression.py": TEST.encode(),
             "README.md": README.encode(), "ci.example.yml": WORKFLOW.encode(), "veritas/__init__.py": b""}
    files["VERITAS-LICENSE.txt"] = (root/"LICENSE.txt").read_bytes()
    if table:
        from .catalog import credit
        files["COLLECTION-CREDIT.txt"] = (
            "For data derived from the Studio development collection only.\n\n" + credit()
        ).encode("utf-8")
    if separate is not None:
        files["private/separate.json"] = file_bytes(separate)
    for name in SUBSET:
        files["veritas/studio/"+name] = (root/name).read_bytes()
    return files
