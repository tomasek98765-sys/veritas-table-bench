"""Recreate the registered study without modifying the original results."""

from __future__ import annotations

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from tools import evidence_checks
from veritas.cli import main as veritas
from veritas.data import load_suite
from veritas.protocol import Study, read_file
from veritas.submission import Submission
from . import audit, prepare
from .audit_inputs import ROOT, PINS, canon, check, lines, read_pins

SAVED = {"SUMMARY.md", "WORDINGS.md", "cases.jsonl", "changes.json", "study.json", "wordings.json"}


def same_files(left, right):
    def names(folder):
        return {p.relative_to(folder) for p in folder.rglob("*") if p.is_file()}

    check(names(left) == names(right), "incomplete registered inventory")
    for path in names(left):
        check(read_file(left / path) == read_file(right / path), "different bytes in " + str(path))


def verify(out: Path, *, inference=False):
    if out.exists() or out.is_symlink() or out.resolve().is_relative_to(ROOT):
        raise ValueError("use a new folder outside the experiment")
    frozen = ROOT / "frozen"
    pins = read_pins(frozen)
    with TemporaryDirectory() as tmp:
        rebuilt = Path(tmp) / "rebuilt"
        check(prepare.build(rebuilt) == PINS, "different registration")
        same_files(rebuilt, frozen)
        print("Matched the complete registered inventory and both assignments.")
        if inference:
            from .collect import collect
            runs = Path(tmp) / "replay"
            collect(rebuilt, runs, preflight=False)
            for name in audit.FILES:
                # The date in a replay manifest may differ. The exact answers must agree.
                path = Path("original") / name / "responses.jsonl"
                check(read_file(runs / path) == read_file(ROOT / path), "different recorded replies")
            print("Replayed all 1,152 archived replies with identical bytes.")

    args = ["study", "score", "--suite", str(frozen / "suite"), "--packet", str(frozen / "Districts-576.zip"),
            "--disjoint-from", "all", "--disjoint-from", str(prepare.SIGNAL / "frozen/suite"),
            "--require-wordings", "2", "--plan", str(frozen / "plan.json"), "--plan-sha256", pins["plan"],
            "--changes", "--junit", "--html", "--out", str(out)]
    for name in audit.FILES:
        args += ["--run", str(ROOT / "original" / name)]
    check(veritas(args) == 0, "could not score the frozen task")
    audited = audit.analyze(out)
    receipt = canon(audited) + b"\n"
    (out / "recount.json").write_bytes(receipt)
    for name in SAVED | {"recount.json"}:
        check(read_file(out / name) == read_file(ROOT / "results" / name), "different results in " + name)
    study = Study.create({"custom": load_suite(frozen / "suite")})
    cases = lines(out / "cases.jsonl")
    (out / "CREDIT.txt").write_bytes(read_file(frozen / "CREDIT.txt"))
    for number, name in enumerate(audit.FILES, 1):
        run = Submission.load(study.packet, ROOT / "original" / name)
        destination = out / "evidence" / name
        destination.mkdir(parents=True)
        counts = evidence_checks.write(destination, study, run, [c for c in cases if c["run"] == number],
                                       number=number)
        details = audited[name]["details"]
        check(counts["value_and_unit"] == details["answer_value_unit"]
              and counts["right_value_wrong_rows"] == details["right_number_unit_wrong_citations"]
              and counts["wrong_conflict_rows"] == details["conflict_right_decision_wrong_rows"]
              and counts["same_value_other_row"] == audited[name]["wrong_rows"]["same_age"],
              "public contribution checker disagrees with independent recount")
    print("All 1,152 individual verdicts and both sets of counts agreed.")
    print("JUnit counts reader errors. They remain part of the evidence.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--inference", action="store_true", help="repeat both models using NumPy 2.3.5")
    args = parser.parse_args()
    verify(args.out, inference=args.inference)
