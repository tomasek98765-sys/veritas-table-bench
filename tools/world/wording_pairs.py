"""Retrospective paired analysis of the two published Signal-48 studies.

Run with python -BS -m tools.world.wording_pairs. No model or network is used.
"""
from __future__ import annotations

import json
from itertools import product

from veritas.protocol import digest, encoded
from . import recording

STYLES = ("direct", "excluded")
VERDICTS = ("neither", "excluded_only", "direct_only", "both")
EVIDENCE = {"bad_citations", "missing_citations"}


def _prompt(case):
    request = case["request"]
    body = request["prompt"]
    if digest(body.encode()) != request["prompt_sha256"] or request["id"] != case["item"]["id"]:
        raise ValueError("unverified reader request")
    prefix, data = body.rstrip("\n").rsplit("\n", 1)
    payload = json.loads(data)
    question, = payload.pop("questions")
    if question["id"] != request["id"] or question["question"] != case["item"]["question"]:
        raise ValueError("different recorded question")
    return prefix, payload


def matched(data):
    """Match only when the table, query and required evidence are identical."""
    cells = {}
    for case_id, case in data["cases"].items():
        item = case["item"]
        key = (case["topic"], item["lang"], item["gold"]["status"], case["style"])
        if key in cells or case_id != item["group"]:
            raise ValueError("duplicate or mislabelled prompt")
        cells[key] = case
    axes = list(product(sorted(data["topics"]), ("cs", "en"), ("answer", "conflict", "unknown")))
    if len(cells) != 48 or len(axes) != 24:
        raise ValueError("expected 48 prompts and 24 matched pairs")
    for topic, lang, outcome in axes:
        lookup = (topic, lang, outcome)
        if any(lookup + (style,) not in cells for style in STYLES):
            raise ValueError("incomplete pair")
        direct, excluded = [cells[lookup + (style,)] for style in STYLES]
        left, right = direct["item"], excluded["item"]
        a, b = _prompt(direct), _prompt(excluded)
        skip = excluded["excluded"]
        if (left["id"] == right["id"] or a != b or left["query"] != right["query"]
                or left["question"] == right["question"] or left["question"] not in right["question"]
                or direct["excluded"] is not None or not skip or skip not in right["question"]
                or skip not in {r["id"] for r in a[1]["rows"]} or skip in left["gold"]["citations"]
                or any(left["gold"][field] != right["gold"][field]
                       for field in ("status", "value", "unit", "citations"))):
            raise ValueError("wordings do not have the same underlying task")
        yield lookup, direct, excluded


def analyse(data):
    readers = list(data["modelOrder"])
    if len(set(readers)) != len(readers) or set(readers) != set(data["models"]) or len(readers) != 4:
        raise ValueError("expected the two published pairs")
    counts = {key: dict(model=data["models"][key]["name"], study=data["models"][key]["study"],
                        pairs=dict.fromkeys(VERDICTS, 0), lookups=0, citation_only=0, invalid=0,
                        changed=[]) for key in readers}
    cases = []
    for (topic, language, decision), direct, excluded in matched(data):
        ids = [row["item"]["group"] for row in (direct, excluded)]
        line = dict(topic=topic, language=language, decision=decision, cases=ids, outcomes={})
        for key in readers:
            tally = counts[key]
            replies = [case["replies"][key] for case in (direct, excluded)]
            for reply in replies:
                if type(reply["passed"]) is not bool or reply["passed"] != (
                        not reply["failure"] and not reply["errors"]):
                    raise ValueError("inconsistent recorded verdict")
                tally["invalid"] += int(bool(reply["failure"]))
                if decision == "answer":
                    tally["lookups"] += 1
                    errors = set(reply["errors"])
                    if not reply["failure"] and errors and errors <= EVIDENCE:
                        tally["citation_only"] += 1
            first, second = [reply["passed"] for reply in replies]
            result = VERDICTS[2 * first + second]
            line["outcomes"][key] = result
            tally["pairs"][result] += 1
            if first != second:
                tally["changed"].append(ids)
        cases.append(line)
    return dict(schema="veritas-signal48-wording-pairs-v1", analysis="retrospective",
                registered_studies=["constrained", "matched"], generated_replies=0,
                pairs=cases, readers=counts)


def main():
    result = analyse(recording.build())
    print(encoded(result).decode("utf-8"))


if __name__ == "__main__":
    main()
