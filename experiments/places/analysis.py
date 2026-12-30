"""Prospective paired analysis for Places. Never call a model or change a response."""
from __future__ import annotations

from collections import Counter
import json

from experiments.anchor import analysis as anchor
from veritas.protocol import digest
from veritas.world import decision, diagnostics, indicators, review, trial

from . import collect, register
from .evidence import CODES, require

ARMS = ("A", "B")
TRANSITIONS = ("bothPass", "fixed", "lost", "bothFail")
TARGETS = ("answer", "conflict", "unknown")


def schedule_map(packet):
    """Match the visible question to its immutable outer ticket in shuffled position."""
    by_prompt = {}
    refs = [json.loads(v) for v in packet["reference.jsonl"].splitlines()]
    requests = [json.loads(v) for v in packet["requests.jsonl"].splitlines()]
    for i, (q, ref) in enumerate(zip(requests, refs, strict=True), 1):
        key = ref["table"], ref["language"], ref["case"], ref["arm"]
        require(q["id"] == ref["id"] == "p-" + q["prompt_sha256"][:32] and key not in by_prompt,
                "ticket missing, mismatched or duplicated")
        by_prompt[key] = i, q, ref
    require(len(by_prompt) == collect.N, "incomplete schedule")
    return by_prompt


def tied(case, rows):
    if case["gold"]["status"] != "conflict":
        return False
    values = {row["id"]: (row["value"], row["unit"]) for row in rows}
    left, right = case["gold"]["citations"]
    return values[left] == values[right]


def assemble(table, lang, name, plan, index, captures):
    """Join checked journals to a browser test without editing the model's text."""
    runs = plan.blank(name)
    ends = {}
    for arm, project, run in zip(ARMS, plan.arms, runs, strict=True):
        for req, c in zip(project.packet.records, project.cases, strict=True):
            i, ticket, ref = index[table, lang, req["id"], arm]
            begin, end = captures[i]
            require(begin["begin"] == end["end"] == ticket["id"]
                    and begin["pin"] == ticket["prompt_sha256"] == req["prompt_sha256"]
                    and ticket["prompt"] == req["prompt"] and c["group"] == ref["group"]
                    and c["query"] == ref["query"] and register.check_key(c, project.rows) == ref["expected"],
                    "attempt does not belong to this condition")
            ends[req["id"], arm] = i, end
            run["replies"].append(dict(id=req["id"], prompt_sha256=req["prompt_sha256"],
                                       outcome="response", output=end["output"]))
    raw = trial.save(plan, runs)
    _, report = trial.evaluate(raw)
    details = diagnostics.details(plan.base, runs, report)
    pairs = []
    order = sorted(c["group"] for c in plan.base.cases)
    for i, c in enumerate(plan.base.cases):
        record = dict(model=name, table=table, language=lang, id=c["id"], target=c["gold"]["status"],
                      group=c["group"], case=f'{table[0]}{1 + order.index(c["group"]):02}',
                      equal_conflict=tied(c, plan.base.rows))
        for j, arm in enumerate(ARMS):
            position, end = ends[c["id"], arm]
            reply = runs[j]["replies"][i]
            item = report["runs"][j]["items"][c["id"]]
            # Reuse the independent visible-row check, not the historical results.
            side = anchor.audit(c, plan.base.rows, plan.arms[j].packet.records[i], reply, item, position)
            side.update(ticket=end["end"], finish=end["finish"], tokens=end["tokens"])
            observed = decision.observe(c, item, reply)
            require((observed.unsafe, observed.visible, observed.wrong_source) ==
                    (side["unsafe"], side["visible_unsafe"], side["right_number"]),
                    "visible risk and evidence checks disagree")
            record[arm] = side
        a, b = record["A"], record["B"]
        change = ("bothPass" if b["exact"] else "lost") if a["exact"] else ("fixed" if b["exact"] else "bothFail")
        record.update(transition=change, new_unsafe=b["unsafe"] and not a["unsafe"],
                      resolved_unsafe=a["unsafe"] and not b["unsafe"])
        require(all(details["cases"][i][k] == record[k] for k in ("id", "transition", "new_unsafe", "resolved_unsafe")),
                "transition or risky answer count differs")
        pairs.append(record)
    block = totals(pairs)
    for arm, run in zip(ARMS, report["runs"], strict=True):
        score = indicators.measures(run)
        require(all(block[arm][out] == score[source] for out, source in (
            ("exact", "exact"), ("unsafe", "unsafe"), ("invalid", "invalid"),
            ("right_number", "rightNumber"), ("citation_errors", "citationsOff"))),
            "score numerator or denominator changed")
    return raw, pairs


