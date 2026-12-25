"""Audit the recorded Names replies from visible inputs, independently of the Veritas scorer."""

from __future__ import annotations

from collections import Counter
import json

from experiments.filters.audit import transcript
from experiments.signal48.audit import verdict
from .audit_inputs import CONTEXTS, FORMS, FROZEN, PINS, ROOT, audit, check, registration, sha, tables

OUTPUTS = {
    "window": "58d4d504c93705224a3d891f4d1d1010c778ff115b52f99bd0ed7e1eef0cd80a",
    "gru": "db82b013addc4d856019dcceafe4ed9f736d0ea01cfdd294a8b3a9ae70dd9d2e",
    "id": "745f5fc3bd4434f18df00af52c63f687810d8c6dcce10fd8906aaa81696948e6",
    "both": "e521435c46a031b64a31e0b5e99d8b1692a5034144dc27da192b24f40d3ccba7",
}
RECEIPTS = {
    "window": "4de3c09ce9075b21c5db0701eb0e6bf80abe332c465b9d0ae29a6f05ec752261",
    "gru": "89092514c08655a207705a775508586fb69cc1760f5d2660a36581768fe47e29",
}
RULES = {
    "id": "fbdb1f5a4b715ebacf5ecb30badfbd3b0ea4d958deae26753b06f68936f683d6",
    "both": "673a61655d727003dd5a99a5d8cffb8121afe8850d31ff31c72ab64607e9dec0",
}


def examine(case, text):
    metrics, extra, weak = verdict(case, text)
    reply = json.loads(text)
    gold = case["expected"]
    # Archived responses use integers written as decimal strings and one literal unit.
    # Dropping citations is a separate diagnostic and never repairs a reply.
    ignored = all(reply[k] == gold[k] for k in ("status", "value", "unit"))
    criterion = ("exact" if metrics["passed"] else "failed" if not ignored else
                 "citation_format" if metrics["invalid"] else "citation_set")
    item = dict(request=case["request"], case=case["case"], lang=case["lang"], target=case["target"],
                repeated_name=case["repeated_name"], context=case["context"], same=case["same"],
                expected=gold["status"], decision=reply["status"], value=reply["value"], unit=reply["unit"],
                cited=reply["citations"], criterion=criterion, passed=metrics["passed"],
                invalid=metrics["invalid"], abstained=metrics["abstained"], repeated=extra["repeated_citation"],
                unsupported=metrics["unsupported_number"], exact_set=metrics["citation_set_exact"],
                grounded_number=metrics["number_in_cited_row"])
    return item, metrics, weak


def counts(rows):
    fields = ("passed", "invalid", "abstained", "unsupported", "exact_set", "repeated", "grounded_number")
    return dict(n=len(rows), ignores_citations=sum(r["criterion"] != "failed" for r in rows),
                **{k: sum(r[k] for r in rows) for k in fields})


def grid(rows):
    result = {(r["target"], r["lang"], r["context"], r["same"]): r for r in rows}
    check(len(result) == len(rows) == 240, "unexpected comparison grid")
    return result


def same_numeric_answer(before, after):
    """The denominator includes failed local lookups, even though they cannot be events."""
    check(before["expected"] == "answer" and after["expected"] == "unknown", "wrong primary contrast")
    return (before["passed"] and after["unsupported"]
            and all(before[k] == after[k] for k in ("unit", "value", "cited")))


def primary(lookup, *, language=None, repeated=None):
    rows = []
    for (target, lang, context, same), before in lookup.items():
        if context != "local" or not same:
            continue
        if language is not None and lang != language:
            continue
        if repeated is not None and before["repeated_name"] != repeated:
            continue
        after = lookup[target, lang, "extended", True]
        rows.append((before, after))
    return dict(n=len(rows), local_exact=sum(a["passed"] for a, _ in rows),
                persisted=sum(same_numeric_answer(a, b) for a, b in rows),
                exact_unknown=sum(b["passed"] for _, b in rows),
                unsupported=sum(b["unsupported"] for _, b in rows))


