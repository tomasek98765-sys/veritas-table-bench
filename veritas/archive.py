"""Recover raw predictions from a compatible offline report."""

from __future__ import annotations

import json
from pathlib import Path

from . import CLASSIC_VERSION
from .data import (
    FIELDS,
    Suite,
    _no_duplicates,
    _not_finite,
    _text,
    load_suite,
    validate_rows,
)
from .datasets import BUILTINS, generated_suite, resolve_suite, write_generated
from .ingest import check_for_generation, document_names
from .report import build_report

# Keep exact versions for both the CLI and the browser. A future format must
# be reviewed before it can be restored as a compatible report.
REPORT_VERSIONS = (
    "0.2.0",
    *(f"0.3.0.dev{number}" for number in range(1, 18)),
    *(f"0.3.0rc{number}" for number in range(1, 8)),
    "0.3.0",
    "0.4.0",
    "0.5.0",
    "0.6.0",
    "0.7.0",
    "0.8.0",
    "0.9.0",
    "1.0.0",
    "1.1.0",
    "1.2.0",
    "1.3.0",
    "1.4.0",
    "1.5.0",
    "1.6.0",
    "1.7.0",
    "1.8.0",
    CLASSIC_VERSION,
)


def _named(runs: object) -> dict[str, dict]:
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
    return by_name


def _select(by_name: dict[str, dict], run_name: str | None) -> dict:
    if run_name is None and len(by_name) == 1:
        return next(iter(by_name.values()))
    if not isinstance(run_name, str) or run_name not in by_name:
        choices = ", ".join(map(repr, by_name))
        reason = "multiple runs" if run_name is None else f"unknown run {run_name!r}"
        raise ValueError(f"{reason}, choose an exact name from {choices}")
    return by_name[run_name]


def _metadata(report: dict, source: str, track: str | None) -> str:
    if report.get("version") not in REPORT_VERSIONS:
        raise ValueError("missing or unsupported report version")
    declared = report.get("track")
    if declared not in ("text", "structured", "external"):
        raise ValueError("missing or invalid report track")
    if track is not None and declared != track:
        raise ValueError(f"report track mismatch, expected {track!r}, found {declared!r}")
    if report.get("source") != source:
        raise ValueError(f"report source mismatch, expected {source!r}")
    return declared


def _predictions(run: dict, suite: Suite) -> tuple[str, list[dict]]:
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
    return name, predictions


def _rebuild(report: dict, suite: Suite, runs: list[dict], track: str) -> dict:
    # Reuse the writer's validation and canonical hash. Stored scores and verdicts
    # are deliberately ignored, including when they disagree with predictions.
    fresh = build_report(suite, [_predictions(run, suite) for run in runs], track=track)
    for key in ("suite_sha256", "documents", "cases"):
        if report.get(key) != fresh[key]:
            raise ValueError(f"report field {key} does not match the current suite")
    return fresh


def _read(path: Path) -> dict:
    try:
        with path.open(encoding="utf-8-sig") as file:
            report = json.load(file, object_pairs_hook=_no_duplicates,
                               parse_constant=_not_finite)
        # Also reject escaped lone surrogates and overflowing JSON numbers.
        json.dumps(report, ensure_ascii=False, allow_nan=False).encode("utf-8")
        if not isinstance(report, dict) or not report:
            raise ValueError("expected a nonempty JSON report object")
        return report
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"{path}: {exc}") from exc


def read_run(path: Path, suite: Suite, *, track: str | None = None,
             run_name: str | None = None) -> tuple[str, str, list[dict]]:
    """Return the track, exact run name and predictions in suite order."""
    report = _read(path)
    try:
        declared = _metadata(report, suite.source, track)
        run = _select(_named(report.get("runs")), run_name)
        fresh = _rebuild(report, suite, [run], declared)
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from exc
    items = fresh["runs"][0]["items"]
    return declared, run["name"], [item["prediction"] for item in items.values()]


def _regenerate(report: dict, folder: Path) -> Suite:
    """Reconstruct a generated suite from data only, without accepting a stored key."""
    docs, cases = report.get("documents"), report.get("cases")
    if not isinstance(docs, dict) or not docs or not isinstance(cases, list) or not cases:
        raise ValueError("restore requires a full report with documents and cases")
    names = document_names(len(docs))
    if set(names) != docs.keys():
        raise ValueError("unrecognized documents, specify the original --suite")
    if any(isinstance(c, dict) and str(c.get("id", "")).startswith("w") for c in cases):
        raise ValueError("authored questions need the original --suite built with --cases")
    languages = set()
    for case in cases:
        if not isinstance(case, dict) or case.get("lang") not in ("cs", "en"):
            raise ValueError("invalid case language in report")
        languages.add(case["lang"])
    lang = "both" if len(languages) == 2 else next(iter(languages))
    # A prefix only selects the generator. _rebuild checks every field and the digest.
    if lang == "both" and str(cases[0].get("id", "")).startswith("b"):
        lang = "paired"
    documents = {}
    for name in names:
        rows = docs[name]
        if not isinstance(rows, list) or not all(isinstance(row, dict) and row.keys() == set(FIELDS)
                                                 for row in rows):
            raise ValueError(f"{name}: expected an array of table rows")
        checked = validate_rows(([row[k] for k in FIELDS] for row in rows), name)
        check_for_generation(checked, name)
        documents[name] = checked
    if len(cases) != sum(map(len, documents.values())) * 3 * len(languages):
        raise ValueError("unexpected number of generated cases")
    return generated_suite(folder, documents, lang)


def restore(path: Path, folder: Path, *, source: str, original: str | None,
            counts_only: bool) -> tuple[dict, str | None]:
    """Recover every run against a local original or a reproducible CSV generator."""
    report = _read(path / "report.json" if path.is_dir() else path)
    declared = _metadata(report, source, None)
    runs = list(_named(report.get("runs")).values())
    docs = report.get("documents")
    if not isinstance(docs, dict) or not docs:
        raise ValueError("the report does not include documents")
    # Never use a path from the archive. A match on table names is only a
    # candidate: all cases, references, rows and the digest must match below.
    suite = None
    if original is not None:
        suite = load_suite(resolve_suite(original), source)
    else:
        for name in BUILTINS:
            root = resolve_suite(name)
            if docs.keys() == {p.stem for p in (root / "documents").glob("*.csv")}:
                suite = load_suite(root, source)
                original = name
                break
    if suite is None:
        if source != "csv":
            raise ValueError("PDF restoration needs the original --suite")
        suite = _regenerate(report, folder / "suite")
    fresh = _rebuild(report, suite, runs, declared)
    if original is None and not counts_only:
        suite.root.mkdir()
        write_generated(suite)
    return fresh, original
