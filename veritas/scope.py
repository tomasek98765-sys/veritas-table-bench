"""Diagnostic for answers supported by a different document in the same suite.

Build from audited rows and active selectors. A match is observable evidence of
a coincidence, not proof of which document a reader used. Grading is unchanged.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal

from .data import key
from .scoring import _decimal

Amount = tuple[Decimal, str]


def _amount(item: dict) -> Amount:
    return _decimal(item["value"]), item["unit"].strip()


@dataclass
class _Group:
    cases: list[int] = field(default_factory=list)
    amounts: dict[Amount, list[tuple[int, int]]] = field(default_factory=lambda: defaultdict(list))


def _groups(report: dict) -> list[_Group]:
    docs = report.get("documents", {})
    if len(docs) < 2:
        return []
    groups: dict[tuple[str, str], _Group] = defaultdict(_Group)
    for i, doc in enumerate(sorted(docs)):
        for j, row in enumerate(docs[doc]):
            group = groups[row["id"], key(row["label"])]
            group.amounts[_amount(row)].append((i, j))
    for pos, case in enumerate(report["cases"]):
        query, gold = case["query"], case["gold"]
        group = groups.get((query["id"], key(query["label"])))
        # For an audited answer the current document contributes one amount.
        # On conflicts and unknowns, every matching row belongs elsewhere.
        if group and (gold["status"] != "answer" or len(group.amounts) > 1):
            group.cases.append(pos)
    return [g for g in groups.values() if g.cases]


def browser_index(report: dict) -> list:
    """Only integer offsets. Share each group of equivalent rows across all its cases."""
    return [[g.cases, list(g.amounts.values())] for g in _groups(report)]


def diagnose(report: dict, *, anonymous: bool = False) -> dict:
    """Count each failed case once, even if several other documents support it."""
    docs = sorted(report["documents"])
    candidates = {pos: g.amounts for g in _groups(report) for pos in g.cases}
    runs = []
    for i, run in enumerate(report["runs"], 1):
        counts = dict.fromkeys(("answer", "conflict", "unknown"), 0)
        matches = []
        for pos in sorted(candidates):
            case = report["cases"][pos]
            item = run["items"][case["id"]]
            pred = item["prediction"]
            if (item["passed"] or pred["status"] != "answer"
                    or pred["citations"] != [case["query"]["id"]]):
                continue
            offsets = candidates[pos].get(_amount(pred))
            if offsets:
                status = case["gold"]["status"]
                counts[status] += 1
                if not anonymous:
                    matches.append({"id": case["id"], "doc": case["doc"], "expected": status,
                                    "other_documents": [docs[n] for n, _ in offsets]})
        entry = {"name": f"run-{i}" if anonymous else run["name"],
                 "matched": sum(counts.values()), "by_expected": counts}
        if not anonymous:
            entry["cases"] = matches
        runs.append(entry)
    result = {"schema": "veritas-scope-v1", "version": report["version"],
              "source": report["source"], "track": report["track"], "total": len(report["cases"]),
              "with_alternative": len(candidates), "runs": runs}
    if not anonymous:
        result["suite_sha256"] = report["suite_sha256"]
    return result