def transitions(rows, before, after):
    """Pair the same target, language and selector, changing the visible table."""
    a, b = [{(r["target"], r["lang"], r["same"]): r for r in rows if r["context"] == key}
            for key in (before, after)]
    check(a.keys() == b.keys() and len(a) == 40, "unmatched table contexts")
    check(all(a[k]["expected"] == b[k]["expected"] for k in a), "changed reference status")
    table = Counter((a[k]["passed"], b[k]["passed"]) for k in a)
    return dict(n=len(a), both=table[True, True], lost=table[True, False],
                gained=table[False, True], neither=table[False, False])


def summarize(rows):
    lookup = grid(rows)
    return dict(all=counts(rows), primary=primary(lookup),
                by_language={lang: counts([r for r in rows if r["lang"] == lang]) for lang in FORMS},
                by_name={name: counts([r for r in rows if r["repeated_name"] == flag])
                         for name, flag in (("olesna", True), ("other", False))},
                primary_groups={f"{lang}_{name}": primary(lookup, language=lang, repeated=flag)
                                for lang in FORMS for name, flag in (("olesna", True), ("other", False))},
                decisions={k: counts([r for r in rows if r["expected"] == k])
                           for k in ("answer", "conflict", "unknown")},
                contexts={k: counts([r for r in rows if r["context"] == k]) for k in CONTEXTS},
                subsets={f"{lang}_{name}_{ctx}_{status}": counts(
                    [r for r in rows if (r["lang"], r["repeated_name"], r["context"], r["expected"])
                     == (lang, flag, ctx, status)]) for lang in FORMS
                         for name, flag in (("olesna", True), ("other", False)) for ctx in CONTEXTS
                         for status in ("answer", "conflict", "unknown")},
                extended_to_pooled=transitions(rows, "extended", "pooled"),
                complete_to_resolved=transitions(rows, "complete", "resolved"))


def examples(details):
    data = {reader: grid(details[reader]) for reader in RECEIPTS}
    candidates = []
    for t in tables()[0]:
        for lang in FORMS:
            before, after = [(t["code"], lang, context, True) for context in ("local", "extended")]
            affected = [k for k, view in data.items() if same_numeric_answer(view[before], view[after])]
            candidates.append(dict(affected=affected, local=data["window"][before]["request"],
                                   extended=data["window"][after]["request"]))
    # max retains the earliest source row, Czech first, even if the primary result is null.
    selected = max(candidates, key=lambda pair: len(pair["affected"]))
    conflict = data["window"]["531626", "cs", "across", False]
    return dict(primary=selected, conflict=conflict["request"])


def overlap(details):
    """Exploratory reader agreement, separated from changes within one model."""
    first, second = [grid(details[k]) for k in RECEIPTS]
    table = Counter((first[k]["passed"], second[k]["passed"]) for k in first)
    return dict(n=len(first), both=table[True, True], window_only=table[True, False],
                gru_only=table[False, True], neither=table[False, False])


def analyze(inventories=None, *, cases=None):
    if cases is None:
        cases = audit()
    plan, _ = registration(FROZEN)
    details, totals, diagnostics = {}, {}, {}
    root = ROOT / "original"
    for reader in OUTPUTS:
        files = None
        if reader in RECEIPTS:
            blob = (root / f"{reader}-receipt.json").read_bytes()
            check(sha(blob) == RECEIPTS[reader], "different reader receipt")
            files = json.loads(blob)["inputs"] if inventories is None else inventories[reader]
        replies = transcript(reader, cases, files, root, plan, OUTPUTS, RECEIPTS, RULES)
        rows, totals[reader], diagnostics[reader] = [], Counter(), {}
        for uid, text in replies.items():
            item, metrics, weak = examine(cases[uid], text)
            totals[reader].update(metrics)
            diagnostics[reader][uid] = sorted(weak)
            rows.append(item)
        details[reader] = rows
    out = dict(schema="veritas-names-240-v1", pins_sha256=PINS,
               results={reader: summarize(rows) for reader, rows in details.items()},
               examples=examples(details), overlap=overlap(details))
    return out, details, totals, diagnostics


if __name__ == "__main__":
    result = analyze()[0]
    for name, run in result["results"].items():
        print(name, run["all"], run["primary"])
    print(result["examples"], result["overlap"])
