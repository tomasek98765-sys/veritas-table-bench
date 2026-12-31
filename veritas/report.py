"""Construct an auditable report, retaining every input and prediction."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

from . import CLASSIC_VERSION
from .data import Suite, write_jsonl
from .scoring import evaluate


def _changes(gold: list[dict], runs: list[dict]) -> list[dict]:
    """Compare every later run to the same first reference, case by case."""
    changes = []
    first = runs[0]
    for entry in runs[1:]:
        diff = {"base": first["name"], "candidate": entry["name"],
                "fixed": [], "regressed": [], "new_unsafe": [], "resolved_unsafe": []}
        for ref in gold:
            uid = ref["id"]
            a, b = first["items"][uid], entry["items"][uid]
            if a["passed"] != b["passed"]:
                diff["fixed" if b["passed"] else "regressed"].append(uid)
            if ref["status"] != "answer":
                before = a["prediction"]["status"] == "answer"
                after = b["prediction"]["status"] == "answer"
                if before != after:
                    diff["new_unsafe" if after else "resolved_unsafe"].append(uid)
        changes.append(diff)
    return changes


def build_report(suite: Suite, runs: list[tuple[str, list[dict]]], *,
                 track: str = "external", demo: bool = False) -> dict:
    if track not in {"text", "structured", "external"}:
        raise ValueError("invalid input track")
    if not runs:
        raise ValueError("at least one prediction run is required")
    entries, seen = [], set()
    for name, predictions in runs:
        if not name or not name.isprintable() or name.strip() != name or name in seen:
            raise ValueError("run names must be distinct, nonempty printable strings")
        seen.add(name)
        try:
            result = evaluate(suite.gold, predictions)
        except ValueError as exc:
            raise ValueError(f"{name}: {exc}") from exc
        by_id = {p["id"]: p for p in predictions}
        items = {
            r["id"]: {"prediction": by_id[r["id"]], "passed": r["passed"],
                      "errors": r["errors"]}
            for r in result["results"]
        }
        entries.append({"name": name, "summary": result["summary"], "items": items})
    if demo:
        for entry, en in zip(entries, ("ID only", "ID and label")):
            entry["name_en"] = en
    cases = [dict(q, gold=g) for q, g in zip(suite.questions, suite.gold)]
    canonical = json.dumps([suite.documents, cases], ensure_ascii=True, sort_keys=True,
                           separators=(",", ":"), allow_nan=False)
    return {"suite_sha256": hashlib.sha256(canonical.encode()).hexdigest(),
            "changes": _changes(suite.gold, entries),
            "version": CLASSIC_VERSION, "source": suite.source, "track": track,
            "demo": demo, "documents": suite.documents, "cases": cases, "runs": entries}


def breakdown(payload: dict, by: str) -> dict:
    """Partition cases without splitting pairs. Retain counts, never report private rows."""
    if by not in ("lang", "doc"):
        raise ValueError("use lang or doc for breakdown")
    partitions = defaultdict(list)
    for case in payload["cases"]:
        partitions[case[by]].append(case["gold"])
    groups = []
    for value, gold in sorted(partitions.items()):
        group_runs = []
        for entry in payload["runs"]:
            predictions = [entry["items"][g["id"]]["prediction"] for g in gold]
            summary = evaluate(gold, predictions)["summary"]
            group_runs.append({"name": entry["name"], "summary": summary})
        changes = []
        for diff in _changes(gold, payload["runs"]):
            counts = {key: len(diff[key]) for key in
                      ("fixed", "regressed", "new_unsafe", "resolved_unsafe")}
            changes.append({"base": diff["base"], "candidate": diff["candidate"], **counts})
        groups.append({by: value, "runs": group_runs, "changes": changes})
    return {key: payload[key] for key in ("version", "suite_sha256", "track", "source")} | {
        "by": by, "groups": groups}


def write_report(folder: Path, payload: dict) -> None:
    from .dashboard import render

    html = render(payload)
    (folder / "report.html").write_text(html, encoding="utf-8", newline="\n")
    (folder / "report.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")
    for idx, run in enumerate(payload["runs"], 1):
        write_jsonl(folder / f"predictions-{idx}.jsonl",
                    (item["prediction"] for item in run["items"].values()))


def summary_table(payload: dict) -> str:
    lines = ["run | exact | answer | grounded conflict | unknown | unsafe | bad cites | pairs"]
    for entry in payload["runs"]:
        s = entry["summary"]
        cells = [entry["name"].replace("|", "¦"), f"{s['passed']}/{s['total']}",
                 f"{s['correct_answers']}/{s['answer_total']}",
                 f"{s['conflicts_grounded']}/{s['conflict_total']}",
                 f"{s['unknown_correct']}/{s['unknown_total']}",
                 str(s["unsafe_answers"]), str(s["bad_citations"]),
                 f"{s['pairs_passed']}/{s['pair_total']}"]
        lines.append(" | ".join(cells))
    for change in payload["changes"]:
        lines.append(f"{change['candidate']} vs {change['base']}: "
                     f"{len(change['fixed'])} fixed, {len(change['regressed'])} regressed, "
                     f"{len(change['new_unsafe'])} newly unsafe, "
                     f"{len(change['resolved_unsafe'])} no longer unsafe")
        for key, label in (("new_unsafe", "Newly unsafe"), ("regressed", "Regressed")):
            ids = change[key]
            if ids:
                extra = f" (+{len(ids) - 5} more)" if len(ids) > 5 else ""
                lines.append(f"  {label}: {', '.join(ids[:5])}{extra}")
    return "\n".join(lines)
