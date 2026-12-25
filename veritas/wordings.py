"""Compare a reader's answers across phrasings of the same question in one language."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from . import STUDY_VERSION
from .data import key
from .languages import _differences
from .protocol import Study, encoded
from .submission import Submission, parse_reply


def group_requests(study: Study, required: int | None = None) -> dict:
    """Keep suites, documents and languages separate. Match the complete annotated query."""
    groups = defaultdict(list)
    for slug, data in study.collection.items():
        for question, ref in zip(data.questions, data.gold, strict=True):
            query = question["query"]
            identity = slug, question["doc"], question["lang"], query["id"], key(query["label"])
            groups[identity].append((study.ids[slug, question["id"]], ref["status"]))
    sizes = Counter(map(len, groups.values()))
    if required is not None:
        if required < 2:
            raise ValueError("--require-wordings needs a group size of at least 2")
        other = sum(n for size, n in sizes.items() if size != required)
        if other or not groups:
            raise ValueError(f"expected exactly {required} wordings of every query, {other} groups differ")
    matched = []
    for (slug, _, lang, _, _), entries in groups.items():
        if len(entries) == 1:
            continue
        if len({status for _, status in entries}) != 1:
            raise ValueError("expected the same decision across a query's wordings")
        matched.append({"suite": slug, "lang": lang, "status": entries[0][1],
                        "requests": sorted(uid for uid, _ in entries)})
    matched.sort(key=lambda g: g["requests"][0])
    return {"groups": matched, "singletons": sizes[1],
            "sizes": [{"size": size, "groups": n} for size, n in sorted(sizes.items())]}


def _measure(group: dict, run: Submission, verdicts: dict) -> tuple[dict, Counter]:
    records = [verdicts[uid] for uid in group["requests"]]
    n = len(records)
    correct = sum(d["passed"] for d in records)
    unsupported = sum(d["unsupported_number"] for d in records)
    invalid = sum(d["failure"] is not None for d in records)
    outcome = "all_passed" if correct == n else "some_passed" if correct else "none_passed"
    different = None
    if not invalid:
        replies = [parse_reply(run.responses[uid])[0] for uid in group["requests"]]
        different = any(_differences(replies[0], reply) for reply in replies[1:])
    details = {"passed": correct, "unsupported": unsupported, "invalid": invalid, "different": different}
    counts = Counter(groups=1, all_passed=0, some_passed=0, none_passed=0, questions=n,
                     passed=correct, comparable=int(not invalid), different=int(different is True),
                     same_failed=int(different is False and not correct),
                     invalid_groups=int(bool(invalid)), non_answer=int(group["status"] != "answer"),
                     any_unsupported=int(bool(unsupported)),
                     unsupported_and_passed=int(bool(unsupported and correct)))
    counts[outcome] = 1
    return details, counts


def analyze(study: Study, runs: list[Submission], cases: list[dict], index: dict) -> dict:
    """Use exact per-case verdicts. Invalid attempts fail and cannot demonstrate consistency."""
    result = {"schema": "veritas-wordings-v1", "version": STUDY_VERSION,
              "requests_sha256": study.packet.sha256, "references_sha256": study.references_sha256,
              "total": len(study.packet.records), **index, "runs": []}
    verdicts = defaultdict(dict)
    for case in cases:
        verdicts[case["run"]][case["request"]] = case
    for number, run in enumerate(runs, 1):
        counts = Counter()
        by_status, by_language = defaultdict(Counter), defaultdict(Counter)
        outcomes = []
        for group in index["groups"]:
            item, group_counts = _measure(group, run, verdicts[number])
            counts.update(group_counts)
            by_status[group["status"]].update(group_counts)
            by_language[group["lang"]].update(group_counts)
            outcomes.append(item)
        result["runs"].append({"run": number, "counts": dict(counts), "groups": outcomes,
                               "by_status": dict(by_status), "by_language": dict(by_language)})
    return result


def markdown(result: dict) -> str:
    lines = ["# Consistency across wordings", "",
             f"{len(result['groups'])} repeated queries. {result['singletons']} questions have no other wording.",
             "A group keeps the suite, document, language, case-sensitive ID and normalized full label fixed.",
             "The author must check that the question wording still has the same meaning.", ""]
    if result["groups"]:
        lines.extend(["| Run | All pass | Some pass | None pass | Different replies | "
                      "Same error | With invalid attempts | Any unsupported number | Also passed another wording |",
                      "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for entry in result["runs"]:
            c = entry["counts"]
            lines.append(f"| {entry['run']} | {c['all_passed']} | {c['some_passed']} | {c['none_passed']} | "
                         f"{c['different']}/{c['comparable']} | {c['same_failed']} | {c['invalid_groups']} | "
                         f"{c['any_unsupported']}/{c['non_answer']} | {c['unsupported_and_passed']} |")
        lines.extend(["", "The first three columns partition all repeated queries. Different replies and identical "
                      "failures require every attempt to be usable. Unsupported numbers are counted once per "
                      "conflict or missing-data group. The last column counts the subset that also passed at least once. "
                      "A zero denominator indicates no eligible group."])
    lines.extend(["", "Use the run numbers in study.json. Match request IDs in wordings.json to cases.jsonl.",
                  "All original attempts remain in the per-question scores.", ""])
    return "\n".join(lines)


def write(folder: Path, result: dict) -> None:
    (folder / "wordings.json").write_bytes(encoded(result) + b"\n")
    (folder / "WORDINGS.md").write_text(markdown(result), encoding="utf-8", newline="\n")
