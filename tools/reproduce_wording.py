"""Verify the matched wording experiment and its overlap with the original depot study."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from veritas import wordings
from veritas.cli import _new_output
from veritas.dashboard import render
from veritas.data import load_suite, read_jsonl
from veritas.protocol import Study, digest, encoded, suites
from veritas.study_metrics import score, write_report
from veritas.submission import Submission
from . import evidence, reproduce_study, study_run, wording, wording_report
from .reproduce_study import _require, _verify_reader


def _checked_runs(draw: Path, primary: Path, study: Study) -> list[Submission]:
    original = Study.create({"custom": load_suite(primary / "draw" / "suite")})
    runs = []
    for name in study_run.READERS:
        old = Submission.load(original.packet, wording.FIRST / name)
        run = Submission.load(study.packet, wording.RECORD / name)
        _verify_reader(name, draw / "packet", run, record=wording.RECORD)
        _require(run.system == dict(old.system, exposure="public", date=run.system["date"]),
                 f"{name}: expected an unchanged reader and public exposure")
        _require(all(run.responses.get(uid) == record for uid, record in old.responses.items()),
                 f"{name}: the responses to the original requests changed")
        runs.append(run)
    return runs


def _verify_output(folder: Path, findings: dict, details: list[dict], analysis: dict) -> None:
    record = wording.RECORD
    original = json.loads((record / "study.json").read_bytes())
    # A newer evaluator can reproduce the same historical counts. Keep its
    # version in the new files and compare the verdicts at the recorded version.
    version = original["version"]
    _require(encoded(dict(findings, version=version)) == encoded(original), "wording study totals changed")
    write_report(folder, findings, details)
    wordings.write(folder, analysis)
    expected = digest(encoded(dict(analysis, version=version)) + b"\n") + "  wordings.json\n"
    expected += digest((folder / "cases.jsonl").read_bytes()) + "  cases.jsonl\n"
    _require(expected.encode() == (record / "CHECKS.sha256").read_bytes(), "wording group or case verdict changed")
    for file in ("SUMMARY.md", "WORDINGS.md"):
        _require((folder / file).read_bytes() == (record / file).read_bytes(), f"recorded {file} differs")


def reproduce(out: Path, *, rerun: bool = False, primary: Path | None = None) -> dict:
    """Return the original study report augmented by a separate public follow-up."""
    with _new_output(out) as folder, TemporaryDirectory() as tmp:
        if primary is None:
            primary = Path(tmp) / "original"
            reproduce_study.reproduce(primary)
        draw = folder / "draw"
        meta = wording.prepare(draw)
        _require(meta == json.loads((wording.RECORD / "draw.json").read_bytes()), "unregistered wording data")
        evidence.export(primary / "draw", draw, folder / "evidence")
        evidence.check_copy(folder / "evidence")
        study = Study.create({"custom": load_suite(draw / "suite")})
        index = wordings.group_requests(study, required=6)
        runs = _checked_runs(draw, primary, study)
        findings, cases = score(study, runs)
        findings["checked_development_sha256"] = [Study.create(suites("all")).references_sha256]
        analysis = wordings.analyze(study, runs, cases, index)
        _verify_output(folder, findings, cases, analysis)
        groups = read_jsonl(draw / "groups.jsonl")
        breakdown, view = wording_report.summarize(study, runs, cases, groups, analysis)
        (folder / "styles.json").write_bytes(encoded(breakdown) + b"\n")
        (folder / "BY_STYLE.md").write_text(wording_report.markdown(breakdown), encoding="utf-8", newline="\n")
        for name in ("styles.json", "BY_STYLE.md"):
            source = wording.RECORD / name
            _require((folder / name).read_bytes() == source.read_bytes(), f"recorded {name} differs")
        if rerun:
            study_run.run(draw / "packet", folder / "rerun", exposure="public")
            for name in study_run.READERS:
                file = Path(name) / "responses.jsonl"
                _require((folder / "rerun" / file).read_bytes() == (wording.RECORD / file).read_bytes(),
                         f"{name}: new responses differ from archived bytes")
        base = json.loads((primary / "report.json").read_bytes())
        _require(set(view["cases"]) == {q["id"] for q in base["cases"]}, "incorrect original question links")
        for q in base["cases"]:
            detail = view["cases"][q["id"]]
            _require(detail["questions"][detail["original"]] == q["question"], "original wording changed")
        base["study"]["wordings"] = view
        (folder / "WORDINGS.html").write_bytes(render(base).encode("utf-8"))
    return base


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--rerun", action="store_true", help="repeat all 10,368 local classifier replies")
    args = parser.parse_args()
    try:
        report = reproduce(args.out, rerun=args.rerun)
        print("Verified all 5,184 prompts, both runs, case and group scores and every original response.")
        if args.rerun:
            print("Both response files matched fresh inference byte for byte.")
        for reader, metrics in zip(report["runs"], report["study"]["wordings"]["runs"], strict=True):
            print(f"{reader['name']} | {metrics['all']}/{metrics['groups']} passed all six wordings | "
                  f"{metrics['unsafe']}/{metrics['eligible']} groups with an unsupported number")
        print(args.out / "WORDINGS.html")
    except (OSError, ValueError, csv.Error, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
