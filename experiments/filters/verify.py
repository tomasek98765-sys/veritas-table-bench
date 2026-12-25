"""Rebuild Filters-756, reconcile every verdict and optionally replay the original local fits."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments.districts.collect import inventory
from tools import filtered_review
from veritas.cli import _new_output, main as veritas
from veritas.data import read_jsonl
from veritas.protocol import Study, encoded, read_file, suites
from veritas.study import example
from veritas.submission import Submission

from . import audit, audit_inputs, collect, prepare
from .audit_inputs import ROOT, check

FROZEN = ROOT / "frozen"
ORIGINAL = ROOT / "original"
RESULT = "21cb09ae675638ea5d6890c1bbe04246afd4558f5ed83172dbdd16077291e138"


def inputs(work):
    # The issued prompts, plan and assignment bytes are frozen. Regenerate all of them.
    fresh = work / "fresh"
    check(prepare.prepare(fresh) == audit_inputs.PINS, "changed Filters registration")

    def tree(folder):
        return {p.relative_to(folder): read_file(p) for p in folder.rglob("*") if p.is_file()}

    check(tree(fresh) == tree(FROZEN), "different registered inputs")
    return audit_inputs.audit()


def score(folder, roles, neural):
    path = folder / ("models" if neural else "rules")
    args = ["study", "score", "--suite", str(FROZEN / "suite"), "--packet", str(FROZEN / prepare.NAME),
            "--out", str(path), "--junit", "--changes"]
    if neural:
        _, pins = audit_inputs.registration(FROZEN)
        args.extend(["--plan", str(FROZEN / "plan.json"), "--plan-sha256", pins["plan"], "--html"])
        for earlier in prepare.PREVIOUS:
            args.extend(["--disjoint-from", earlier])
    for reader in roles:
        args.extend(["--run", str(ORIGINAL / reader)])
    check(veritas(args) == 0, "could not score the frozen task")
    return read_jsonl(path / "cases.jsonl"), json.loads(read_file(path / "study.json"))


def reconcile(folder, cases):
    study = Study.create(suites(str(FROZEN / "suite")))
    factors = json.loads(read_file(FROZEN / "factors.json"))
    values, results = {}, {}
    for neural, roles in ((True, audit.RECEIPTS), (False, audit.RULES)):
        details, summary = score(folder, roles, neural)
        for i, reader in enumerate(roles, 1):
            run = Submission.load(study.packet, ORIGINAL / reader)
            if not neural:
                check(example(study.packet, reader).bytes() == run.bytes(), "different deterministic control")
            dest = folder / reader
            dest.mkdir()
            rows = [c for c in details if c["run"] == i]
            report = filtered_review.write(dest, study, factors, run, rows, number=i)
            paired = read_jsonl(dest / "view-pairs.jsonl")
            source = inventory(collect.materials(reader)) if neural else None
            values[reader] = audit.verify(cases, reader, source, rows, report, paired)
            for k, v in report["all"]["counts"].items():
                if k != "repeated_conflict":
                    check(v == summary["runs"][i - 1]["counts"][k], "summary counts differ")
            results[reader] = report
    return dict(schema="veritas-filters-756-v1", assignment_pins_sha256=audit_inputs.PINS,
                example=audit.choose(cases, values), results=results)


def verify(out, *, inference=False):
    check(not out.resolve().is_relative_to(ROOT.parent), "keep verification output outside the experiments")
    with _new_output(out) as stage, TemporaryDirectory() as work:
        cases = inputs(Path(work))
        data = reconcile(stage, cases)
        raw = encoded(data) + b"\n"
        check(audit_inputs.sha(raw) == RESULT and raw == read_file(ROOT / "results.json"),
              "different archived Filters result")
        (stage / "results.json").write_bytes(raw)
        (stage / "CREDIT.txt").write_bytes(read_file(ROOT / "CREDIT.txt"))
        print("Matched all 1,512 model verdicts and 1,512 independent rule checks on 756 prompts.")
        if inference:
            target = Path(work) / "repeat"
            collect.collect(target)
            for reader in audit.OUTPUTS:
                name = Path("original") / reader / "responses.jsonl"
                check(read_file(target / name) == read_file(ROOT / name), "different replay for " + reader)
            print("Replayed both models and both deterministic controls byte for byte.")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--inference", action="store_true", help="repeat both models locally with NumPy 2.3.5")
    args = parser.parse_args()
    verify(**vars(args))
