"""Offline multilingual table checks for Veritas. No API, model or network required."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from veritas.cli import _new_output
from veritas.protocol import digest, encoded, read_file
from . import LANGUAGES, columns, gate, guided, indicators, local_run, trial_cli
from .catalog import CATALOG, question
from .engine import MAX_CSV, MAX_OUTPUT, MAX_PACKET, MAX_SAVE, SAMPLE, build, parse_csv
from .results import practice, report, restore, rules, save


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="veritas-languages", description=__doc__, allow_abbrev=False)
    sub = root.add_subparsers(dest="action", required=True)
    sub.add_parser("languages", help="list available question and prompt languages")
    gate.options(sub)
    trial_cli.options(sub)
    local_run.options(sub)
    for action, help_text in (("build", "create key-free requests and a separate private workspace"),
                              ("practice", "compare deterministic rules on the sample or your own CSV"),
                              ("guide", "create browser tests or replay one to five raw captures")):
        cmd = sub.add_parser(action, help=help_text, allow_abbrev=False)
        inputs = cmd.add_mutually_exclusive_group(required=action != "practice")
        inputs.add_argument("--table", type=Path, help="UTF-8 CSV with id,label,value,unit")
        inputs.add_argument("--demo", action="store_true", help="use the sample exercise table")
        cmd.add_argument("--decimal-comma", action="store_true", help="fractions use a comma")
        cmd.add_argument("--columns", nargs="+", metavar="NAME",
                         help="select ID, label, value, unit headers in order, or three with --fixed-unit")
        cmd.add_argument("--fixed-unit", help="shared unit for a three-column mapping")
        cmd.add_argument("--separator", choices=("auto", *columns.SEPARATORS), default="auto")
        if action == "guide":
            cmd.add_argument("--language", choices=LANGUAGES, required=True)
            cmd.add_argument("--mode", choices=guided.ALL_MODES, default="quick")
            cmd.add_argument("--answers", type=Path, nargs="+", help="ordered, complete raw JSONL per reader")
            cmd.add_argument("--requests-sha256", help="check the expected prompt digest before import")
        else:
            cmd.add_argument("--languages", default="all", help="comma-separated codes or all")
            cmd.add_argument("--prompts", choices=("match", *LANGUAGES), default="match",
                             help="match question language, or fix the instruction language")
            cmd.add_argument("--track", choices=("text", "structured"), default="text")
        cmd.add_argument("--out", type=Path, required=True, help="new directory")
    score = sub.add_parser("score", help="evaluate one or two new answer files", allow_abbrev=False)
    score.add_argument("workspace", type=Path)
    score.add_argument("answers", type=Path, nargs="+")
    score.add_argument("--out", type=Path, required=True)
    verify = sub.add_parser("verify", help="rebuild and re-score a saved workspace", allow_abbrev=False)
    verify.add_argument("workspace", type=Path)
    verify.add_argument("--requests", type=Path, help="also check exact reader file bytes")
    verify.add_argument("--report", type=Path, help="also check exact result bytes")
    return root


def _write(path: Path, project, sources) -> None:
    data = {"workspace.json": save(project, sources), "reader/requests.jsonl": project.requests()}
    if sources:
        data["report.json"] = encoded(report(project, sources)) + b"\n"
    if sources == practice():
        for name in ("id", "both"):
            data[f"practice-{name}.jsonl"] = b"".join(encoded(row) + b"\n" for row in rules(project, name))
    _deliver(path, data)


def _deliver(path: Path, data: dict[str, bytes]):
    with _new_output(path) as out:
        (out / "reader").mkdir()
        for name, body in data.items():
            (out / name).write_bytes(body)
        (out / "SHA256SUMS").write_bytes("".join(
            digest(data[name]) + "  " + name + "\n" for name in sorted(data)).encode())


def _guide(args, rows):
    from veritas.data import parse_jsonl

    project = guided.select(rows, args.language, args.mode)
    pin = project.packet.sha256
    if args.requests_sha256 is not None and args.requests_sha256 != pin:
        raise ValueError("the requests do not match the supplied digest")
    if len(args.answers or []) > guided.MAX_READERS:
        raise ValueError("use at most five complete captures")
    runs = []
    for path in args.answers or []:
        text = read_file(path, MAX_OUTPUT).decode("utf-8-sig")
        lines = text.replace("\r\n", "\n").replace("\r", "\n").removesuffix("\n").split("\n")
        runs.append(dict(name="", replies=parse_jsonl(lines, "capture")))
    private = guided.save(project, args.mode, runs or [dict(name="", replies=[])])
    data = {"test.json": private, "reader/requests.jsonl": project.requests()}
    if runs:
        _, result = guided.evaluate(private)
        data["report.json"] = encoded(result) + b"\n"
        data["metrics.json"] = encoded(indicators.aggregate(result)) + b"\n"
    _deliver(args.out, data)
    print(f"{len(project.cases)} requests | {len(runs)} complete captures | {pin}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.action in ("run-local", "verify-local"):
            return local_run.main(args)
        if args.action == "gate":
            return gate.main(args)
        if args.action in ("trial", "diagnose"):
            return trial_cli.main(args)
        if args.action == "languages":
            # Redirected output must preserve every script even under a legacy locale.
            if hasattr(sys.stdout, "reconfigure") and not sys.stdout.isatty():
                sys.stdout.reconfigure(encoding="utf-8")
            for code, lang in CATALOG.items():
                sample = question(code, dict(id="K-22", label="Bříza"))
                print(f"{code}\t{lang['name']}\t{lang['dir']}\t{sample}")
            return 0
        if args.action in ("build", "practice", "guide"):
            if not args.table and args.decimal_comma:
                raise ValueError("use --decimal-comma with your own CSV only")
            text = read_file(args.table, MAX_CSV).decode() if args.table else SAMPLE
            if args.columns:
                if not args.table:
                    raise ValueError("use --columns with --table")
                rows = columns.mapped(text, args.columns, separator=args.separator,
                                      fixed_unit=args.fixed_unit, comma=args.decimal_comma)
            else:
                if args.fixed_unit is not None or args.separator != "auto":
                    raise ValueError("choose --columns to use a fixed unit or separator")
                rows = parse_csv(text, comma=args.decimal_comma)
            if args.action == "guide":
                return _guide(args, rows)
            codes = LANGUAGES if args.languages == "all" else args.languages.split(",")
            project = build(rows, codes, prompts=args.prompts, track=args.track)
            sources = practice() if args.action == "practice" else []
        else:
            project, sources = restore(read_file(args.workspace, MAX_SAVE))
            if args.action == "score":
                if len(args.answers) > 2:
                    raise ValueError("provide one or two files")
                sources = [{"answers": read_file(path, MAX_OUTPUT).decode()} for path in args.answers]
            elif args.requests and read_file(args.requests, MAX_PACKET) != project.requests():
                raise ValueError("different request file")
        result = report(project, sources)
        if args.action == "verify":
            if args.report and read_file(args.report) != encoded(result) + b"\n":
                raise ValueError("different report")
            print("Verified")
        else:
            _write(args.out, project, sources)
        print(f"{len(project.codes)} languages | {len(project.cases)} requests | {project.packet.sha256}")
        for i, run in enumerate(result["runs"], 1):
            s = run["summary"]
            print(f"{i}. {run['kind']} | {s['passed']}/{s['total']} exact | {s['invalid']} invalid")
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        if args.action == "guide":
            print("Veritas | Check the selected columns, request digest, complete ordered captures"
                  " and unused output path.", file=sys.stderr)
            return 2
        # ASCII escaping keeps data-file control characters out of terminals.
        print("Veritas | " + ascii(str(exc))[:500], file=sys.stderr)
        return 2
