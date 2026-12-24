"""Construct an auditable report, retaining every input and prediction."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import __version__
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
            "version": __version__, "source": suite.source, "track": track,
            "demo": demo, "documents": suite.documents, "cases": cases, "runs": entries}


def write_report(folder: Path, payload: dict) -> None:
    from .dashboard import render

    html = render(payload)
    (folder / "report.html").write_text(html, encoding="utf-8", newline="\n")
    (folder / "report.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8")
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
                     f"{len(change['new_unsafe'])} newly unsafe")
    return "\n".join(lines)
