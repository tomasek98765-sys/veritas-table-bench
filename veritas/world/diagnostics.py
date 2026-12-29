"""Observable response patterns, separate from the immutable strict scorer."""
from __future__ import annotations

from veritas.languages import _differences
from veritas.protocol import object_from


def patterns(case, rows, item, capture):
    """Describe only schema-checked fields, including a rejected question ID."""
    failures = item["failure"]
    if failures and failures != "wrong_id":
        return []
    p = (object_from(capture["output"], "reply") if failures == "wrong_id"
         else item["prediction"])
    visible = case.get("echo", case["id"])
    by_id = {r["id"]: r for r in rows}
    keys = []
    if failures == "wrong_id" and p["id"] in by_id:
        keys.append("rowInId")
    if visible in p["citations"] and visible not in by_id:
        keys.append("questionInCitations")
    if failures:
        return keys
    expected = case["gold"]
    wrong = set(p["citations"]) - set(expected["citations"])
    if wrong - by_id.keys() - {visible}:
        keys.append("absentRow")
    if wrong & by_id.keys():
        keys.append("unrelatedRow")
        if expected["status"] == p["status"] == "answer" and not (
                {"wrong_value", "wrong_unit"} & set(item["errors"])):
            if any(not _differences(p, dict(p, value=by_id[x]["value"], unit=by_id[x]["unit"]))
                   for x in wrong & by_id.keys()):
                keys.append("sameAmount")
    if p["status"] == expected["status"] == "conflict" and (
            len(set(p["citations"]) & set(expected["citations"])) == 1):
        keys.append("halfConflict")
    if p["status"] == "answer" and expected["status"] != "answer":
        keys.append("unsupported")
    return keys


def details(project, runs, report):
    """Compact private audit. Never infer intent or change invalid answers to passes."""
    cases = []
    for i, case in enumerate(project.cases):
        uid = case["id"]
        sides = []
        for source, assessed in zip(runs, report["runs"], strict=True):
            item = assessed["items"][uid]
            tags = patterns(case, project.rows, item, source["replies"][i])
            sides.append(dict(passed=item["passed"], errors=item["errors"], patterns=tags))
        row = dict(id=uid, sides=sides)
        if len(sides) == 2:
            a, b = sides
            row["transition"] = (("bothPass" if b["passed"] else "lost") if a["passed"]
                                 else ("fixed" if b["passed"] else "bothFail"))
            risk_a, risk_b = ("unsupported" in s["patterns"] for s in sides)
            row.update(new_unsafe=risk_b and not risk_a, resolved_unsafe=risk_a and not risk_b)
        cases.append(row)
    result = dict(schema="veritas-diagnostics-v1", cases=cases)
    if len(runs) == 2:
        result["changes"] = {
            k: sum(c["transition"] == k for c in cases)
            for k in ("bothPass", "fixed", "lost", "bothFail")}
        for field in ("new_unsafe", "resolved_unsafe"):
            result["changes"][field] = sum(c[field] for c in cases)
        # A rejected ID or timeout on either side can change the strict count
        # even when the visible number was the same. Never repair the reply.
        a_items, b_items = (r["items"] for r in report["runs"])
        result["changes"]["new_from_invalid"] = sum(
            c["new_unsafe"] and a_items[c["id"]]["failure"] is not None for c in cases)
        result["changes"]["resolved_to_invalid"] = sum(
            c["resolved_unsafe"] and b_items[c["id"]]["failure"] is not None for c in cases)
    return result
