"""Verify Beroun first attempts with two scorers, optionally replaying the frozen readers."""

from __future__ import annotations

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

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
RESULT = "be2b415c6428a2ac4f3b2e2c351bf71270742045ac003ce86054407c3f53b44b"


def tree(root):
    return {f.relative_to(root): read_file(f) for f in root.rglob("*") if f.is_file()}


def reconcile(details, totals, diagnostics, reader, report, cases, number, criteria=None, *, expected=576):
    """Match every decision, invalid output and citation diagnostic to the existing scorer."""
    local = {item["request"]: item for item in details[reader]}
    check(len(cases) == len(local) == expected, "wrong case count")
    for record in cases:
        uid = record["request"]
        item = local.pop(uid, None)
        check(item is not None and record["case"] == item["case"] and record["run"] == number
              and record["lang"] == item["lang"] and record["passed"] == item["passed"]
              and record["failure"] == ("invalid_format" if item["invalid"] else None)
              and record["unsupported_number"] == item["unsupported"]
              and sorted(record["weak_checks_passed"]) == diagnostics[reader][uid], f"verdict differs for {uid}")
        if criteria is not None:
            entry = criteria[uid]
            check(entry["lang"] == item["lang"] and entry["expected"] == item["expected"]
                  and entry["first" if number == 1 else "second"] == item["criterion"], "citation criterion differs")
    official = report["runs"][number - 1]["counts"]
    for key, value in totals[reader].items():
        check(official[key] == value, f"different {reader} count for {key}")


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
    check(len(criteria) == len(pairs) == 576 and len(records) == 1152, "wrong comparison coverage")
    for i, reader in enumerate(audit.RECEIPTS, 1):
        rows = [r for r in records if r["run"] == i]
        reconcile(details, totals, diagnostics, reader, report, rows, i, criteria)
    study = Study.create(suites(str(FROZEN / "suite")))
    rules = out / "rule"
    rules.mkdir()
    original = Submission.load(study.packet, FIRST / "both")
    check(example(study.packet, "both").bytes() == original.bytes(), "rule reply differs")
    rule, records = score(study, [original])
    reconcile(details, totals, diagnostics, "both", rule, records, 1)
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
    print("Verified 576 requests, 1152 first model outputs and 576 separate rule checks.")
    if inference:
        print("Regenerated both model streams and the text rule byte for byte.")
    print("All recorded failures preserved. Summary SHA-256", RESULT)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--inference", action="store_true", help="repeat both models locally with NumPy 2.3.5")
    verify(**vars(parser.parse_args()))
