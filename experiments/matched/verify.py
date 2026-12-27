"""Reproduce the two public Qwen2.5 Instruct results using the standard library only."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from experiments.constrained.verify import case_links, verify_journals
from experiments.gguf.prepare import FROZEN
from experiments.signal48.audit_inputs import audit
from veritas.cli import _new_output
from veritas.protocol import Study, digest, encoded, read_file, suites
from veritas.study_metrics import markdown, score
from veritas.study_plan import verify
from veritas.submission import Submission

from .reader import system

ROOT = Path(__file__).resolve().parent
ORIGINAL = ROOT / "original"
RESULTS = ROOT / "results"
PLAN = "a6a5bd40e639721fc00f23ea8cad1a7f4c12a90c6b1eb5b88c9fd602e7bf8739"
COMMIT = "1ed7dc8f43257166e463619e1adfaffb1dba216a"
RUNTIME = "c62fb33c90a3831a9fd5a30f050d58f298c8cdbd2862a476375e83047bfac5dc"
ORDER = ("small", "large")
LABELS = ("Qwen2.5-0.5B Q8_0", "Qwen2.5-1.5B Q8_0")
REGISTRATION = {
    "plan.json": PLAN,
    "pins.json": "8deaabb01e17c1afeb878aa0e44ed11e2bffd21f6de5bee92f72b7aad513a847",
    "PLAN.md": "90ac491d687855a90ec60f9db65a8cfbb17f4f400d0ea5e0ff21f778a16e3f05",
}
RECEIPTS = {
    "collection.json": "e15ab7c8704d007b28c9697121ca477413c1c47b66c66c16886db52511dc29cf",
    "large/responses.jsonl": "1485ede7c80ffa5fb19b5a2e1f668474c422569bda8140a58aead6307147a6b9",
    "large/run.json": "303f6404ac08bf74649963ad859ff6c07f8ba466350fa299b2785a135ba37a2a",
    "small/responses.jsonl": "50e5dd44d1a0db24cdab4ff36c873a0c493aeef276cc381c04cf295dc54555f0",
    "small/run.json": "97a6a6f1eb159cc578fdab11f15f2ca5fd7d07bc2a59860a0ff398633ee450e0",
}


def check_files(folder: Path, expected: dict[str, str]) -> None:
    """Compare the original bytes, including whitespace, with the published record."""
    for name, fingerprint in expected.items():
        if digest(read_file(folder / name)) != fingerprint:
            raise ValueError(f"{name} differs from the archived bytes")


def diagnostics(cases: list[dict], inputs: dict) -> dict:
    """Count weak checks on their actual denominators, including invalid attempts."""
    rows = {}
    for number, key in enumerate(ORDER, 1):
        group = [c for c in cases if c["run"] == number]
        if len(group) != 48 or {c["request"] for c in group} != set(inputs):
            raise ValueError("expected every first attempt exactly once")
        result = {}
        for status in ("answer", "conflict", "unknown"):
            selected = [c for c in group if inputs[c["request"]]["expected"]["status"] == status]
            if len(selected) != 16:
                raise ValueError("incomplete Signal-48 stratum")
            counts = dict(total=len(selected), exact=sum(c["passed"] for c in selected),
                          invalid=sum(c["failure"] is not None for c in selected),
                          supported_row_but_failed=sum("number_in_cited_row" in c["weak_checks_passed"]
                                                       and not c["passed"] for c in selected))
            if status == "answer":
                # When the decision matches, errors from the shared scorer separate value and evidence.
                counts["correct_number_and_unit_wrong_evidence"] = sum(
                    bool(c["errors"]) and set(c["errors"]) <= {"bad_citations", "missing_citations"}
                    for c in selected)
            else:
                counts["unsupported_number"] = sum(c["unsupported_number"] for c in selected)
            result[status] = counts
        rows[key] = result
    return rows


def calculate(original: Path = ORIGINAL) -> tuple[dict, dict[str, bytes]]:
    inputs = audit(FROZEN)
    task = Study.create(suites(str(FROZEN / "suite")))
    task.verify(FROZEN / "Signal-48.zip")
    check_files(ROOT / "planned", REGISTRATION)
    check_files(original, RECEIPTS)
    pins = json.loads(read_file(ROOT / "planned/pins.json"))
    runs = [Submission.load(task.packet, original / key) for key in ORDER]
    if json.loads(read_file(ROOT / "planned/plan.json"))["systems"] != [system(k) for k in ORDER]:
        raise ValueError("unexpected acquisition code or settings")
    development = [Study.create(suites("all")).references_sha256]
    receipt, checked = verify(ROOT / "planned/plan.json", PLAN, task, development, 2, runs)
    record = json.loads(read_file(original / "collection.json"))
    verify_journals(task, runs, record, pins=pins, plan=PLAN, commit=COMMIT, runtime=RUNTIME, order=ORDER)
    report, cases = score(task, runs)
    report.update(plan=receipt, checked_development_sha256=checked)
    files = {"study.json": encoded(report) + b"\n",
             "cases.jsonl": b"".join(encoded(case) + b"\n" for case in cases),
             "checks.json": encoded(diagnostics(cases, inputs)) + b"\n",
             "SUMMARY.md": markdown(report).encode(),
             "CASES.md": case_links(cases, runs, order=ORDER, labels=LABELS)}
    return report, files


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, help="optionally save the verified files in a new directory")
    args = parser.parse_args()
    report, files = calculate()
    for name, blob in files.items():
        if read_file(RESULTS / name) != blob:
            raise SystemExit(f"archived {name} differs from the replay")
    if args.out:
        with _new_output(args.out) as folder:
            for name, content in files.items():
                (folder / name).write_bytes(content)
    for result in report["runs"]:
        counts = result["counts"]
        print(result["manifest"]["system"]["model"], f"{counts['passed']}/{counts['total']} exact",
              f"{counts['invalid']} invalid")
    print("Both journals, 96 first attempts and five result files verified.")


if __name__ == "__main__":
    main()
