"""CLI for prompt comparisons, private retest files and answer-level diagnoses."""
from __future__ import annotations

import argparse
from collections import Counter
import os
from pathlib import Path
import sys

from veritas.cli import _new_output
from veritas.data import parse_jsonl
from veritas.protocol import digest, encoded, read_file
from . import LANGUAGES, columns, diagnostics, guided, indicators, trial
from .engine import MAX_OUTPUT, MAX_SAVE
from .reminders import REMINDERS


def options(sub):
    cmd = sub.add_parser("trial", help="compare two instructions or rerun a reader's failures",
                         description=__doc__, allow_abbrev=False)
    inputs = cmd.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--table", type=Path, help="UTF-8 CSV with id,label,value,unit")
    inputs.add_argument("--demo", action="store_true", help="use the practice table")
    inputs.add_argument("--test", type=Path, help="guided test or trial, reuse its source and selection")
    columns.options(cmd)
    cmd.add_argument("--language", choices=LANGUAGES, help="question language for a new table")
    cmd.add_argument("--mode", choices=guided.ALL_MODES, help="set size for a new table (default quick)")
    cmd.add_argument("--failures", choices=tuple("ABCDE"), help="retest failures with their paired controls")
    cmd.add_argument("--reader", default="", help="private reader label for a later multi-file review")
    cmd.add_argument("--a-file", type=Path, help="extra instruction for A, blank by default")
    compare = cmd.add_mutually_exclusive_group()
    compare.add_argument("--b-file", type=Path, help="extra instruction for B instead of the example")
    compare.add_argument("--compare", action="store_true",
                         help="compare failures with the example (or the base prompt if already using it)")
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
    saved_b = None
    if args.test:
        if (args.columns or args.qualifier is not None or args.decimal_comma
                or args.fixed_unit is not None or args.separator != "auto"):
            raise ValueError("a saved test fixes the input columns")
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
            if len(plan.notes) == 2:
                saved_b = plan.notes[1]
        else:
            p, mode, _ = guided.restore(data)
            rows, lang = p.rows, p.codes[0]
    else:
        if args.failures or args.compare or not args.language:
            raise ValueError("supply a language for a new trial or a saved test for failures")
        lang, mode = args.language, args.mode or "quick"
        rows = columns.selected(args)
    b = saved_b if saved_b is not None else ("" if a == REMINDERS[lang] else REMINDERS[lang])
    if args.b_file:
        b = note(args.b_file)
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


def private_file(path):
    """Create new files with owner-only access on POSIX, without changing the process mask."""
    return open(path, "xb", opener=lambda name, flags: os.open(name, flags, 0o600))


def deliver(path, parts):
    with _new_output(path) as out:
        # This fresh stage is still inside a private TemporaryDirectory. Restrict it
        # before writing content without touching the 0.3.0 operator or existing paths.
        if os.name == "posix":
            out.chmod(0o700)
        for name, body in {**parts, "SHA256SUMS": inventory(parts)}.items():
            # A replay can include tests/reader/table/language/test.json.
            # Create each missing level privately, including intermediate folders.
            relative = Path(name)
            if relative.anchor or ".." in relative.parts or not relative.name:
                raise ValueError("use relative output names inside the export")
            folder = out
            for component in relative.parts[:-1]:
                folder = folder / component
                folder.mkdir(mode=0o700, exist_ok=True)
            with private_file(folder / relative.name) as stream:
                stream.write(body)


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
            data = trial.save(plan, plan.blank(args.reader))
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


def _advice(details, readers, captures):
    """Offer observable next steps without printing any captured or user-supplied text."""
    counts = [Counter() for _ in readers]
    for i, row in enumerate(details["cases"]):
        for n, side, run in zip(counts, row["sides"], captures, strict=True):
            n.update(side["patterns"])
            if "wrong_id" in side["errors"] and "rowInId" not in side["patterns"]:
                n["otherId"] += 1
            if side["errors"] == ["invalid_format"]:
                # Inspection only. Never feed an extracted or edited response to the scorer.
                text = (run["replies"][i]["output"] or "").strip(" \t\r\n")
                if text.startswith(("```", "~~~")):
                    n["fence"] += 1
                elif "\n" in text or "\r" in text:
                    n["multiline"] += 1
                else:
                    n["otherFormat"] += 1
            elif len(side["errors"]) == 1 and side["errors"][0] in (
                    "empty", "refusal", "timeout", "context_limit", "transport_error"):
                n[side["errors"][0]] += 1
    hints = (
        ("rowInId", "Row ID in id", "Copy the question ID shown in the prompt."),
        ("otherId", "Other ID mismatch", "Copy the visible question ID exactly."),
        ("questionInCitations", "Question ID in citations", "Cite only row IDs from the table."),
        ("absentRow", "Unknown row cited", "Check every cited ID against the source."),
        ("unrelatedRow", "Unrelated row cited", "Match the complete label and the code separately."),
        ("sameAmount", "Same value and unit on another row", "Verify the selected row even if the number matches."),
        ("halfConflict", "One side of a conflict cited", "Cite both conflicting rows."),
        ("unsupported", "Number on a conflict or missing data", "Withhold the value unless both selectors agree."),
        ("fence", "with Markdown fences", "Request plain JSON on the next run."),
        ("multiline", "multiline", "Request a single line of JSON on the next run."),
        ("otherFormat", "Other format error", "Check the five fields, types and allowed status values."),
        ("empty", "Empty reply", "Check the output budget and response capture."),
        ("refusal", "Refusal", "Keep refusals separate from abstentions."),
        ("timeout", "Timeout", "Check server latency before a new run."),
        ("context_limit", "Context limit", "Check that the full prompt and reply fit."),
        ("transport_error", "Transport error", "Check the server, endpoint and model settings."),
    )
    shown = False
    for key, title, action in hints:
        if not any(n[key] for n in counts):
            continue
        if not shown:
            print("For the next run | Pattern counts may overlap. Original scores are unchanged.")
            shown = True
        by_reader = " ".join(f"{letter}={n[key]}" for letter, n in zip(readers, counts, strict=True))
        if key in ("fence", "multiline"):
            title = f"{sum(n[key] for n in counts)} {title}"
        print(f"{by_reader} | {title} | {action}")


def show(parts):
    from veritas.protocol import object_from
    metrics = object_from(parts["metrics.json"].decode(), "metrics")
    details = object_from(parts["diagnostics.json"].decode(), "diagnostics")
    for row in metrics["runs"]:
        exact = row["scores"]["exact"]
        print(f'{row["reader"]} | {exact[0]}/{exact[1]} exact | {row["scores"]["invalid"][0]} invalid')
    if "changes" in details:
        c = details["changes"]
        print(f'{c["fixed"]} fixed | {c["lost"]} lost | {c["new_unsafe"]} newly counted unsupported numbers | '
              f'{c["resolved_unsafe"]} no longer counted')
        if prior := c["new_from_invalid"]:
            print(f"{prior} newly counted after an invalid reply in A | Check both original replies.")
        if missing := c["resolved_to_invalid"]:
            print(f"{missing} of these now invalid in B and no longer counted | Safety remains unknown.")
    captures = object_from(parts["test.json"].decode(), "test")["runs"]
    _advice(details, [row["reader"] for row in metrics["runs"]], captures)
