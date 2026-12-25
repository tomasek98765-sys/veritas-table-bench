"""Compare decisions and evidence for unambiguous Czech/English query matches."""

from __future__ import annotations

from collections import defaultdict

from .data import key
from .scoring import _decimal

_OUTCOMES = ("both_passed", "cs_only", "en_only", "both_failed")
_FIELDS = ("status", "value", "unit", "citations")
_COUNTS = (*_OUTCOMES, "different", "same_failed", "unsafe_only_cs", "unsafe_only_en",
           *(field + "_changed" for field in _FIELDS))


def alignment(cases: list[dict]) -> dict:
    """Match within a document. Never pick an arbitrary translation among duplicates."""
    by_query = defaultdict(list)
    for i, c in enumerate(cases):
        query = c["query"]
        by_query[c["doc"], query["id"], key(query["label"])].append(i)
    pairs = []
    unmatched = ambiguous = 0
    for indices in by_query.values():
        if len({cases[i]["lang"] for i in indices}) == 1:
            unmatched += len(indices)
        elif len(indices) != 2:
            ambiguous += len(indices)
        else:
            pairs.append(sorted(indices, key=lambda i: cases[i]["lang"]))
    return {"pairs": pairs, "unmatched_cases": unmatched, "ambiguous_cases": ambiguous}


def _differences(a: dict, b: dict) -> list[str]:
    fields = []
    if a["status"] != b["status"]:
        fields.append("status")
    elif a["status"] == "answer":
        if _decimal(a["value"]) != _decimal(b["value"]):
            fields.append("value")
        if a["unit"].strip() != b["unit"].strip():
            fields.append("unit")
    if set(a["citations"]) != set(b["citations"]):
        fields.append("citations")
    return fields


def _run(cases: list[dict], pairs: list, entry: dict) -> dict:
    counts = dict.fromkeys(_COUNTS, 0)
    details = []
    for i, j in pairs:
        cs, en = cases[i], cases[j]
        left, right = entry["items"][cs["id"]], entry["items"][en["id"]]
        outcome = _OUTCOMES[(0 if left["passed"] else 2) + (0 if right["passed"] else 1)]
        a, b = left["prediction"], right["prediction"]
        changes = _differences(a, b)
        counts[outcome] += 1
        counts["different"] += bool(changes)
        counts["same_failed"] += not changes and outcome == "both_failed"
        for field in changes:
            counts[field + "_changed"] += 1
        unsafe = None
        if cs["gold"]["status"] != "answer" and (a["status"] == "answer") != (b["status"] == "answer"):
            unsafe = "cs" if a["status"] == "answer" else "en"
            counts["unsafe_only_" + unsafe] += 1
        details.append({"cs": cs["id"], "en": en["id"], "outcome": outcome,
                        "differences": changes, "unsafe_only": unsafe})
    return {"name": entry["name"], **counts, "pairs": details}


def diagnose(report: dict) -> dict:
    """Summarize a freshly scored report. The query key does not establish a translation."""
    cases = report["cases"]
    index = alignment(cases)
    pairs = index["pairs"]
    return {"schema": "veritas-languages-v1", "version": report["version"],
            "source": report["source"], "track": report["track"],
            "total": len(cases), "aligned": len(pairs),
            "unmatched_cases": index["unmatched_cases"], "ambiguous_cases": index["ambiguous_cases"],
            "runs": [_run(cases, pairs, r) for r in report["runs"]]}


def counts_only(result: dict) -> dict:
    keys = ("schema", "version", "source", "track", "total", "aligned", "unmatched_cases", "ambiguous_cases")
    return {**{k: result[k] for k in keys},
            "runs": [{"name": f"run-{i}", **{k: run[k] for k in _COUNTS}}
                     for i, run in enumerate(result["runs"], 1)]}


def summary(result: dict) -> str:
    """Use only the supplied view so anonymous output cannot disclose pair IDs."""
    lines = [f"CS/EN: {result['aligned']} matched queries, {result['unmatched_cases']} unmatched cases, "
             f"{result['ambiguous_cases']} ambiguous cases. See languages.json"]
    if not result["aligned"]:
        lines.append("  No comparable responses. Match one CS and one EN question by table, ID and label.")
        return "\n".join(lines)
    for run in result["runs"]:
        n = run["different"]
        differences = "1 response differs" if n == 1 else f"{n} responses differ"
        lines.append(f"  {run['name']} | correct in both {run['both_passed']} | "
                     f"{differences} | identical failures {run['same_failed']}")
        if not run["different"]:
            continue
        fields = ", ".join(f"{field} {run[field + '_changed']}" for field in _FIELDS)
        lines.append(f"    Changes: {fields} | unsafe only in CS {run['unsafe_only_cs']}, "
                     f"only in EN {run['unsafe_only_en']}")
        if "pairs" in run:
            shown = 0
            for pair in run["pairs"]:
                if pair["differences"]:
                    lines.append(f"    {pair['cs']} / {pair['en']} · {', '.join(pair['differences'])}")
                    shown += 1
                    if shown == 5:
                        break
            if run["different"] > shown:
                lines.append(f"    (+{run['different'] - shown} more)")
    return "\n".join(lines)
