"""Pure Python grading adapter for Promptfoo. No file paths or services come from a response."""
from __future__ import annotations

from . import tables
from .contracts import CASE, ENVELOPE, PACKET, Invalid, canonical, check, fields, loads, unseal
from .projects import manual
from .reference import verified


def task_from_packet(value):
    """Validate the public packet rather than trusting a supplied answer key."""
    if type(value) is str:
        value = loads(value)
    check(type(value) is dict, "expected veritas_reader variable")
    if value.get("schema") == ENVELOPE:
        value = unseal(value, PACKET)
    fields(value, "schema rules id rows links query allow exclude")
    check(value["schema"] == PACKET, "wrong reader schema")
    case = dict(value, schema=CASE, id="promptfoo")
    check(canonical(tables.reader(case)) == canonical(value), "reader integrity mismatch")
    return case


def assess(case, output):
    """Raise for broken author input, return a grading result for submitted answers."""
    check(verified(case)["state"] == "ready", "blocked task is an authoring error")
    try:
        if type(output) is str:
            answer = manual(output)
        elif type(output) is dict and len(canonical(output)) <= 65536:
            answer = output
        else:
            answer = {}
    except (Invalid, UnicodeError):
        answer = {}
    r = tables.score(case, tables.response(case, answer, "recorded"))
    ok = r["status"] == "pass"
    values = {k: int(r[k] is True) for k in ("value_ok", "unit_ok", "citations_ok")}
    return {"pass": ok, "score": int(ok), "reason": "verified" if ok else r["first"]["code"],
            "named_scores": values}


def get_assert(output, context):
    """Promptfoo entry point using the public reader envelope in vars.veritas_reader."""
    check(type(context) is dict and type(context.get("vars")) is dict, "missing Promptfoo variables")
    return assess(task_from_packet(context["vars"].get("veritas_reader")), output)
