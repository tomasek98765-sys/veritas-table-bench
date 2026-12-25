"""Recover raw predictions from a compatible offline report."""

from __future__ import annotations

import json
from pathlib import Path

from . import __version__
from .data import Suite, _no_duplicates, _not_finite, _text
from .report import build_report


def _select(runs: object, run_name: str | None) -> dict:
    if not isinstance(runs, list) or not runs:
        raise ValueError("expected a nonempty list of runs")
    by_name = {}
    for run in runs:
        if not isinstance(run, dict) or not _text(run.get("name")):
            raise ValueError("expected a valid run name")
        name = run["name"]
        if name in by_name:
            raise ValueError(f"duplicate run name {name!r}")
        by_name[name] = run
    if run_name is None and len(runs) == 1:
        return runs[0]
    if not isinstance(run_name, str) or run_name not in by_name:
        choices = ", ".join(map(repr, by_name))
        reason = "multiple runs" if run_name is None else f"unknown run {run_name!r}"
        raise ValueError(f"{reason}, choose an exact name from {choices}")
    return by_name[run_name]


def _extract(report: dict, suite: Suite, track: str | None,
             run_name: str | None) -> tuple[str, str, list[dict]]:
    if not isinstance(report, dict):
        raise ValueError("expected a JSON report object")
    if report.get("version") not in ("0.2.0", "0.3.0.dev1", "0.3.0.dev2", "0.3.0.dev3",
                                     "0.3.0.dev4", "0.3.0.dev5", __version__):
        raise ValueError("missing or unsupported report version")
    declared = report.get("track")
    if declared not in ("text", "structured", "external"):
        raise ValueError("missing or invalid report track")
    if track is not None and declared != track:
        raise ValueError(f"report track mismatch, expected {track!r}, found {declared!r}")
    if report.get("source") != suite.source:
        raise ValueError(f"report source mismatch, expected {suite.source!r}")

    run = _select(report.get("runs"), run_name)
    name, items = run["name"], run.get("items")
    ids = [g["id"] for g in suite.gold]
    if not isinstance(items, dict) or items.keys() != set(ids):
        raise ValueError(f"{name!r}: item IDs do not match the suite")
    predictions = []
    for uid in ids:
        item = items[uid]
        prediction = item.get("prediction") if isinstance(item, dict) else None
        if not isinstance(prediction, dict) or prediction.get("id") != uid:
            raise ValueError(f"{name!r}: missing or mismatched prediction for {uid!r}")
        predictions.append(prediction)

    # Reuse the writer's validation and canonical hash. Stored scores and verdicts
    # are deliberately ignored, including when they disagree with predictions.
    fresh = build_report(suite, [(name, predictions)], track=declared)
    for key in ("suite_sha256", "documents", "cases"):
        if report.get(key) != fresh[key]:
            raise ValueError(f"report {key} does not match the current suite")
    return declared, name, predictions


def read_run(path: Path, suite: Suite, *, track: str | None = None,
             run_name: str | None = None) -> tuple[str, str, list[dict]]:
    """Return the track, exact run name and predictions in suite order."""
    try:
        with path.open(encoding="utf-8-sig") as file:
            report = json.load(file, object_pairs_hook=_no_duplicates,
                               parse_constant=_not_finite)
        # Also reject escaped lone surrogates and overflowing JSON numbers.
        json.dumps(report, ensure_ascii=False, allow_nan=False).encode("utf-8")
        return _extract(report, suite, track, run_name)
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"{path}: {exc}") from exc
