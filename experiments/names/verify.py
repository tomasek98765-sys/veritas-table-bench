"""Verify Names first attempts with two scorers, optionally replaying the frozen readers."""

from __future__ import annotations

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments.cells.verify import reconcile, tree
from experiments.districts.collect import inventory
from tools import fresh_study
from veritas.cli import _new_output
from veritas.data import read_jsonl
from veritas.protocol import Study, encoded, read_file, suites
from veritas.study import example
from veritas.study_metrics import score, write_report
from veritas.submission import Submission

from . import audit, collect, prepare
from .audit_inputs import FROZEN, ROOT, PINS, check, registration, sha

FIRST = ROOT / "original"
RESULT = "19eb7925ddb778d52d79d2b0842741e4acd5247eb61e915790cd216f89fe15dd"


def reproduce(out):
    _, pins = registration(FROZEN)
    inputs = {k: inventory(collect.materials(k)) for k in audit.RECEIPTS}
    data, details, totals, diagnostics = audit.analyze(inputs)
    models = out / "models"
    report = fresh_study.verify(FROZEN / "suite", FROZEN / "registration", pins["registration"],
                                submissions=[FIRST / reader for reader in audit.RECEIPTS],
                                out=models, html=True, compare_checks=True)
    records = read_jsonl(models / "cases.jsonl")
    pairs = read_jsonl(models / "criteria/pairs.jsonl")
    criteria = {row["request"]: row for row in pairs}
    check(len(criteria) == len(pairs) == 240 and len(records) == 480, "wrong comparison coverage")
    for i, reader in enumerate(audit.RECEIPTS, 1):
        rows = [r for r in records if r["run"] == i]
        reconcile(details, totals, diagnostics, reader, report, rows, i, criteria, expected=240)
    study = Study.create(suites(str(FROZEN / "suite")))
    rules = out / "rules"
    rules.mkdir()
    controls = []
    for name in audit.RULES:
        original = Submission.load(study.packet, FIRST / name)
        check(example(study.packet, name).bytes() == original.bytes(), "rule reply differs")
        controls.append(original)
    rule, records = score(study, controls)
    check(len(records) == 480, "wrong control coverage")
    for i, reader in enumerate(audit.RULES, 1):
        rows = [r for r in records if r["run"] == i]
        reconcile(details, totals, diagnostics, reader, rule, rows, i, expected=240)
    write_report(rules, rule, records)
    for reader, items in details.items():
        (out / f"{reader}.jsonl").write_bytes(b"".join(encoded(row) + b"\n" for row in items))
    raw = encoded(data) + b"\n"
    check(sha(raw) == RESULT and raw == read_file(ROOT / "results.json"), "archived counts differ")
    (out / "results.json").write_bytes(raw)
    (out / "CREDIT.txt").write_bytes(read_file(FROZEN / "CREDIT.txt"))
    return data


def verify(out, *, inference=False):
    check(not out.resolve().is_relative_to(ROOT.parent), "keep output outside the experiments")
    with _new_output(out) as stage, TemporaryDirectory() as work:
        fresh = Path(work) / "registration"
        check(prepare.prepare(fresh) == PINS and tree(fresh) == tree(FROZEN), "different reconstructed inputs")
        result = reproduce(stage)
        if inference:
            target = Path(work) / "replay"
            collect.collect(target)
            for name in audit.OUTPUTS:
                path = Path(name) / "responses.jsonl"
                check(read_file(target / "original" / path) == read_file(FIRST / path), "different replay for " + name)
    print("Verified 240 requests, 480 first model outputs and 480 separate rule checks.")
    if inference:
        print("Regenerated both model streams and both text rules byte for byte.")
    print("All recorded failures preserved. Summary SHA-256", RESULT)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--inference", action="store_true", help="repeat both models locally with NumPy 2.3.5")
    verify(**vars(parser.parse_args()))
