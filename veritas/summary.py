"""Counts for sharing. Build a small allowlist instead of redacting a full report."""

from __future__ import annotations

import json
from pathlib import Path

from .report import breakdown, summary_table

_EXPECTED = ("answer", "conflict", "unknown")
_PREDICTED = (*_EXPECTED, "abstain")
_CHANGES = ("fixed", "regressed", "new_unsafe", "resolved_unsafe")
_ERRORS = ("abstained", "missed_answer", "missed_conflict", "missed_unknown",
           "wrong_value", "wrong_unit", "missing_citations", "bad_citations")


def _name(index: int) -> str:
    return f"run-{index}"


def _counts(summary: dict) -> dict:
    if any(type(n) is not int or n < 0 for n in summary.values()):
        raise ValueError("invalid summary counts")
    return dict(summary)


def _deltas(changes: list[dict], *, grouped: bool = False) -> list[dict]:
    return [
        {"base": _name(1), "candidate": _name(i),
         **{key: diff[key] if grouped else len(diff[key]) for key in _CHANGES}}
        for i, diff in enumerate(changes, 2)
    ]


def _header(report: dict) -> dict:
    return {key: report[key] for key in ("version", "source", "track")}


def aggregate(report: dict) -> dict:
    """Summarize a freshly evaluated report without data, hashes or personal labels."""
    runs = []
    for i, run in enumerate(report["runs"], 1):
        matrix = {key: dict.fromkeys(_PREDICTED, 0) for key in _EXPECTED}
        errors = dict.fromkeys(_ERRORS, 0)
        for case in report["cases"]:
            item = run["items"][case["id"]]
            matrix[case["gold"]["status"]][item["prediction"]["status"]] += 1
            for error in item["errors"]:
                errors[error] += 1
        runs.append({"name": _name(i), "summary": _counts(run["summary"]),
                     "decisions": matrix, "errors": errors})
    return {"schema": "veritas-summary-v1", **_header(report),
            "runs": runs, "changes": _deltas(report["changes"])}


def grouped_counts(report: dict, by: str) -> dict:
    result = breakdown(report, by)
    groups = []
    for i, group in enumerate(result["groups"], 1):
        label = group["lang"] if by == "lang" else f"doc-{i}"
        runs = [{"name": _name(j), "summary": _counts(run["summary"])}
                for j, run in enumerate(group["runs"], 1)]
        groups.append({by: label, "runs": runs, "changes": _deltas(group["changes"], grouped=True)})
    return {"schema": "veritas-breakdown-v1", **_header(report), "by": by, "groups": groups}


def write_counts(folder: Path, report: dict) -> str:
    """Write and print counts only. Avoid per-case details in successful console output."""
    data = aggregate(report)
    (folder / "summary.json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n",
                                        encoding="utf-8", newline="\n")
    lines = [summary_table({"runs": data["runs"], "changes": []})]
    for diff in data["changes"]:
        lines.append(f"{diff['candidate']} vs {diff['base']}: "
                     f"{diff['fixed']} fixed, {diff['regressed']} regressed, "
                     f"{diff['new_unsafe']} newly unsafe, {diff['resolved_unsafe']} no longer unsafe")
    return "\n".join(lines)
