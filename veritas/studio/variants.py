"""Deterministic, provenance-bearing transformations and an independent SQLite check."""

from __future__ import annotations

from copy import deepcopy
from decimal import Decimal
import sqlite3

from .contracts import MAX_ROWS, Invalid, check, digest, ident
from .ledger import matches, validate

RECIPES = ("reorder", "near_name", "wrong_unit", "equal_amount", "change_price",
           "new_source", "unrelated", "duplicate", "remove_match")
VERSION = "invoice-variants-v1"


class NotApplicable(Invalid):
    """The selected recipe cannot be applied to this table."""


def applicable(ok, message):
    if not ok:
        raise NotApplicable(message)


def reference(case):
    """Second calculation, using SQL and Decimal rather than the replay filter."""
    validate(case)
    q = case["query"]
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE invoices (id TEXT PRIMARY KEY, company TEXT, cents INTEGER, unit TEXT, state TEXT)")
        db.executemany("INSERT INTO invoices VALUES(?,?,?,?,?)", [
            (r["id"], r["company"], int(Decimal(r["amount"])*100), r["currency"], r["status"])
            for r in case["rows"]])
        sql = """SELECT id FROM invoices WHERE state='open' AND company=? AND unit=?
                 AND cents=? AND (? IS NULL OR id=?) ORDER BY id"""
        return [r[0] for r in db.execute(sql, (q["company"], q["currency"], int(Decimal(q["amount"])*100),
                                              q["invoice"], q["invoice"]))]
    finally:
        db.close()


def _next(case):
    used = {r["id"] for r in case["rows"]} | {case["query"]["invoice"]}
    return next(f"N-{i:03d}" for i in range(1, MAX_ROWS + 3) if f"N-{i:03d}" not in used)


def variant(case, recipe):
    check(recipe in RECIPES, "unknown transformation")
    old = reference(case)
    check(old == matches(case), "independent invoice checks disagree")
    out = deepcopy(case)
    rows, q = out["rows"], out["query"]
    by_id = {r["id"]:r for r in rows}
    selector = q["invoice"]
    expected = list(old)
    new_id = _next(case)
    if recipe == "reorder":
        applicable(len(rows) > 1, "not enough rows to reorder")
        rows.reverse()
    elif recipe == "unrelated":
        item = next((r for r in rows if r["id"] not in old and r["company"] != q["company"]), None)
        applicable(item is not None, "no unrelated company")
        item["amount"] = "0.01" if Decimal(item["amount"]) != Decimal("0.01") else "0.02"
    elif recipe == "change_price":
        applicable(old, "a price change requires a match")
        observed = {Decimal(r["amount"]) for r in rows}
        q["amount"] = next(str(n) for n in range(1, MAX_ROWS+2) if Decimal(n) not in observed)
        for key in old:
            by_id[key]["amount"] = q["amount"]
    elif recipe == "new_source":
        applicable(len(old)==1, "choose one invoice before replacing its ID")
        by_id[old[0]]["id"] = new_id
        if selector is not None:
            q["invoice"] = new_id
        expected = [new_id]
    elif recipe == "remove_match":
        applicable(old, "no match to close")
        for key in old:
            by_id[key]["status"] = "paid"
        expected = []
    else:
        applicable(len(rows)<MAX_ROWS, "table is full")
        added = dict(id=new_id, company=q["company"], amount=q["amount"], currency=q["currency"], status="open")
        if recipe == "near_name":
            added["company"] = q["company"][:126] + (" I" if not q["company"].endswith(" I") else " 1")
        elif recipe == "wrong_unit":
            added["currency"] = "EUR" if q["currency"]!="EUR" else "CZK"
        elif recipe == "equal_amount":
            added["company"] = "OMEGA" if q["company"]!="OMEGA" else "BETA"
        elif recipe == "duplicate":
            applicable(selector is None and old, "an ambiguity requires a match without a fixed invoice")
            expected = sorted(old+[new_id])
        rows.insert(0, added)
    source = digest(case)
    out["id"] = ident("v-" + digest([source, VERSION, recipe])[:24])
    observed = reference(out)
    check(observed == expected == matches(out), "transformation changed the wrong invoice")
    applicable(out["rows"] != case["rows"], "transformation has no effect")
    return dict(schema="veritas-variant-v1", parent_sha256=source, generator=VERSION, recipe=recipe,
                prior=old, expected=expected, changed=old!=expected, case_sha256=digest(out), task=out)


def validate_variant(case, record):
    check(type(record) is dict and record == variant(case, record.get("recipe")), "variant lineage mismatch")
    return record["task"]
