"""Controlled counterfactuals. Predict each key change before grading the child."""
from __future__ import annotations

from copy import deepcopy

from .contracts import MAX_ROWS, check, digest
from .reference import verified
from .tables import SCALE, render, units
from .variants import applicable


RECIPES = ("reorder", "near_name", "same_value", "change_unit", "change_price",
           "new_source", "unrelated", "excluded_twin", "conflict", "blank")
VERSION = "table-variants-v1"
SCHEMA = "veritas-variant-v1"
WATCH = ("status", "value", "unit", "groups", "selected", "missing")


def _number(s, delta=1):
    return render(units(s, result=True) + delta * SCALE)


def _new_id(case):
    taken = {r["id"] for r in case["rows"] + case["links"]} | {case["query"]["match"]}
    return next(f"V{i:03d}" for i in range(1, MAX_ROWS + 3) if f"V{i:03d}" not in taken)


def _replace(seq, target, new):
    return [new if k == target else k for k in seq]


def variant(case, recipe):
    check(recipe in RECIPES, "unknown table transformation")
    old = verified(case)
    applicable(old["state"] == "ready", "correct the task before generating a variant")
    expected = {k: deepcopy(old[k]) for k in WATCH}
    child = deepcopy(case)
    q, rows = child["query"], child["rows"]
    op, selector = q["op"], q["selector"]
    targets = [r for r in rows if r["id"] in old["selected"]]
    allowed = [r for r in targets if r["id"] in old["groups"][0]]
    new = _new_id(case)
    if recipe == "reorder":
        applicable(len(rows) >= 2, "need two rows to reverse order")
        rows.reverse()
    elif recipe == "unrelated":
        other = next((r for r in rows if r["id"] not in old["selected"]), None)
        applicable(other, "no unrelated row")
        other["value"] = "0" if other["value"] is None or units(other["value"]) else "1"
    elif recipe == "new_source":
        applicable(allowed, "no data source to replace")
        source = allowed[0]["id"]
        allowed[0]["id"] = new
        if selector == "id":
            q["match"] = new
        if child["allow"] is not None:
            child["allow"] = _replace(child["allow"], source, new)
        for k in ("selected", "missing"):
            expected[k] = sorted(_replace(expected[k], source, new))
        expected["groups"] = sorted(sorted(_replace(g, source, new)) for g in old["groups"])
    else:
        applicable(old["status"] == "answer" and targets and op != "count" and not old["missing"],
                   "needs complete numeric observations")
        if recipe == "change_unit":
            new_unit = "EUR" if old["unit"] == "CZK" else "CZK" if old["unit"] == "EUR" else (
                "g" if old["unit"] == "kg" else "kg" if old["unit"] == "g" else "unit-B" if
                old["unit"] != "unit-B" else "unit-A")
            for r in targets:
                r["unit"] = new_unit
            expected["unit"] = new_unit
        elif recipe == "change_price":
            applicable(op != "range", "uniform price changes would leave the range unchanged")
            for r in targets:
                r["value"] = _number(r["value"])
                applicable(len(r["value"].split(".")[0].lstrip("-")) <= 18, "quantity overflow")
            expected["value"] = _number(old["value"], len(targets) if op == "sum" else 1)
        elif recipe == "blank":
            applicable(q["on_missing"] == "report" and (q["proof"] == "all" or op == "lookup"),
                       "enable reporting missing values with a stable proof set")
            for r in targets:
                r["value"] = None
            expected.update(status="missing", value=None, unit=None, missing=list(old["selected"]))
        else:
            applicable(len(rows) + len(child["links"]) < MAX_ROWS, "table is full")
            copy = dict(allowed[0], id=new)
            if recipe in ("near_name", "same_value"):
                applicable(selector != "all", "a distractor requires a filter")
                labels = {r["label"] for r in rows}
                if recipe == "near_name":
                    copy["label"] = copy["label"][:252] + " II"
                    applicable(copy["label"] not in labels, "near name already present")
                    copy["value"] = "0" if units(copy["value"]) else "1"
                else:
                    copy["label"] = next(f"Item {i}" for i in range(1, MAX_ROWS+2) if f"Item {i}" not in labels)
                copy["group"] = None
            else:
                applicable(selector != "id" and op == "lookup", "requires a lookup with repeatable matches")
                expected["selected"] = sorted(old["selected"] + [new])
                if recipe == "excluded_twin":
                    applicable(q["proof"] == "one", "choose a single witness")
                    child["exclude"].append(new)
                else:
                    applicable(q["on_conflict"] == "report", "enable reporting conflicts")
                    copy["value"] = "0" if units(copy["value"]) else "1"
                    if child["allow"] is not None:
                        child["allow"].append(new)
                    expected.update(status="conflict", value=None, unit=None,
                                    groups=sorted(sorted(g+[new]) for g in old["groups"]))
            rows.insert(0, copy)
    check(child != case, "no transformation")
    key = verified(child)
    check(key["state"] == "ready" and all(expected[k] == key[k] for k in WATCH),
          "unexpected change in table answer")
    return dict(schema=SCHEMA, generator=VERSION, recipe=recipe, parent_sha256=digest(case),
                task=child, key_sha256=digest(key), changed=[k for k in WATCH if expected[k] != old[k]])


def validate_variant(parent, record):
    check(type(record) is dict, "missing variant")
    generated = variant(parent, record.get("recipe"))
    check(digest(generated) == digest(record), "variant does not match the recorded recipe")
    return deepcopy(generated["task"])
