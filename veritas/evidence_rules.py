"""Derive complete, alternative evidence groups from a closed input table.

This opt-in format is independent of the frozen one-row benchmark. An exclusion
limits the evidence a reply may cite. It never deletes a fact from the table.
"""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from itertools import combinations
import re

MAX_ROWS = 256
MAX_CHOICES = 4096
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
SCORES = ("count", "maximum", "argmax", "at_most", "duplicate")
OPERATIONS = ("lookup", "price", *SCORES, "join", "route")
QUERY = {
    "lookup": "code label year", "price": "plan day policy evidence also",
    "count": "group unit above output_unit evidence", "maximum": "group unit cap evidence",
    "argmax": "group unit output_unit", "at_most": "group unit limit", "duplicate": "group unit",
    "join": "label year", "route": "start end",
}
NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def string(value, field):
    require(isinstance(value, str) and 0 < len(value) <= 256 and value.isprintable()
            and value == value.strip(), f"{field} must be 1–256 printable characters without outer spaces")
    return value


def fields(obj, names, *, special=()):
    required = names.split()
    require(isinstance(obj, dict) and obj.keys() == set(required), f"expected exactly {names}")
    for key in required:
        if key not in special:
            string(obj[key], key)


def number(value):
    require(NUMBER.fullmatch(string(value, "number")), "use plain decimal strings with a decimal point")
    return Decimal(value)


def decimal_text(value):
    """Canonical spelling without context-dependent rounding."""
    if not value:
        return "0"
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def distinct(values, field):
    require(isinstance(values, list), f"{field} must be an array")
    for item in values:
        string(item, field)
    require(len(values) == len(set(values)), f"duplicate {field}")


def validate(case):
    fields(case, "id op rows query exclude", special=("rows", "query", "exclude"))
    op, rows, q = case["op"], case["rows"], case["query"]
    require(op in OPERATIONS, "unknown operation")
    require(isinstance(rows, list) and 0 < len(rows) <= MAX_ROWS, "use a table of 1–256 rows")
    fields(q, QUERY[op], special=("also", "cap"))
    if op == "price":
        require(q["policy"] in ("any", "first", "unique"), "unknown overlap policy")
        require(q["evidence"] in ("one", "all", "audit", "trace"), "unknown price evidence")
        require(q["day"] in DAYS and (q["also"] is None or q["also"] in DAYS), "unknown weekday")
        require(q["also"] is None or q["evidence"] == "one", "a second day requires a single witness")
        require(q["policy"] == "any" or q["evidence"] == "one", "use one winner with this policy")
    if op == "route":
        require(q["start"] != q["end"], "a route needs distinct endpoints")
    if op == "count":
        number(q["above"])
        require(q["evidence"] in ("contributors", "all"), "unknown count evidence")
    if op == "maximum":
        if q["cap"] is not None:
            number(q["cap"])
        require(q["evidence"] in ("one", "winners", "prove"), "unknown maximum evidence")
    if op == "at_most":
        number(q["limit"])
    entities = set()
    for row in rows:
        require(isinstance(row, dict), "expected a row object")
        if op == "lookup":
            fields(row, "id code label year value unit")
        elif op == "price":
            fields(row, "id plan days value unit", special=("days",))
            distinct(row["days"], "weekday")
            require(row["days"] and all(d in DAYS for d in row["days"]), "invalid weekdays")
        elif op in SCORES:
            fields(row, "id group entity value unit")
            key = row["group"], row["entity"]
            require(key not in entities, "only one observation per entity in a group")
            entities.add(key)
        elif op == "join":
            if row.get("table") == "places":
                fields(row, "id table code label")
            else:
                fields(row, "id table code year value unit")
                require(row["table"] == "ages", "unknown join table")
        else:
            fields(row, "id from to")
        if "value" in row:
            number(row["value"])
    ids = [row["id"] for row in rows]
    distinct(ids, "row ID")
    distinct(case["exclude"], "excluded ID")
    require(set(case["exclude"]) <= set(ids), "a citation exclusion must identify a real row")
    return rows, q


