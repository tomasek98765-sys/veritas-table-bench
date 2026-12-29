"""Replay both conditions and cross-check decisions against the visible rows.

Model letters identify weight files. A and B inside each model identify
conditions. No output is rewritten or excluded, even when it fails parsing.
"""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
import json

from experiments.relay.analysis import fields
from veritas.data import key
from veritas.protocol import digest
from veritas.submission import parse_reply
from veritas.world import diagnostics, indicators, trial

from .receipts import ARMS, LANGS, MODELS, PLAN, REGISTRATION, TABLES, collect, expect

TARGETS = ("answer", "conflict", "unknown")
TRANSITIONS = ("bothPass", "fixed", "lost", "bothFail")


def aliases(table, plan):
    """Stable short selectors shared across languages, independent of responses."""
    groups = sorted({c["group"] for c in plan.base.cases})
    expect(table in TABLES and len(groups) == 12, "invalid selector set")
    return {group: f"{table[0]}{n:02}" for n, group in enumerate(groups, 1)}


def truth(c, prompt):
    data = json.loads(prompt.splitlines()[-1])
    question, = data["questions"]
    expect(question == {k: c[k] for k in ("doc", "lang", "question", "id")} and
           all(v in question["question"] for v in c["query"].values()), "selector changed")
    by_id = [r for r in data["rows"] if r["id"] == c["query"]["id"]]
    by_label = [r for r in data["rows"] if key(r["label"]) == key(c["query"]["label"])]
    expect(len(by_id) <= 1 and len(by_label) <= 1, "ambiguous source")
    if not by_id or not by_label:
        return "unknown", None, None, frozenset()
    a, b = by_id[0], by_label[0]
    if a["id"] != b["id"]:
        return "conflict", None, None, frozenset((a["id"], b["id"]))
    return "answer", Decimal(a["value"]), a["unit"], frozenset([a["id"]])


def audit(c, rows, req, reply, item, number):
    expected = truth(c, req["prompt"])
    prediction, failure = parse_reply(reply)
    got = fields(prediction)
    expect(expected == fields(c["gold"]) and item["passed"] == (got == expected) and
           item["failure"] == failure and item["prediction"] == prediction, "independent score differs")
    schema = failure in (None, "wrong_id")
    readable = json.loads(reply["output"]) if schema else None
    ids = {r["id"] for r in rows}
    row_in_id = failure == "wrong_id" and readable["id"] in ids
    question_in_citations = schema and c["id"] in readable["citations"] and c["id"] not in ids
    risk = expected[0] != "answer"
    unsafe = risk and got is not None and got[0] == "answer"
    visible_unsafe = risk and schema and readable["status"] == "answer"
    right_number = expected[0] == "answer" and got is not None and expected[:3] == got[:3] and expected != got
    flags = diagnostics.patterns(c, rows, item, reply)
    expect(row_in_id == ("rowInId" in flags) and question_in_citations == ("questionInCitations" in flags)
           and unsafe == ("unsupported" in flags), "evidence diagnosis differs")
    return dict(attempt=number, journal_line=2 * number, exact=expected == got, failure=failure,
                errors=item["errors"], patterns=flags, status=got[0] if got else None, schema=schema,
                row_in_id=row_in_id, question_in_citations=question_in_citations, unsafe=unsafe,
                visible_unsafe=visible_unsafe, right_number=right_number)


def session(table, code, model, plan, routing, responses):
    runs = plan.blank(collect.MODELS[model][0])
    for arm, p, run in zip(ARMS, plan.arms, runs, strict=True):
        for req in p.packet.records:
            n, original, _ = routing[req["id"], arm]
            expect(req["prompt_sha256"] == original["prompt_sha256"], "wrong matched condition")
            # Only the outer routing ticket changes. The model's output stays byte-for-byte identical.
            run["replies"].append(dict(id=req["id"], prompt_sha256=req["prompt_sha256"],
                                       outcome="response", output=responses[n - 1]))
    raw = trial.save(plan, runs)
    _, report = trial.evaluate(raw)
    details = diagnostics.details(plan.base, runs, report)
    links = aliases(table, plan)
    pairs = []
    for i, c in enumerate(plan.base.cases):
        record = dict(model=model, table=table, language=code, case=links[c["group"]], id=c["id"],
                      group=c["group"], target=c["gold"]["status"])
        for j, arm in enumerate(ARMS):
            number, _, _ = routing[c["id"], arm]
            record[arm] = audit(c, plan.base.rows, plan.arms[j].packet.records[i],
                                runs[j]["replies"][i], report["runs"][j]["items"][c["id"]], number)
        a, b = record["A"], record["B"]
        change = ("bothPass" if b["exact"] else "lost") if a["exact"] else ("fixed" if b["exact"] else "bothFail")
        record.update(transition=change, new_unsafe=b["unsafe"] and not a["unsafe"],
                      resolved_unsafe=a["unsafe"] and not b["unsafe"])
        expect(all(details["cases"][i][k] == record[k] for k in ("id", "transition", "new_unsafe", "resolved_unsafe")),
               "paired diagnoses differ")
        pairs.append(record)
    result = summarize(pairs)
    for arm, run in zip(ARMS, report["runs"], strict=True):
        scores = indicators.measures(run)
        expect(all(result[arm][out] == scores[src] for out, src in
                   (("exact", "exact"), ("unsafe", "unsafe"), ("invalid", "invalid"),
                    ("right_number", "rightNumber"))), "different numerator or denominator")
    return raw, pairs


