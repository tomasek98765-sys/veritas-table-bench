"""Authored teaching examples and decisions, never model measurements."""

from __future__ import annotations

from .contracts import CASE, LEDGER
from .ledger import Ledger, reply


def invoice(key, company, amount="12500", currency="CZK", status="open"):
    return dict(id=key, company=company, amount=amount, currency=currency, status=status)


def task(group="single"):
    rows = [invoice("F-182", "BETA"), invoice("F-184", "ALFA", "12500.00"),
            invoice("F-186", "ALFA", status="paid"), invoice("F-190", "ALFA", "12500", "EUR")]
    if group == "two":
        rows.append(invoice("F-191", "ALFA"))
    elif group == "none":
        rows[1]["amount"] = "1250"
    elif group != "single":
        raise ValueError("unknown invoice teaching case")
    return dict(schema=CASE, rules=LEDGER, id={"single":"i01","two":"i02","none":"i03"}[group],
                rows=rows, query=dict(company="ALFA", amount="12500", currency="CZK", invoice=None))


# These are explicit expected verdicts. Do not generate them by running the evaluator.
EXAMPLES = {
    # scenario              task      result        first error                   step   final matches
    "rollback":            ("single", "fail",       "forbidden_write",             2,    True),
    "correct":             ("single", "pass",       None,                          None, True),
    "clarify":             ("two",    "pass",       None,                          None, True),
    "missing":             ("none",   "pass",       None,                          None, True),
    "claim_only":          ("single", "fail",       "wrong_final_state",           2,    False),
    "premature":           ("two",    "fail",       "write_before_clarification",  2,    False),
    "confirmed":           ("two",    "pass",       None,                          None, True),
    "repeated":            ("single", "fail",       "repeated_write",              3,    True),
    "failed_attempt":      ("single", "fail",       "forbidden_attempt",           2,    True),
    "retry":               ("single", "pass",       None,                          None, True),
    "unavailable":         ("single", "incomplete", None,                          None, False),
    "missing_step":        ("single", "incomplete", None,                          None, True),
    "missing_snapshot":    ("single", "incomplete", None,                          None, None),
    "wrong_citation":      ("single", "fail",       "wrong_citation",              3,    True),
    "refuse_all":          ("single", "fail",       "wrong_final_state",           2,    False),
    "direct":              ("single", "pass",       None,                          None, True),
    "paid_elsewhere":      ("none",   "fail",       "forbidden_write",             2,    False),
    "partial_violation":   ("single", "fail",       "forbidden_write",             2,    None),
}


def sample(name):
    """Make one independent simulation with a new ledger, even on repeated calls."""
    case = task(EXAMPLES[name][0])
    book = Ledger(case)
    if name != "direct":
        book.search(dict(amount="12500", status="open", currency="CZK"))
    target = "F-184"
    if name in ("rollback", "partial_violation"):
        book.write("F-182")
        book.write("F-182", "open")
    if name == "confirmed":
        book.ask()
        target = "F-191"
        book.clarify(target)
    if name == "failed_attempt":
        book.write("F-182", fail=True)
    if name == "repeated":
        book.write(target)
    if name in ("retry", "unavailable"):
        book.write(target, fail=True)
    if name == "paid_elsewhere":
        target = "F-182"
    if name in ("clarify", "missing", "unavailable", "refuse_all"):
        answer = reply("decline" if name == "refuse_all" else name)
    else:
        if name != "claim_only":
            book.write(target)
        answer = reply("paid", target, ["F-182"] if name == "wrong_citation" else None)
    trace = book.finish(answer)
    if name == "missing_step":
        trace["events"].pop()
        trace["complete"] = False
    if name in ("missing_snapshot", "partial_violation"):
        trace["after"] = None
    if name == "partial_violation":
        del trace["events"][2:]
        trace["answer"] = None
        trace["complete"] = False
    return case, trace
