"""Rebuild paired forms, verify the first attempts and reconcile the four-wording scores."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments.cells.verify import reconcile, tree
from experiments.districts.collect import inventory
from tools import compare_checks
from veritas.cli import _new_output, main as veritas
from veritas.data import read_jsonl
from veritas.protocol import Study, encoded, read_file, suites
from veritas.study import example
from veritas.submission import Submission

from . import audit, collect, prepare
from .audit_inputs import FROZEN, PINS, ROOT, check, registration, sha

FIRST = ROOT / "original"
RESULT = "8fd68d6be1a1c3f46bc3007a7c0272cf14cead9f9efe5148bc73a7a56a83dde3"


def groups(wordings, reader_rows, run):
    index = {x["request"]: x for x in reader_rows}
    seen = set()
    for group, score in zip(wordings["groups"], wordings["runs"][run - 1]["groups"], strict=True):
        entries = [index.pop(k) for k in group["requests"]]
        base = entries[0]["original"]
        check(len(entries) == 4 and base not in seen and all(
            e["original"] == base and e["lang"] == group["lang"] and e["expected"] == group["status"]
            for e in entries), "inconsistent wording group")
        seen.add(base)
        for key in ("passed", "invalid", "unsupported"):
            check(sum(e[key] for e in entries) == score[key], "different wording score")
    check(not index and len(seen) == 192, "missing or repeated wording group")


def reproduce(stage):
    _, pins = registration(FROZEN)
    inputs = {k: inventory(collect.materials(k)) for k in audit.RECEIPTS}
    data, details, totals, diagnostics = audit.analyze(inputs)
    study = Study.create(suites(str(FROZEN / "suite")))
    for name, roles in (("models", audit.RECEIPTS), ("rule", audit.RULES)):
        dest = stage / name
        args = ["study", "score", "--suite", str(FROZEN / "suite"),
                "--packet", str(FROZEN / "window/Reader.zip"), "--out", str(dest),
                "--require-wordings", "4", "--junit"]
        if name == "models":
            args.extend(["--plan", str(FROZEN / "plan.json"), "--plan-sha256", pins["plan"], "--html", "--changes"])
        for reader in roles:
            args.extend(["--run", str(FIRST / reader)])
        check(veritas(args) == 0, "could not score the frozen task")
        report = json.loads(read_file(dest / "study.json"))
        wordings = json.loads(read_file(dest / "wordings.json"))
        rows = read_jsonl(dest / "cases.jsonl")
        runs = [Submission.load(study.packet, FIRST / reader) for reader in roles]
        comparison = None
        if name == "models":
            overlap = data["overlap"]
            check(report["changes"][0]["fixed"] == overlap["gru_only"]
                  and report["changes"][0]["regressed"] == overlap["window_only"], "changed comparison")
            folder = dest / "criteria"
            folder.mkdir()
            compare_checks.write(folder, study, runs, rows)
            pairs = read_jsonl(folder / "pairs.jsonl")
            comparison = {r["request"]: r for r in pairs}
            check(len(comparison) == len(pairs) == 768, "different comparison coverage")
        else:
            check(example(study.packet, "both").bytes() == runs[0].bytes(), "different text rule")
        for i, reader in enumerate(roles, 1):
            selected = [r for r in rows if r["run"] == i]
            reconcile(details, totals, diagnostics, reader, report, selected, i, comparison, expected=768)
            groups(wordings, details[reader], i)
            (stage / f"{reader}.jsonl").write_bytes(b"".join(encoded(row) + b"\n" for row in details[reader]))
    raw = encoded(data) + b"\n"
    check(sha(raw) == RESULT and raw == read_file(ROOT / "results.json"), "archived counts differ")
    (stage / "results.json").write_bytes(raw)
    (stage / "CREDIT.txt").write_bytes(read_file(FROZEN / "CREDIT.txt"))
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
    print("Verified 192 groups, 1536 first model outputs and 768 separate rule checks.")
    if inference:
        print("Regenerated both model streams and the text rule byte for byte.")
    print("All recorded failures preserved. Summary SHA-256", RESULT)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--inference", action="store_true", help="repeat both models locally with NumPy 2.3.5")
    verify(**vars(parser.parse_args()))
