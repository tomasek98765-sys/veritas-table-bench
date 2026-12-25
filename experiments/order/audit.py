"""Independent paired recount on the exact archived messages, including malformed JSON."""

from __future__ import annotations

from collections import Counter, defaultdict
import json

from experiments.filters.audit import count, transcript
from experiments.signal48.audit import verdict
from .audit_inputs import ROOT, base, check, registration

OUTPUTS = {
    "window": "02c6be16fcb474e57d02f437fac8983c6eef5eae15a83b1fb7695776e4c5b76b",
    "gru": "194a989ce427f10f901f513d4646baf03a7d97035683f52ac69b5abf7572d127",
    "both": "a1292747cf95152b3df6264ffbbb8ee76adb0f34dce75a905c8d1ea25e05fa99",
}
RECEIPTS = {
    "window": "6256397c03e3483f5cd70a06c7c064872a604a85a47635fbf535ede88910598d",
    "gru": "d6ec329b8a5786e4d902f3ffef107a63d9bfe37c51f1a6dac6586a688a239c39",
}
RULES = {"both": "1595fd75ddb9da536f3943a449fe99e4bdab93a880728cd90862445fb7ad1ed0"}


def examine(case, raw):
    try:
        p = json.loads(raw)
    except json.JSONDecodeError:
        item = dict(request=case["request"], passed=False, invalid=True, abstained=False,
                    unsupported_number=False, decision_correct=False, repeated_conflict=False)
        return item, set(), "malformed_json"
    metrics, extra, weak = verdict(dict(case, excluded=None), raw)
    reason = None
    if metrics["invalid"]:
        check(extra["repeated_citation"] and len(p["citations"]) == 2 and p["unit"] is p["value"] is None
              and p["status"] in ("unknown", "conflict"), "unrecognized invalidity in the pinned records")
        reason = "duplicate_" + p["status"]
    data = {k: metrics[k] for k in ("passed", "invalid", "abstained", "unsupported_number", "decision_correct")}
    return dict(data, request=case["request"], repeated_conflict=reason == "duplicate_conflict"), weak, reason


def classify(case):
    f = case["factors"]
    if f["target"] is None:
        return "control"
    query = case["query"]
    if query["id"] == f["anchor"]:
        field = "name"
    elif query["label"] == next(r["label"] for r in case["rows"] if r["id"] == f["anchor"]):
        field = "code"
    else:
        return "lookup" if case["expected"]["status"] == "answer" else "both_missing"
    return field + ("_conflict" if case["expected"]["status"] == "conflict" else "_missing")


def compare(cases, values, subset):
    orders = {"name": {}, "code": {}}
    for uid in subset:
        c = cases[uid]
        order = c["factors"]["first"]
        orders[order][c["parent"]] = values[uid]
    a, b = orders.values()
    check(a.keys() == b.keys() and len(a) * 2 == len(subset), "missing paired reply")
    na, nb = ({key for key, record in group.items() if record["passed"]} for group in (a, b))
    return dict(name=count(a.values()), code=count(b.values()), both=len(na & nb), neither=len(a.keys() - na - nb),
                name_only=len(na - nb), code_only=len(nb - na), difference=len(nb) - len(na))


def recount(cases, values, lang=None):
    subsets, ids = defaultdict(list), []
    for uid, case in cases.items():
        if lang is None or lang == case["lang"]:
            ids.append(uid)
            subsets[classify(case)].append(uid)
    check(len(subsets) == 7 and all(len(group) == (108 if lang else 216) for group in subsets.values()),
          "wrong number of matched controls or targets")
    return dict(combined=compare(cases, values, ids),
                by_condition={k: compare(cases, values, v) for k, v in subsets.items()})


def verify(cases, reader, inputs, scored, analysis, paired):
    plan, _ = registration(ROOT / "frozen")
    raw = transcript(reader, cases, inputs, ROOT / "original", plan, OUTPUTS, RECEIPTS, RULES)
    rows = {r["request"]: r for r in scored}
    check(len(scored) == len(cases) and rows.keys() == cases.keys(), "missing scored case")
    values, failures = {}, Counter()
    for uid, c in cases.items():
        obs, weak, reason = examine(c, raw[uid])
        saved = rows[uid]
        check(saved["case"] == c["case"] and saved["lang"] == c["lang"] and set(saved["weak_checks_passed"]) == weak
              and saved["passed"] == obs["passed"] and saved["unsupported_number"] == obs["unsupported_number"]
              and saved["failure"] == ("invalid_format" if obs["invalid"] else None), "different verdict " + uid)
        values[uid] = obs
        if reason:
            failures[reason] += 1
    check(analysis["all"] == recount(cases, values), "different paired totals")
    for lang in ("cs", "en"):
        check(analysis["by_language"][lang] == recount(cases, values, lang), "different language totals")
    seen = set()
    for row in paired:
        check(cases[row["name"]["request"]]["parent"] == cases[row["code"]["request"]]["parent"], "mixed pair")
        for first in ("code", "name"):
            uid = row[first]["request"]
            item, f = cases[uid], cases[uid]["factors"]
            check(uid not in seen and row[first] == values[uid] and item["lang"] == row["lang"]
                  and row["condition"] == classify(item) and f["first"] == first
                  and all(row[k] == f[k] for k in ("group", "target", "second")), "different matched pair")
            seen.add(uid)
    check(seen == set(cases), "incomplete comparison")
    return values, dict(failures)


def choose(cases, values):
    codes = [r["id"] for r in base.read_csv(base.ROOT / "municipalities.csv")]
    by_target = defaultdict(dict)
    for uid, case in cases.items():
        if case["lang"] == "en" and classify(case) == "name_missing":
            f = case["factors"]
            by_target[f["target"]][f["first"]] = uid
    check(len(by_target) == 54, "unexpected size of selection pool")
    for wanted in ((False, True), (True, False)):
        for code in codes[:-1]:
            ids = by_target[code]
            if tuple(values[ids[order]]["passed"] for order in ("name", "code")) == wanted:
                return ids
    return by_target["529737"]