def _facts(rows, q, op):
    """Return (blocking reason, known result, iterable of (answer, unit, group))."""
    if op == "join":
        places = [r for r in rows if r["table"] == "places" and r["label"] == q["label"]]
        codes = {r["code"] for r in places}
        if len(codes) > 1 or any(r["table"] == "places" and r["code"] in codes and
                                 r["label"] != q["label"] for r in rows):
            return "ambiguous_identity", None, ()
        hits = [r for r in rows if r["table"] == "ages" and r["code"] in codes and r["year"] == q["year"]]
    elif op == "price":
        hits = [r for r in rows if r["plan"] == q["plan"] and q["day"] in r["days"]]
        if q["policy"] == "unique" and len(hits) > 1:
            return "non_unique_rule", None, ()
        if q["policy"] == "first":
            hits = hits[:1]
    else:
        hits = [r for r in rows if all(r[k] == v for k, v in q.items())]
        if not hits and any(r["code"] == q["code"] and r["year"] == q["year"] for r in rows) and any(
                r["label"] == q["label"] and r["year"] == q["year"] for r in rows):
            return "selector_conflict", None, ()
    facts = {(number(r["value"]), r["unit"]) for r in hits}
    if not hits:
        return "no_rule" if op == "price" else "no_match", None, ()
    if len(facts) != 1:
        return "ambiguous_price" if op == "price" else "conflicting_values", None, ()
    value, unit = facts.pop()
    answer = decimal_text(value), unit
    if op == "join":
        groups = ((a["id"], b["id"]) for a in places for b in hits if a["code"] == b["code"])
    elif op == "price" and q["evidence"] == "trace":
        return "selection_unobserved", answer, ()
    elif op == "price" and q["evidence"] in ("all", "audit"):
        groups = [tuple(r["id"] for r in hits)]
    else:
        groups = ((r["id"],) for r in hits if op != "price" or q["also"] is None or q["also"] in r["days"])
    return None, answer, ((*answer, ids) for ids in groups)


def _comparisons(rows, q, op):
    scores = [r for r in rows if r["group"] == q["group"]]
    if not scores:
        return "no_match", None, ()
    if any(r["unit"] != q["unit"] for r in scores):
        return "mixed_or_unexpected_units", None, ()
    values = {r["id"]: number(r["value"]) for r in scores}
    if op == "count":
        contributing = tuple(k for k, v in values.items() if v > number(q["above"]))
        group = contributing if q["evidence"] == "contributors" else tuple(values)
        answer = str(len(contributing)), q["output_unit"]
        return None, answer, [(*answer, group)]
    if op == "at_most":
        choices = ((decimal_text(v), q["unit"], (k,)) for k, v in values.items() if v <= number(q["limit"]))
        return None, None, choices
    if op == "duplicate":
        groups = defaultdict(list)
        for k, value in values.items():
            groups[value].append(k)
        choices = ((decimal_text(v), q["unit"], pair) for v, ids in groups.items() for pair in combinations(ids, 2))
        return None, None, choices
    maximum = max(values.values())
    winners = [r for r in scores if values[r["id"]] == maximum]
    if op == "argmax":
        return None, None, ((r["entity"], q["output_unit"], (r["id"],)) for r in winners)
    cap = None if q["cap"] is None else number(q["cap"])
    if cap is not None and maximum > cap:
        return "cap_violated", None, ()
    answer = decimal_text(maximum), q["unit"]
    if q["evidence"] == "prove" and maximum != cap:
        groups = [tuple(values)]
    elif q["evidence"] == "winners":
        groups = [tuple(r["id"] for r in winners)]
    else:
        groups = [(r["id"],) for r in winners]
    return None, answer, ((*answer, group) for group in groups)


def _routes(rows, q):
    """A closed, untimed graph. Each answer must use one connected two-leg path."""
    starts = [r for r in rows if r["from"] == q["start"] and r["to"] not in (q["start"], q["end"])]
    ends = [r for r in rows if r["to"] == q["end"]]
    return None, None, (("2", "legs", (a["id"], b["id"])) for a in starts for b in ends if a["to"] == b["from"])


def derive(case):
    """Return an explicit key. A blocked question is a design issue, never a reader error."""
    rows, q = validate(case)
    op = case["op"]
    if op in ("price", "lookup", "join"):
        reason, known, choices = _facts(rows, q, op)
    elif op in SCORES:
        reason, known, choices = _comparisons(rows, q, op)
    else:
        reason, known, choices = _routes(rows, q)
    excluded = set(case["exclude"])
    eligible, found = set(), False
    for value, unit, group in choices:
        found = True
        if not excluded.intersection(group):
            eligible.add((value, unit, tuple(sorted(group))))
            require(len(eligible) <= MAX_CHOICES, "too many evidence groups, narrow the question")
    if not eligible and not reason:
        reason = "no_permitted_citation" if found or known else "no_match"
    return dict(id=case["id"], op=op, state=reason or "ready", rows=sorted(r["id"] for r in rows),
                exclude=sorted(excluded), known=dict(value=known[0], unit=known[1]) if known else None,
                alternatives=[dict(value=v, unit=u, citations=list(g)) for v, u, g in sorted(eligible)])
