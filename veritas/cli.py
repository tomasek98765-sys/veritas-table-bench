"""Command line interface for local benchmark runs."""

from __future__ import annotations

import argparse
import csv
import shutil
import sys
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from . import __version__
from .baselines import predict
from .data import load_suite, read_jsonl, write_jsonl
from .datasets import BUILTINS, create_suite, packet_guide, resolve_suite
from .report import build_report, summary_table, write_report


@contextmanager
def _new_output(path: Path):
    # Publish only a complete result. Never append to an old report.
    if path.exists() or path.is_symlink():
        raise ValueError(f"{path} already exists. Choose a new --out directory.")
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as tmp:
        stage = Path(tmp) / "output"
        stage.mkdir()
        yield stage
        stage.rename(path)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="veritas", description="Offline benchmark for citations in tabular documents")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="make a test suite from your own four-column CSV")
    build.add_argument("--table", type=Path, required=True, help="CSV with id,label,value,unit")
    build.add_argument("--lang", choices=["en", "cs"], default="en")
    build.add_argument("--out", type=Path, required=True, help="new suite directory")
    for name, help_text in (
        ("check", "validate tables, questions, pair structure and evidence"),
        ("export", "prepare a test packet without gold answers"),
        ("demo", "compare two local deterministic baselines"),
        ("score", "evaluate one or more JSONL prediction files"),
    ):
        cmd = commands.add_parser(name, help=help_text, description=help_text)
        cmd.add_argument("--suite", default="benchmark",
                         help="directory or built-in name: " + ", ".join(BUILTINS)
                         + (" or all" if name == "check" else ""))
        cmd.add_argument("--source", choices=["csv", "pdf"], default="csv",
                         help="PDF mode extracts and checks every cell against CSV")
        if name != "check":
            cmd.add_argument("--out", type=Path, required=True, help="new output directory")
        if name in ("demo", "export"):
            cmd.add_argument("--track", choices=["text", "structured"], default="text",
                             help="text excludes annotated selectors (default)")
        if name == "score":
            cmd.add_argument("--track", choices=["text", "structured", "external"],
                             default="external", help="declare the input given to all runs")
            cmd.add_argument("--run", action="append", required=True, metavar="NAME=FILE",
                             help="repeat to compare multiple systems on the same suite")
            cmd.add_argument("--fail-on-regression", action="store_true",
                             help="exit 1 for any lost pass or new unsafe answer vs first run")
            cmd.add_argument("--fail-on-errors", action="store_true",
                             help="exit 1 for any failed case after writing results")
    return parser


def _run_input(arg: str) -> tuple[str, list[dict]]:
    name, sep, path = arg.partition("=")
    if not sep or not name or not path:
        raise ValueError("--run requires NAME=FILE")
    return name, read_jsonl(Path(path))


def _verify(name: str, source: str):
    suite = load_suite(resolve_suite(name), source)
    print(f"Verified {len(suite.documents)} {source.upper()} tables, "
          f"{sum(map(len, suite.documents.values()))} rows, "
          f"{len(suite.questions)} cases.")
    return suite


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "build":
            with _new_output(args.out) as folder:
                create_suite(args.table, folder, args.lang)
            print(f'Created suite. Use --suite "{args.out.resolve()}"')
            return 0
        if args.command == "check" and args.suite == "all":
            if args.source != "csv":
                raise ValueError("use --suite benchmark for the PDF fixtures")
            total = 0
            for name in BUILTINS:
                print(name, end=": ")
                total += len(_verify(name, args.source).questions)
            print(f"Total: {total} cases")
            return 0
        suite = _verify(args.suite, args.source)
        if args.command == "check":
            return 0
        if args.command == "export":
            with _new_output(args.out) as folder:
                (folder / "documents").mkdir()
                for slug in suite.documents:
                    origin = suite.root / "documents" / f"{slug}.{args.source}"
                    shutil.copyfile(origin, folder / "documents" / origin.name)
                write_jsonl(folder / "questions.jsonl", suite.inputs(args.track))
                (folder / "TASK.txt").write_text(packet_guide(args.track, args.source),
                                                  encoding="utf-8", newline="\n")
            print(f"Exported {args.track} input packet to {args.out}")
            return 0
        if args.command == "demo":
            records = suite.inputs(args.track)
            runs = [
                (name, [predict(q, suite.documents[q["doc"]], use_label=flag) for q in records])
                for name, flag in [("Pouze ID", False), ("ID i název", True)]
            ]
            report = build_report(suite, runs, track=args.track, demo=True)
        else:
            if args.fail_on_regression and len(args.run) < 2:
                raise ValueError("--fail-on-regression requires at least two --run arguments")
            report = build_report(suite, [_run_input(arg) for arg in args.run], track=args.track)
        with _new_output(args.out) as folder:
            write_report(folder, report)
        print(summary_table(report))
        print(f"Report: {args.out / 'report.html'}")
        if args.command == "score" and args.fail_on_regression:
            if any(d["regressed"] or d["new_unsafe"] for d in report["changes"]):
                return 1
        if args.command == "score" and args.fail_on_errors:
            return int(any(r["summary"]["passed"] != r["summary"]["total"]
                           for r in report["runs"]))
        return 0
    except (OSError, ValueError, csv.Error) as exc:
        print(f"veritas: {exc}", file=sys.stderr)
        return 2