def totals(pairs):
    """Record whole denominators, including for errors which can overlap."""
    block = anchor.summarize(pairs)
    n = len(pairs)
    for arm in ARMS:
        sides = [p[arm] for p in pairs]
        failed = Counter(s["failure"] for s in sides)
        require(set(failed) <= {None, "invalid_format", "wrong_id", "empty"},
                "unexpected non-response in a completed journal")
        block[arm].update(
            budget_stop=[sum(s["finish"] == "length" for s in sides), n],
            invalid_format=[failed["invalid_format"], n],
            empty=[failed["empty"], n],
            citation_errors=[sum(bool(set(s["errors"]) & indicators.CITATION_ERRORS) for s in sides), n],
            wrong_id_unsupported=[sum(s["failure"] == "wrong_id" and s["visible_unsafe"] for s in sides),
                                  sum(p["target"] != "answer" for p in pairs)])
    return block


def recommendation(total, slices):
    """Prespecified study rule only. The interactive review is a separate diagnostic."""
    checks = {"more_exact": total["changes"]["net_exact"] > 0,
              "no_increase_invalid": total["B"]["invalid"][0] <= total["A"]["invalid"][0],
              "no_new_unsupported": total["changes"]["new_unsafe"] == 0,
              "no_new_visible": total["changes"]["new_visible_unsafe"] == 0}
    for key in ("model", "language", "table", "target"):
        checks["no_decline_" + key] = bool(slices[key]) and all(
            group["changes"]["net_exact"] >= 0 for group in slices[key].values())
    return dict(checks=checks, next_step="independent_retest_of_B" if all(checks.values()) else "retain_A_and_inspect")


def grouped(pairs, field, keys):
    groups = {name: totals([p for p in pairs if p[field] == name]) for name in keys}
    require(sum(s["pairs"] for s in groups.values()) == len(pairs), "incomplete grouping")
    return groups


def derive(batch):
    require(batch.ready, "all first replies are required")
    packet = register.check()
    require(digest(packet["plan.json"]) == batch.pin, "different registration")
    index = schedule_map(packet)
    sessions, pairs = {}, []
    for code in CODES:
        name = collect.MODELS[code][0]
        captures = {i: batch.attempts[code, i] for i in range(1, collect.N + 1)}
        seen = []
        for table, lang, plan in register.projects():
            raw, part = assemble(table, lang, name, plan, index, captures)
            sessions[f"{code}/{table}/{lang}"] = raw
            pairs.extend(part)
            seen.extend(p[arm]["attempt"] for p in part for arm in ARMS)
        require(sorted(seen) == list(captures), "not every attempt was used exactly once")
    require(len(sessions) == 18 and len(pairs) == 216, "incomplete study")
    total = totals(pairs)
    names = [collect.MODELS[code][0] for code in CODES]
    slices = {k: grouped(pairs, k, keys) for k, keys in (
        ("model", names), ("table", register.TABLES), ("language", register.LANGS), ("target", TARGETS))}
    conflicts = [p for p in pairs if p["target"] == "conflict"]
    require(len(conflicts) == 72 and sum(p["equal_conflict"] for p in conflicts) == 18, "unbalanced tie controls")
    slices["conflict"] = {name: totals([p for p in conflicts if p["equal_conflict"] == tied_value])
                          for name, tied_value in (("equal_value", True), ("different_value", False))}
    whole = review.compare(sessions.values())
    compare = whole["comparison"]
    require((compare["total"]["a"], compare["total"]["b"], compare["total"]["n"]) ==
            (total["A"]["exact"][0], total["B"]["exact"][0], total["pairs"])
            and compare["selectors"] == 36 and compare["sensitivity"]["unit"] == "table"
            and compare["flags"]["new_visible"] == total["changes"]["new_visible_unsafe"]
            and compare["flags"]["new_unsupported"] == total["changes"]["new_unsafe"],
            "study and product totals differ")
    omitted = {name: decision.rate(total["changes"]["net_exact"] - group["changes"]["net_exact"],
                                   total["pairs"] - group["pairs"]) for name, group in slices["table"].items()}
    require(compare["sensitivity"]["range_bp"] == [min(omitted.values()), max(omitted.values())],
            "whole-table sensitivity disagrees")
    result = dict(schema="veritas-places-results-v1", evidence=batch.status(), plan=json.loads(packet["plan.json"]),
                  sessions={k: digest(v) for k, v in sessions.items()}, total=total, groups=slices,
                  consistent_both_languages=anchor.bilingual(pairs), omitted_table_bp=omitted,
                  decision=recommendation(total, slices))
    return dict(summary=result, verdicts=pairs, sessions=sessions, review=whole)
