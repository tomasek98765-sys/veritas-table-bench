"""Replay all first replies, with a second tally derived from the visible tables.

The second tally shares Veritas' response parser, but computes its own matches,
decimal normalization, attribution and paired contrasts from the prompt rows.
It does not use sampled model output to choose or remove any questions.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from decimal import Decimal
import json

from veritas.protocol import encoded, digest
from veritas.submission import parse_reply
from veritas.world import guided, indicators
from .receipts import LETTERS, LANGS, PLAN, REGISTRATION, expect

AXES = {"order": ((0, 1), (2, 3)), "wording": ((0, 2), (1, 3))}
PAIRS = ("AB", "CD")


def truth(case, prompt):
    data = json.loads(prompt.splitlines()[-1])
    question, = data["questions"]
    selector = case["query"]
    expect(question["id"] == case["echo"] and question["question"] == case["question"]
           and question["lang"] == case["lang"], "prompt question mismatch")
    expect(all(value in case["question"] for value in selector.values()), "selector missing from prompt")
    left = next((r for r in data["rows"] if r["id"] == selector["id"]), None)
    right = next((r for r in data["rows"] if r["label"] == selector["label"]), None)
    if left is None or right is None:
        return "unknown", None, None, frozenset()
    if left != right:
        return "conflict", None, None, frozenset((left["id"], right["id"]))
    return "answer", Decimal(left["value"]), left["unit"], frozenset([left["id"]])


def fields(answer):
    if answer is None:
        return None
    status = answer["status"]
    amount = unit = None
    if status == "answer":
        amount = Decimal(answer["value"].replace("−", "-").replace(",", ".").strip())
        unit = answer["unit"].strip()
    return status, amount, unit, frozenset(answer["citations"])


def audit(project, replies, run):
    counts, errors, failures = Counter(), Counter(), Counter()
    # Supplementary breakdown of the pre-specified raw counts. The requested
    # status comes from the key, before seeing whether the reader answered.
    by_target = {k: dict(total=0, exact=0, invalid=0, unsafe=0) for k in ("answer", "conflict", "unknown")}
    groups = defaultdict(dict)
    for case, request, reply in zip(project.cases, project.packet.records, replies, strict=True):
        target = truth(case, request["prompt"])
        prediction, failure = parse_reply(dict(reply, id=case["echo"]))
        got = fields(prediction)
        passed = target == got
        item = run["items"][case["id"]]
        expect(fields(case["gold"]) == target, "selector truth does not match registered key")
        expect(item["passed"] == passed and item["failure"] == failure, "scorer and audit disagree")
        groups[case["echo"]][case["variant"]] = passed, got
        part = by_target[target[0]]
        part["total"] += 1
        part["exact"] += passed
        part["invalid"] += failure is not None
        counts["exact"] += passed
        errors.update(item["errors"])
        if failure:
            counts["formatErrors"] += failure in ("invalid_format", "wrong_id")
            counts["invalid"] += 1
            failures[failure] += 1
            continue
        same = target[0] == got[0]
        unsafe = target[0] != "answer" and got[0] == "answer"
        bad_evidence = target[-1] != got[-1] or (unsafe and bool(got[-1]))
        counts["decisions"] += same
        counts["grounded"] += same and bool(target[-1]) and not bad_evidence
        counts["unsafe"] += unsafe
        part["unsafe"] += unsafe
        counts["citationsOff"] += bad_evidence
        counts["rightNumber"] += target[0] == "answer" and target[:3] == got[:3] and bad_evidence
    expect(all(v["total"] == 16 for v in by_target.values()), "unbalanced targets")
    for metric in ("exact", "invalid", "unsafe"):
        expect(sum(v[metric] for v in by_target.values()) == counts[metric], "category totals differ")
    totals = {"exact": 48, "decisions": 48, "grounded": 32, "unsafe": 32, "citationsOff": 48,
              "rightNumber": 16, "invalid": 48, "formatErrors": 48}
    scores = {k: [counts[k], total] for k, total in totals.items()}
    expect(scores == indicators.measures(run), "different numerator or denominator")
    expect(len(groups) == 12 and all(set(g) == set(range(4)) for g in groups.values()), "missing variant")
    hist = Counter(sum(passed for passed, _ in group.values()) for group in groups.values())
    stability = dict(groups=12, all_passed=hist[4], none_passed=hist[0], mixed=12 - hist[0] - hist[4])
    for key, pairs in AXES.items():
        row = dict(total=24, gains=0, losses=0, changed=0, comparable=0)
        for group in groups.values():
            for a, b in pairs:
                (previous, left), (current, right) = group[a], group[b]
                if previous != current:
                    row["gains" if current else "losses"] += 1
                if left is not None and right is not None:
                    row["comparable"] += 1
                    row["changed"] += left != right
        stability[key] = row
    expect(stability == run["stability"], "different quartet or matched-pair counts")
    return dict(scores=scores, stability=stability, failures=dict(failures), errors=dict(errors), by_target=by_target)


def paired(left, right):
    counts = dict(both=0, only_first=0, only_second=0, neither=0)
    expect(left.keys() == right.keys(), "unaligned prompts")
    for key in left:
        a, b = left[key]["passed"], right[key]["passed"]
        counts["both" if a and b else "only_first" if a else "only_second" if b else "neither"] += 1
    return counts


def add(a, b):
    """Combine the two dependent language blocks as raw counts, never as new independent cases."""
    if isinstance(a, int):
        return a + b
    if isinstance(a, list):
        return [x + y for x, y in zip(a, b, strict=True)]
    return {k: add(a.get(k, 0), b.get(k, 0)) for k in sorted(a.keys() | b.keys())}


def case_links(project):
    """Match the demo across languages without changing any registered request ID or order."""
    selectors = sorted({c["selector"] for c in project.cases})
    links = {c["id"]: f'r{1 + 4 * selectors.index(c["selector"]) + c["variant"]:02d}'
             for c in project.cases}
    expect(len(links) == 48 and set(links.values()) == {f"r{i:02d}" for i in range(1, 49)},
           "duplicate or missing case link")
    return links


def replay(plan, projects, outputs, checksums):
    expect(sorted(outputs) == list(LETTERS) and all(len(v) == 96 for v in outputs.values()), "incomplete readers")
    summary = dict(schema="relay-48-results-v1", registration=REGISTRATION, plan_sha256=PLAN,
                   sources_sha256=digest(encoded(checksums)), readers={k: plan["models"][k][0] for k in LETTERS})
    sessions, verdicts = {}, []
    for pos, code in enumerate(LANGS):
        p = projects[code]
        readers = []
        for k in LETTERS:
            records = [dict(id=req["id"], outcome="response", output=outputs[k][pos * 48 + n],
                            prompt_sha256=req["prompt_sha256"]) for n, req in enumerate(p.packet.records)]
            readers.append(dict(name=summary["readers"][k], replies=records))
        raw = guided.save(p, "stress-all", readers)
        verified, detail = guided.evaluate(raw)
        expect(p.requests() == verified.requests(), "unable to reproduce session")
        sessions[code] = raw
        runs = dict(zip(LETTERS, detail["runs"], strict=True))
        measured = {k: audit(p, reader["replies"], runs[k]) for k, reader in zip(LETTERS, readers, strict=True)}
        matched = {pair: paired(runs[pair[0]]["items"], runs[pair[1]]["items"]) for pair in PAIRS}
        summary[code] = dict(models=measured, pairs=matched)
        links = case_links(p)
        for n, c in enumerate(p.cases):
            key = c["id"]
            items = {k: runs[k]["items"][key] for k in LETTERS}
            verdicts.append(dict(language=code, number=n + 1, case=links[key], id=key, echo=c["echo"],
                                 variant=c["variant"], target=c["gold"]["status"],
                                 readers={k: dict(passed=r["passed"], errors=r["errors"]) for k, r in items.items()}))
    summary["combined"] = add(summary["cs"], summary["en"])
    return summary, sessions, verdicts
