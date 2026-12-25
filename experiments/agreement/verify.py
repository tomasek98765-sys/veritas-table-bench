"""Verify the frozen screens and six archived keyed analyses. Standard library only."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from tools import agreement, agreement_review as review, review_run
from veritas.cli import _new_output
from veritas.protocol import digest, encoded, read_file, unpack
from veritas.study_metrics import score
from veritas.submission import Submission

from .audit import audit
from .screen import PROJECT, ROOT, TASKS

PINS = "e5d24b8b0257ef7186ad3e4edcbc9055b9b5cf39ada31194b16243f37c0c5493"
REPORTS = "0ef2b4f3c3a5ae72d6ba9863d5c881b8751414cedf00e2f7a991c029f5746e04"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def archive(name, study, runs):
    directory = PROJECT / TASKS[name][0]
    path = directory.parent / "results" if directory.name == "original" else directory
    saved = json.loads(read_file(path / "study.json"))
    report, cases = score(study, runs)
    for key in ("requests_sha256", "references_sha256", "runs", "changes"):
        require(encoded(report[key]) == encoded(saved[key]), f"{name} · different historical {key}")
    if directory.name == "original":
        cases_pin = digest(read_file(path / "cases.jsonl"))
    else:
        source = path / ("CHECKS.sha256" if name == "Wordings-5184" else "CASES.sha256")
        cases_pin, = [line.split()[0] for line in read_file(source).decode().splitlines()
                      if line.split()[-1] == "cases.jsonl"]
    require(digest(review._lines(cases)) == cases_pin, f"{name} · different original verdicts")
    return cases


def inputs(name, work):
    directory, first, second = TASKS[name]
    study, _, _ = review_run._trusted_task(name.lower(), work)
    runs = [Submission.load(study.packet, PROJECT / directory / key) for key in (first, second)]
    return study, runs


def examples(study, runs, rows):
    """Keep the original wording, both returns and all directly cited rows for every numeric miss."""
    refs = {study.ids[slug, r["id"]]: r for slug, suite in study.collection.items() for r in suite.gold}
    items = []
    for row, request in zip(rows, study.packet.records, strict=True):
        if not row["numeric_error"]:
            continue
        uid = row["request"]
        question, table = unpack(request)
        expected = refs[uid]
        raw = [run.responses[uid]["output"] for run in runs]
        reply, other = (json.loads(item) for item in raw)
        require(question["id"] == uid and reply == other and reply["id"] == uid,
                "example is not an exact match for both archived readers")
        code, = reply["citations"]
        cells = {entry["id"]: entry for entry in table}
        items.append({"id": uid, "lang": question["lang"], "question": question["question"],
                      "doc": question["doc"], "prompt_sha256": request["prompt_sha256"],
                      "error": row["numeric_error"], "one_id": row["one_id"], "raw": raw,
                      "cited": cells[code], "expected": expected["status"],
                      "required": [cells[k] for k in expected["citations"]]})
    return items


def task(name, pin, dest, saved):
    with TemporaryDirectory() as work:
        study, runs = inputs(name, Path(work))
        screened = review.compare(study, runs, saved / name if saved else None)
        summary, decisions, sha = screened
        require(pin == dict(requests_sha256=study.packet.sha256, run_sha256=summary["run_sha256"],
                            decisions_sha256=summary["decisions_sha256"], screen_sha256=sha),
                f"{name} · screen no longer matches the frozen comparison")
        cases = archive(name, study, runs)
        dest.mkdir()
        for filename, data in agreement.materialize(summary, decisions).items():
            (dest / filename).write_bytes(data)
        report = review.write(dest, study, runs, cases, screened)
        rows = [json.loads(line) for line in read_file(dest / "checks.jsonl").splitlines()]
        audit(study, runs, report, rows)
        (dest / "examples.json").write_bytes(encoded(examples(study, runs, rows)) + b"\n")
        values = report["counts"]["rules"]
        print(name, " · ".join(f"{key} {values[key]['both_wrong']}/{values[key]['retained']}"
                                for key in ("same_citations", "row_check", "numeric_row", "one_id")), flush=True)
        return report


def verify(out, saved=None):
    raw = read_file(ROOT / "screens.json")
    require(digest(raw) == PINS, "first-pass pins changed")
    pins = json.loads(raw)
    require(set(pins) == set(TASKS), "missing first-pass record")
    if saved:
        require(read_file(saved / "screens.json") == raw, "different first pass")
    if any(out.resolve().is_relative_to(p.resolve()) for p in (ROOT, saved) if p):
        raise ValueError("use a new folder outside the experiment and saved inputs")
    with _new_output(out) as dest:
        reports = {name: task(name, pins[name], dest / name, saved) for name in TASKS}
        (dest / "screens.json").write_bytes(raw)
        data = encoded(reports) + b"\n"
        require(data == read_file(ROOT / "reports.json") and digest(data) == REPORTS,
                "aggregate does not match the saved analysis")
        (dest / "reports.json").write_bytes(data)
    return reports


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--saved", type=Path, help="optionally compare a separate keyless first pass")
    verify(**vars(parser.parse_args()))
