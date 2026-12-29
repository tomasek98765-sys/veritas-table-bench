"""CLI for prompt comparisons, private retest files and answer-level diagnoses."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

from veritas.cli import _new_output
from veritas.data import parse_jsonl
from veritas.protocol import digest, encoded, read_file
from . import LANGUAGES, diagnostics, guided, indicators, trial
from .engine import MAX_CSV, MAX_OUTPUT, MAX_SAVE, SAMPLE, parse_csv
from .reminders import REMINDERS


def options(sub):
    cmd = sub.add_parser("trial", help="compare two instructions or rerun a reader's failures",
                         description=__doc__, allow_abbrev=False)
    inputs = cmd.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--table", type=Path, help="UTF-8 CSV with id,label,value,unit")
    inputs.add_argument("--demo", action="store_true", help="use the practice table")
    inputs.add_argument("--test", type=Path, help="guided test or trial, reuse its source and selection")
    cmd.add_argument("--language", choices=LANGUAGES, help="question language for a new table")
    cmd.add_argument("--mode", choices=guided.ALL_MODES, help="set size for a new table (default quick)")
    cmd.add_argument("--failures", choices=tuple("ABCDE"), help="retest failures with their paired controls")
    cmd.add_argument("--a-file", type=Path, help="extra instruction for A, blank by default")
    compare = cmd.add_mutually_exclusive_group()
    compare.add_argument("--b-file", type=Path, help="extra instruction for B instead of the example")
    compare.add_argument("--compare", action="store_true", help="also try the example on a regression set")
    cmd.add_argument("--out", type=Path, required=True, help="new directory")
    cmd = sub.add_parser("diagnose", help="re-score a test and explain its failures", allow_abbrev=False)
    cmd.add_argument("session", type=Path, help="guided test or prompt trial")
    cmd.add_argument("--answers", type=Path, nargs="+", help="ordered captured JSONL per side of a blank trial")
    cmd.add_argument("--requests-sha256", help="check the expected packet or trial digest")
    cmd.add_argument("--out", type=Path, required=True, help="new directory")


def note(path):
    return read_file(path, 4096).decode("utf-8-sig").replace("\r\n", "\n").removesuffix("\n")


def prepare(args):
    if args.compare and not args.failures:
        raise ValueError("--compare requires --failures")
    targets = []
    a = note(args.a_file) if args.a_file else ""
    if args.test:
        if args.mode or args.language:
            raise ValueError("the saved test already fixes mode and language")
        data = read_file(args.test, MAX_SAVE)
        if args.failures:
            if args.a_file:
                raise ValueError("the selected reader fixes instruction A")
            plan = trial.regressions(data, "ABCDE".index(args.failures))
            if not (args.b_file or args.compare):
                return plan
            rows, lang, mode = plan.base.rows, plan.base.codes[0], plan.mode
            a, targets = plan.notes[0], plan.targets
        elif trial.is_trial(data):
            plan, _ = trial.restore(data)
            rows, lang, mode = plan.base.rows, plan.base.codes[0], plan.mode
            targets = plan.targets
            if args.a_file is None:
                a = plan.notes[0]
        else:
            p, mode, _ = guided.restore(data)
            rows, lang = p.rows, p.codes[0]
    else:
        if args.failures or args.compare or not args.language:
            raise ValueError("supply a language for a new trial or a saved test for failures")
        lang, mode = args.language, args.mode or "quick"
        rows = parse_csv(read_file(args.table, MAX_CSV).decode() if args.table else SAMPLE)
    b = note(args.b_file) if args.b_file else REMINDERS[lang]
    return trial.design(rows, lang, mode, [a, b], targets)


def files(data):
    base, _, _, runs, report = trial.review(data)
    details = diagnostics.details(base, runs, report)
    if "targets" in report:
        targets = set(report["targets"])
        for row in details["cases"]:
            row["target"] = row["id"] in targets
    return {"test.json": data, "report.json": encoded(report) + b"\n",
            "metrics.json": encoded(indicators.aggregate(report)) + b"\n",
            "diagnostics.json": encoded(details) + b"\n"}


def inventory(parts):
    return "".join(digest(parts[n]) + "  " + n + "\n" for n in sorted(parts)).encode()


def deliver(path, parts):
    with _new_output(path) as out:
        for name, body in parts.items():
            dest = out / name
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(body)
        (out / "SHA256SUMS").write_bytes(inventory(parts))


def capture(data, paths):
    plan, runs = trial.restore(data)
    if len(paths) != len(plan.arms) or any(r["replies"] for r in runs):
        raise ValueError("use a blank trial and one complete captured file per instruction")
    for run, path in zip(runs, paths, strict=True):
        text = read_file(path, MAX_OUTPUT).decode("utf-8-sig")
        lines = text.replace("\r\n", "\n").replace("\r", "\n").removesuffix("\n").split("\n")
        run["replies"] = parse_jsonl(lines, "capture")
    return trial.save(plan, runs)


def main(args):
    try:
        if args.action == "trial":
            plan = prepare(args)
            data = trial.save(plan, plan.blank())
            parts = {"test.json": data}
            for label, arm in zip("AB", plan.arms):
                parts[f"reader/{label}.jsonl"] = arm.requests()
            deliver(args.out, parts)
            print(f"{len(plan.base.cases)} questions x {len(plan.arms)} | "
                  f"{len(plan.targets)} retest targets | {plan.pin}")
        else:
            data = read_file(args.session, MAX_SAVE)
            if args.answers:
                data = capture(data, args.answers)
            parts = files(data)
            from veritas.protocol import object_from
            report = object_from(parts["report.json"].decode(), "report")
            pin = report["project"]["requests_sha256"]
            if args.requests_sha256 is not None and args.requests_sha256 != pin:
                raise ValueError("test digest differs")
            deliver(args.out, parts)
            show(parts)
        return 0
    except (ValueError, OSError, RecursionError, TypeError) as exc:
        # Never echo an untrusted reply, prompt, source row or path.
        if args.action == "trial":
            print("Veritas | Check the language, test, failed reader and two different instructions "
                  "(800 characters, one optional {qid}). Use an unused output path.", file=sys.stderr)
        else:
            print("Veritas | Check the saved test, complete ordered captures, digest and unused output path.",
                  file=sys.stderr)
        return 2


def show(parts):
    from veritas.protocol import object_from
    metrics = object_from(parts["metrics.json"].decode(), "metrics")
    details = object_from(parts["diagnostics.json"].decode(), "diagnostics")
    for row in metrics["runs"]:
        exact = row["scores"]["exact"]
        print(f'{row["reader"]} | {exact[0]}/{exact[1]} exact | {row["scores"]["invalid"][0]} invalid')
    if "changes" in details:
        c = details["changes"]
        print(f'{c["fixed"]} fixed | {c["lost"]} lost | {c["new_unsafe"]} new unsupported numbers | '
              f'{c["resolved_unsafe"]} no longer counted')
        if c["resolved_unsafe"]:
            report = object_from(parts["report.json"].decode(), "report")
            items = report["runs"][1]["items"]
            missing = sum(r["resolved_unsafe"] and items[r["id"]]["failure"] is not None
                          for r in details["cases"])
            if missing:
                print(f"{missing} of these now invalid | Safety remains unknown.")

    # Inspect the unmodified text for advice only. The scorer remains authoritative.
    captures = object_from(parts["test.json"].decode(), "test")["runs"]
    fences, multiline = 0, 0
    for i, case in enumerate(details["cases"]):
        for run, side in zip(captures, case["sides"], strict=True):
            if side["errors"] != ["invalid_format"]:
                continue
            text = (run["replies"][i]["output"] or "").strip()
            if text.startswith(("```", "~~~")):
                fences += 1
            elif "\n" in text or "\r" in text:
                multiline += 1
    if fences:
        print(f"{fences} with Markdown fences | Request plain JSON on the next run.")
    if multiline:
        print(f"{multiline} multiline | Request a single line of JSON on the next run.")