def summarize(pairs):
    n = len(pairs)
    lookups = sum(c["target"] == "answer" for c in pairs)
    expect(n > 0, "missing matched pairs")
    changes = {k: sum(c["transition"] == k for c in pairs) for k in TRANSITIONS}
    changes.update(net_exact=changes["fixed"] - changes["lost"],
                   new_unsafe=sum(c["new_unsafe"] for c in pairs),
                   resolved_unsafe=sum(c["resolved_unsafe"] for c in pairs),
                   resolved_to_invalid=sum(c["resolved_unsafe"] and c["B"]["failure"] is not None for c in pairs),
                   new_visible_unsafe=sum(c["B"]["visible_unsafe"] and not c["A"]["visible_unsafe"] for c in pairs),
                   resolved_visible_unsafe=sum(c["A"]["visible_unsafe"] and not c["B"]["visible_unsafe"] for c in pairs))
    block = dict(pairs=n, changes=changes)
    for arm in ARMS:
        sides = [c[arm] for c in pairs]
        schema = sum(s["schema"] for s in sides)
        wrong = sum(s["failure"] == "wrong_id" for s in sides)
        nrow = sum(s["row_in_id"] for s in sides)
        block[arm] = dict(
            exact=[sum(s["exact"] for s in sides), n],
            invalid=[sum(s["failure"] is not None for s in sides), n],
            wrong_id=[wrong, n], schema=[schema, n],
            row_in_id=[nrow, schema], row_in_id_given_wrong=[nrow, wrong],
            question_in_citations=[sum(s["question_in_citations"] for s in sides), schema],
            both_patterns=[sum(s["row_in_id"] and s["question_in_citations"] for s in sides), schema],
            abstain=[sum(s["status"] == "abstain" for s in sides), n],
            right_number=[sum(s["right_number"] for s in sides), lookups],
            unsafe=[sum(s["unsafe"] for s in sides), n - lookups],
            visible_unsafe=[sum(s["visible_unsafe"] for s in sides), n - lookups])
    expect(sum(changes[k] for k in TRANSITIONS) == n and
           block["B"]["exact"][0] - block["A"]["exact"][0] == changes["net_exact"] and
           block["B"]["unsafe"][0] - block["A"]["unsafe"][0] ==
           changes["new_unsafe"] - changes["resolved_unsafe"], "inconsistent changes")
    return block


def bilingual(pairs):
    selectors = defaultdict(dict)
    for pair in pairs:
        block = selectors[pair["model"], pair["group"]]
        expect(pair["language"] not in block, "duplicate translation")
        block[pair["language"]] = pair
    for block in selectors.values():
        expect(set(block) == set(LANGS) and len({(p["case"], p["table"], p["target"]) for p in block.values()}) == 1,
               "unmatched translations")
    return {arm: [sum(all(p[arm]["exact"] for p in block.values()) for block in selectors.values()),
                  len(selectors)] for arm in ARMS}


def decision(total, models):
    conditions = dict(more_exact=total["changes"]["net_exact"] > 0,
                      no_model_loses=all(block["changes"]["net_exact"] >= 0 for block in models.values()),
                      no_new_unsafe=total["changes"]["new_unsafe"] == 0,
                      invalid_does_not_rise=total["B"]["invalid"][0] <= total["A"]["invalid"][0])
    return dict(conditions=conditions, recommend_default=all(conditions.values()))


def replay(projects, routing, outputs, checksums):
    sessions, verdicts = {}, []
    for model in MODELS:
        expect(len(outputs[model]) == 144, "each model needs 144 first responses")
        model_pairs = []
        for (table, code), plan in projects.items():
            raw, pairs = session(table, code, model, plan, routing, outputs[model])
            sessions[f"{model}/{table}/{code}"] = raw
            model_pairs.extend(pairs)
        expect(sorted(c[a]["attempt"] for a in ARMS for c in model_pairs) == list(range(1, 145)),
               "missing or reused response within model")
        verdicts.extend(model_pairs)
    expect(len(verdicts) == 360 and len(sessions) == 30 and len(bilingual(verdicts)) == 2, "incomplete study")
    result = dict(schema="anchor-72-results-v1", registration=REGISTRATION, plan_sha256=PLAN,
                  readers={k: collect.MODELS[k][0] for k in MODELS}, originals=checksums,
                  sessions={key: digest(data) for key, data in sessions.items()},
                  total=summarize(verdicts), bilingual=bilingual(verdicts))
    for field, categories in (("model", MODELS), ("table", TABLES), ("language", LANGS), ("target", TARGETS)):
        groups = {}
        for category in categories:
            sub = [v for v in verdicts if v[field] == category]
            expect(len(sub) * len(categories) == 360, "unbalanced stratum")
            groups[category] = summarize(sub)
            if field == "model":
                groups[category]["bilingual"] = bilingual(sub)
        result["by_" + field] = groups
    result["decision"] = decision(result["total"], result["by_model"])
    return dict(summary=result, verdicts=verdicts, sessions=sessions, checksums=checksums)
