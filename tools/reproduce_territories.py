"""Rebuild the public Czech extracts, recount exact passes and optionally rerun the classifiers."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess

from veritas.cli import _new_output
from veritas.protocol import Study, digest, encoded, suites
from veritas.study_metrics import score, write_report
from veritas.study_plan import create
from veritas.study_review import write_review
from veritas.submission import Submission
from . import audit_territories, engine_030, study_run, territory_metrics
from .reproduce_study import _require, _verify_reader
from .territories import ARCHIVE, prepare

PLAN = "8391fbd93cff9127c56e99fe6d39b5fe5e67b19aeb7a8b57441721d812200019"
RECORDS = {
    "PLAN.sha256": "1605e5edf1fce108da0cfcee7a1af97ba2fec9269ae33b1f329db290856563a6",
    "RUNS.sha256": "d12cc16dbdc58198bc6f16bbceeccf9cac19f57c19ab198ff0cba07a9fd03c7d",
    "RESULTS.sha256": "7ade96da6a8a4e18950d62413a243cdeaeeae64d3f4a1d241194f7b778864bf6",
}


def _check_archive() -> dict:
    # Authenticate the lists against this checkout before using any filenames.
    for name, expected in RECORDS.items():
        raw = (ARCHIVE / name).read_bytes()
        _require(digest(raw) == expected, f"changed {name} in the Czech pilot")
        for line in raw.decode("ascii").splitlines():
            checksum, relative = line.split("  ")
            _require(digest((ARCHIVE / relative).read_bytes()) == checksum, f"changed {relative}")
    locked = json.loads((ARCHIVE / "freeze.json").read_bytes())
    _require(locked["plan_sha256"] == PLAN == digest((ARCHIVE / "plan.json").read_bytes()),
             "different original Territories-80 plan")
    for path, expected in locked["files"].items():
        source = engine_030.original(path, (ARCHIVE.parents[2] / path).read_bytes())
        _require(digest(source) == expected,
                 f"changed Territories-80 method or data in {path}")
    return locked


def _verify_scores(study, runs, report, cases, details, locked):
    development = [Study.create(suites("all")).references_sha256]
    rebuilt = create(study, [r.system for r in runs], development, None)
    # Recheck the original plan without labelling a later version as its author.
    rebuilt["version"] = locked["evaluator"]
    _require(digest(encoded(rebuilt) + b"\n") == PLAN, "reconstructed pilot plan differs")
    report["checked_development_sha256"] = development
    original = json.loads((ARCHIVE / "study.json").read_bytes())
    receipt = original.pop("plan")
    _require(receipt["sha256"] == PLAN and receipt["expected_digest_supplied"] is True
             and original.pop("version") == locked["evaluator"] == "0.3.0rc6",
             "wrong historical method or evaluator")
    _require(encoded(original) == encoded({k: v for k, v in report.items() if k != "version"}),
             "different study verdicts")
    _require(encoded(details) + b"\n" == (ARCHIVE / "territories.json").read_bytes(),
             "changed pilot scores")
    expected = digest(b"".join(encoded(row) + b"\n" for row in cases)) + "  cases.jsonl\n"
    _require(expected.encode() == (ARCHIVE / "CASES.sha256").read_bytes(), "changed per-request verdicts")
    _, reference = audit_territories.rebuild(ARCHIVE)
    equal = sorted(uid for uid, item in reference.items() if item["equal"])
    _require(equal == details["equal_value_conflict_ids"], "changed equal-value conflicts")
    for i, name in enumerate(study_run.READERS, 1):
        _, attempts = audit_territories._read(ARCHIVE / name, reference)
        result, passed = audit_territories.recount(reference, attempts)
        _require(result == details["runs"][i - 1] and
                 passed == {c["request"] for c in cases if c["run"] == i and c["passed"]},
                 f"separate recount disagrees for {name}")
    report["original_plan_sha256"] = PLAN


def reproduce(out: Path, *, rerun: bool = False) -> dict:
    locked = _check_archive()
    with _new_output(out) as folder:
        draw = folder / "draw"
        study = prepare(draw)
        packet = draw / "Territories-80.zip"
        _require(locked["requests_sha256"] == study.packet.sha256
                 and locked["references_sha256"] == study.references_sha256
                 and locked["task_sha256"] == digest(study.packet.instructions()),
                 "changed reader instructions or task")
        stage = draw / "packet"
        stage.mkdir()
        study.packet.write(stage)
        runs = []
        for name, record in zip(study_run.READERS, locked["inputs"], strict=True):
            inventory = (ARCHIVE / f"inputs-{name}.json").read_bytes()
            _require(record == dict(name=name, inventory_sha256=digest(inventory), files=len(json.loads(inventory))),
                     f"wrong historical input inventory for {name}")
            run = Submission.load(study.packet, ARCHIVE / name)
            _verify_reader(name, stage, run, record=ARCHIVE)
            runs.append(run)
        report, cases = score(study, runs)
        details = territory_metrics.analyze(study, cases, len(runs))
        _verify_scores(study, runs, report, cases, details, locked)
        write_report(folder, report, cases)
        territory_metrics.write(folder, details)
        write_review(folder, study, runs, report, cases, None, None)
        if rerun:
            study_run.run(packet, folder / "rerun", exposure="public")
            for name, archived in zip(study_run.READERS, runs, strict=True):
                fresh = Submission.load(study.packet, folder / "rerun" / name)
                _require(fresh.bytes() == archived.bytes()
                         and create(study, [fresh.system], [], None) == create(study, [archived.system], [], None),
                         f"fresh {name} output or reader differs from the first run")
    return details


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="new output directory")
    parser.add_argument("--rerun", action="store_true", help="compare all 160 fresh responses with the first attempts")
    args = parser.parse_args()
    try:
        scores = reproduce(args.out, rerun=args.rerun)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print("Verified the original plan and both first attempts against a separate recount.")
    if args.rerun:
        print("All 160 fresh replies match the archived bytes. This is a public replication.")
    for name, result in zip(study_run.READERS, scores["runs"], strict=True):
        c = result["counts"]
        print(f"{name} | {c['passed']}/80 exact | {c['equal_conflicts']}/16 equal-value conflicts | "
              f"{c['all_four']}/20 complete across dates and measures")
    print(args.out / "TERRITORIES.md")
    print(args.out / "review.html")


if __name__ == "__main__":
    main()
