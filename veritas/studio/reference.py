"""Independent SQL selection and decimal arithmetic for the table-v1 answer key.

The primary implementation uses scaled integers and in-memory filters. This check
shares the schema, not selection, quantity parsing, rounding or proof construction.
It can catch implementation errors. It cannot certify the source or author intent.
"""

from __future__ import annotations

from contextlib import closing
from decimal import Context, Decimal, ROUND_HALF_EVEN, localcontext
import sqlite3

from .contracts import check, digest
from .tables import derive, validate


def _selection(case):
    q = case["query"]
    chosen = q["selector"]
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE facts (id TEXT PRIMARY KEY, label TEXT, grp TEXT, amount TEXT, unit TEXT, off_day TEXT)")
        db.executemany("INSERT INTO facts VALUES(?,?,?,?,?,?)",
                       [(r["id"], r["label"], r["group"], r["value"], r["unit"], r.get("except_on"))
                        for r in case["rows"]])
        evidence = []
        params = ()
        if chosen == "all":
            where = "1"
        elif chosen == "join":
            db.execute("CREATE TABLE mapping (id TEXT PRIMARY KEY, grp TEXT, label TEXT)")
            db.executemany("INSERT INTO mapping VALUES(?,?,?)",
                           [(r["id"], r["key"], r["label"]) for r in case["links"]])
            if db.execute("""SELECT 1 FROM mapping a, mapping b
                WHERE a.label=? AND ((a.label=b.label AND a.grp<>b.grp) OR
                                     (a.grp=b.grp AND a.label<>b.label)) LIMIT 1""", (q["match"],)).fetchone():
                return None, []
            evidence = [row[0] for row in db.execute(
                "SELECT id FROM mapping WHERE label=? ORDER BY id", (q["match"],))]
            where, params = "grp IN (SELECT grp FROM mapping WHERE label=?)", (q["match"],)
        else:
            where = {"label": "label=?", "id": "id=?", "group": "grp=?"}[chosen]
            params = (q["match"],)
        if "as_of" in q:
            where += " AND (off_day IS NULL OR off_day <> ?)"
            params += (q["as_of"],)
        return list(db.execute("SELECT id, amount, unit FROM facts WHERE " + where + " ORDER BY id", params)), evidence


def _spell(n):
    if n == 0:
        return "0"
    return format(n.normalize(), "f")


def reference(case):
    validate(case)
    q = case["query"]
    op, all_rows = q["op"], q["proof"] == "all"
    selected, links = _selection(case)
    ids = [r[0] for r in selected or ()]
    blanks = [k for k, s, _ in selected or () if s is None]

    def key(reason, status=None, value=None, unit=None, groups=None):
        return dict(schema="veritas-key-v1", case_sha256=digest(case), state=reason, status=status,
                    value=value, unit=unit, groups=sorted(groups or []), selected=ids, missing=blanks)

    if selected is None:
        return key("ambiguous_key")
    eligible = {x["id"] for x in case["rows"] + case["links"]}
    if case["allow"] is not None:
        eligible.intersection_update(case["allow"])
    eligible.difference_update(case["exclude"])

    def accept(proofs, status, value=None, unit=None):
        groups = []
        bridges = [[k] for k in links if k in eligible] if links else [[]]
        if not bridges:
            return key("no_permitted_proof")
        for proof in proofs:
            if eligible.issuperset(proof):
                groups.extend(sorted(proof + bridge) for bridge in bridges)
                if len(groups) > 4096:
                    return key("too_many_proofs")
        if not groups:
            return key("no_permitted_proof")
        return key("ready", status, value, unit, groups)

    if op == "count":
        return accept([ids], "answer", str(len(ids)), "rows")
    with localcontext(Context(prec=50, rounding=ROUND_HALF_EVEN)):
        values = {k: (Decimal(s), u) for k, s, u in selected if s is not None}
        if op != "lookup" and len({u for _, _, u in selected}) > 1:
            return key("mixed_units")
        if not values or (op != "lookup" and blanks):
            if q["on_missing"] == "block":
                return key("missing_value" if ids else "no_match")
            proofs = [ids] if all_rows or not ids else [[k] for k in blanks]
            return accept(proofs, "missing")
        if op == "lookup" and len(set(values.values())) > 1:
            if q["on_conflict"] == "block":
                return key("conflicting_values")
            pairs = ([a, b] for a in values for b in values if a < b and values[a] != values[b])
            return accept([ids] if all_rows else pairs, "conflict")
        numbers = [n for n, u in values.values()]
        total = sum(numbers)
        number = {
            "lookup": numbers[0], "minimum": min(numbers), "maximum": max(numbers),
            "sum": total, "range": max(numbers)-min(numbers),
            "mean": (total / len(numbers)).quantize(Decimal("0.000001")),
        }[op]
        unit = next(iter(values.values()))[1]
        witnesses = [[k] for k, pair in values.items() if pair[0] == number]
        return accept([ids] if all_rows else witnesses, "answer", _spell(number), unit)


def verified(case):
    key = derive(case)
    check(reference(case) == key, "table reference implementations disagree")
    return key
