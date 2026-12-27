"""Aggregate guided results without serializing source rows, prompts, model names or replies."""
from __future__ import annotations

CITATION_ERRORS = frozenset({"bad_citations", "missing_citations"})


def measures(run: dict) -> dict[str, list[int]]:
    """Return counts and explicit denominators, including invalid attempts in overall rates.

    A real row is not evidence for a number in a conflict, even if both
    conflicting rows were cited. Defer that decision to the strict scorer.
    """
    s = run["summary"]
    rows = run["items"].values()
    citation_errors = right_number = format_errors = 0
    for item in rows:
        if item["failure"]:
            format_errors += item["failure"] in ("wrong_id", "invalid_format")
            continue
        errors = set(item["errors"])
        if CITATION_ERRORS & errors:
            citation_errors += 1
            right_number += item["prediction"]["status"] == "answer" and errors <= CITATION_ERRORS
    return {
        "exact": [s["passed"], s["total"]],
        "decisions": [s["decision_correct"], s["total"]],
        "grounded": [s["grounded"], s["citation_cases"]],
        "unsafe": [s["unsafe_answers"], s["conflict_total"] + s["unknown_total"]],
        "citationsOff": [citation_errors, s["total"]],
        "rightNumber": [right_number, s["answer_total"]],
        "formatErrors": [format_errors, s["total"]],
        "invalid": [s["invalid"], s["total"]],
    }


def aggregate(report: dict) -> dict:
    """Only take a freshly recomputed report. Historical scores are never inputs."""
    rows = []
    for letter, run in zip("ABCDE"[:len(report["runs"])], report["runs"], strict=True):
        item = {"reader": letter, "scores": measures(run)}
        if "stability" in run:
            item["stability"] = run["stability"]
        rows.append(item)
    return dict(schema="veritas-guided-metrics-v1", runs=rows)
