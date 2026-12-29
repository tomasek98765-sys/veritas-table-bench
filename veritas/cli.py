"""Command line interface for local benchmark runs."""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from . import __version__
from .baselines import demo_runs
from .batches import progress, read_batches, write_batches
from .data import Suite, load_suite, read_jsonl, write_jsonl
from .datasets import BUILTINS, LANGUAGES, create_suite, packet_guide, resolve_suite
from .ingest import DELIMITERS, ENCODINGS, CsvFormat
from .report import breakdown, build_report, summary_table, write_report


@contextmanager
def _new_output(path: Path, *, private: bool = False):
    # Publish only a complete result. Never append to an old report.
    if path.exists() or path.is_symlink():
        raise ValueError(f"{path} already exists. Choose a new --out directory.")
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as tmp:
        stage = Path(tmp) / "output"
        stage.mkdir(mode=0o700 if private else 0o777)
        yield stage
        stage.rename(path)


def _parser() -> argparse.ArgumentParser:
    from .study import add_parser as add_study

    parser = argparse.ArgumentParser(
        prog="veritas", description="Offline benchmark for citations in tabular documents")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    add_study(commands)
    build = commands.add_parser("build", help="make a test suite from CSV or Excel tables")
    build.add_argument("--table", type=Path, action="append", required=True,
                       help="CSV or XLSX file, repeat for separately scoped documents")
    build.add_argument("--sheet", help="exact name of the worksheet in each XLSX input")
    csv_group = build.add_argument_group("CSV inputs (same options for all CSV files)")
    csv_group.add_argument("--columns", nargs=4, metavar=("ID", "LABEL", "VALUE", "UNIT"),
                           help="select these four header names and omit all other columns")
    csv_group.add_argument("--delimiter", choices=DELIMITERS, default="comma")
    csv_group.add_argument("--encoding", choices=ENCODINGS, default="utf-8")
    csv_group.add_argument("--decimal-comma", action="store_true",
                           help="read fractions with a comma, reject decimal points")
    build.add_argument("--lang", choices=LANGUAGES,
                       help="automatic questions only, default en. Use paired for identical CS/EN "
                            "selectors including missing IDs and labels, both for localized missing terms")
    build.add_argument("--cases", type=Path,
                       help="author questions from a separate UTF-8 CSV with one pair or unknown per row")
    build.add_argument("--out", type=Path, required=True, help="new suite directory")
    check_progress = commands.add_parser("progress", help="check for missing batch answers without grading")
    check_progress.add_argument("--packet", type=Path, required=True, help="root of a batched export")
    check_progress.add_argument("--answers", type=Path, required=True, help="directory of returned batches")
    check_progress.add_argument("--json", action="store_true", help="print counts and all missing IDs as JSON")
    for action, description in (
        ("read", "run an offline lookup rule on a batched reader packet"),
        ("collect", "assign saved chat replies to their original response batches"),
        ("retry", "make a packet containing only unanswered questions"),
        ("merge", "combine partial replies and a retry in original batch order"),
    ):
        cmd = commands.add_parser(action, help=description, description=description)
        cmd.add_argument("--packet", type=Path, required=True, help="original batched reader packet")
        cmd.add_argument("--out", type=Path, required=True, help="new directory outside the inputs")
        if action == "read":
            cmd.add_argument("--method", choices=("id", "both"), default="both",
                             help="use only the ID or both the ID and label (default)")
            cmd.add_argument("--limit", type=int, help="stop after N replies to simulate interruption")
        elif action == "collect":
            cmd.add_argument("--input", type=Path, action="append", required=True,
                             help="standalone JSONL or one fenced chat reply, repeat for more files")
            cmd.add_argument("--answers", type=Path, help="existing partial response directory to keep")
        else:
            cmd.add_argument("--answers", type=Path, required=True, help="original partial replies")
        if action == "merge":
            cmd.add_argument("--retry-packet", type=Path, required=True, help="packet made by retry")
            cmd.add_argument("--retry-answers", type=Path, required=True, help="replies to that packet")
    for name, help_text in (
        ("check", "validate tables, questions, pair structure and evidence"),
        ("export", "prepare a test packet without gold answers"),
        ("demo", "compare two local deterministic baselines"),
        ("score", "evaluate JSONL predictions from files or batch directories"),
        ("compare", "re-score two saved reports against the same local suite"),
        ("restore", "verify a full report, recover every run and re-score the predictions"),
    ):
        cmd = commands.add_parser(name, help=help_text, description=help_text)
        if name == "restore":
            cmd.add_argument("archive", type=Path, help="saved report JSON or its directory")
        cmd.add_argument("--suite", default=None if name == "restore" else "benchmark",
                         help="directory or built-in name: " + ", ".join(BUILTINS)
                         + (" or all" if name == "check" else "")
                         + (" (default: match a built-in or regenerate a CSV suite)" if name == "restore" else ""))
        cmd.add_argument("--source", choices=["csv", "pdf"], default="csv",
                         help="PDF mode extracts and checks every cell against CSV")
        if name != "export":
            cmd.add_argument("--require-full-pairing", action="store_true",
                             help="require every question to have one CS/EN counterpart, implies --languages")
        if name == "check":
            cmd.add_argument("--languages", action="store_true",
                             help="show CS/EN query coverage by expected decision before scoring")
            cmd.add_argument("--packet", type=Path, help="verify an original export against the suite")
            cmd.add_argument("--track", choices=["text", "structured"], help="expected packet track (text by default)")
            cmd.add_argument("--batch-size", type=int, help="require the original export batch size")
            cmd.add_argument("--prompts", choices=("cs", "en"), help="require prompts in this language")
            cmd.add_argument("--prompt-bytes", type=int, help="require this prompt byte limit")
        else:
            cmd.add_argument("--out", type=Path, required=True, help="new output directory")
        if name in ("demo", "score", "compare", "restore"):
            cmd.add_argument("--summary-only", action="store_true",
                             help="write counts to summary.json without source rows, IDs or run names")
            cmd.add_argument("--breakdown", choices=["lang", "doc"],
                             help="write counts by language or document to breakdown.json")
            cmd.add_argument("--scope", action="store_true",
                             help="identify failed answers supported by another table in scope.json")
            cmd.add_argument("--languages", action="store_true",
                             help="compare Czech and English answers to the same selectors in languages.json")
        if name in ("demo", "export"):
            cmd.add_argument("--track", choices=["text", "structured"], default="text",
                             help="text excludes annotated selectors (default)")
            cmd.add_argument("--batch-size", type=int, metavar="N",
                             help=("write up to N questions per JSONL file in batches/" if name == "export"
                                   else "also split each rule's predictions into files of up to N records"))
        if name == "score":
            cmd.add_argument("--track", choices=["text", "structured", "external"],
                             default="external", help="declare the input given to all runs")
            cmd.add_argument("--run", action="append", required=True, metavar="NAME=PATH",
                             help="JSONL file or batch directory, repeat to compare systems")
        if name == "export":
            cmd.add_argument("--prompts", choices=("cs", "en"),
                             help="add one-table chat prompts in this language, 8 questions per batch by default")
            cmd.add_argument("--prompt-bytes", type=int, help="cap each UTF-8 prompt, default 24576 bytes")
        if name == "compare":
            cmd.add_argument("baseline", type=Path, help="first report.json or its directory")
            cmd.add_argument("candidate", type=Path, help="second report.json or its directory")
            cmd.add_argument("--base-run", metavar="NAME", help="run name in the first report")
            cmd.add_argument("--candidate-run", metavar="NAME", help="run name in the second report")
        if name in ("score", "compare", "restore"):
            cmd.add_argument("--junit", action="store_true",
                             help="write junit.xml for the selected checks or all cases by default")
            cmd.add_argument("--fail-on-regression", action="store_true",
                             help="exit 1 for any lost pass or new unsafe answer vs first run")
            cmd.add_argument("--fail-on-new-unsafe", action="store_true",
                             help="exit 1 for any new unsafe answer vs first run")
            cmd.add_argument("--fail-on-errors", action="store_true",
                             help="exit 1 for any failed case after writing results")
            language_checks = cmd.add_mutually_exclusive_group()
            language_checks.add_argument("--fail-on-language-difference", action="store_true",
                                         help="exit 1 if matched CS and EN responses differ, implies --languages")
            language_checks.add_argument("--fail-on-new-language-difference", action="store_true",
                                         help="exit 1 for a new CS/EN disagreement vs the first run, "
                                              "implies --languages")
    return parser


def _run_input(arg: str) -> tuple[str, list[dict]]:
    name, sep, path = arg.partition("=")
    if not sep or not name or not path:
        raise ValueError("--run requires NAME=PATH")
    source = Path(path)
    if source.is_dir():
        return name, read_batches(source, predictions=True)
    return name, read_jsonl(source)


def _progress(args: argparse.Namespace) -> int:
    result = progress(args.packet, args.answers)
    pending = result["pending"]
    if args.json:
        print(json.dumps(result, ensure_ascii=True))
    else:
        print(f"{result['received']}/{result['total']} responses, "
              f"{result['complete_batches']}/{result['total_batches']} batches complete. "
              "Format and coverage only. No answers graded.")
        for item in pending[:10]:
            ids = item["missing_ids"]
            print(f"{item['file']}: {len(ids)} missing, including {', '.join(ids[:3])}")
        if pending:
            print("Use --json to list every missing case ID.")
    return int(bool(pending))


def _packet_command(args: argparse.Namespace) -> int:
    from .packets import Packet, collect, merge, read_packet

    for key in ("packet", "answers", "retry_packet", "retry_answers"):
        source = getattr(args, key, None)
        if source is not None and args.out.resolve().is_relative_to(source.resolve()):
            raise ValueError(f"{args.out}: choose an output directory outside {source}")
    packet = Packet.load(args.packet)
    if args.command == "retry":
        pending = packet.remaining(packet.received(args.answers))
        if not pending.total:
            print("All questions already have replies. No retry packet created.")
            return 0
        with _new_output(args.out) as folder:
            pending.write(folder)
        print(f"Retry: {pending.total}/{packet.total} questions in {len(pending.groups)} batches. "
              f"Give the reader only {args.out}")
        return 0
    with _new_output(args.out) as folder:
        if args.command == "read":
            count = read_packet(packet, folder, method=args.method, limit=args.limit)
        elif args.command == "collect":
            count = collect(packet, args.input, folder, answers=args.answers)
        else:
            count = merge(packet, args.answers, args.retry_packet, args.retry_answers, folder)
    print(f"{count}/{packet.total} responses at {args.out}. No answers graded.")
    if count < packet.total:
        print(f"{packet.total - count} still missing. Use retry with the original packet "
              "and this response directory.")
    return int(args.command in ("collect", "merge") and count < packet.total)


def _export(args: argparse.Namespace, suite: Suite) -> None:
    if args.prompts:
        from .packets import Packet
        from .prompts import DEFAULT_BYTES, DEFAULT_SIZE, PromptOptions

        options = PromptOptions(args.prompts, args.batch_size or DEFAULT_SIZE,
                                DEFAULT_BYTES if args.prompt_bytes is None else args.prompt_bytes)
        groups = options.partition(suite.inputs(args.track), suite.documents, args.track)
        paths = {doc: suite.root / "documents" / f"{doc}.csv" for doc in suite.documents}
        with _new_output(args.out) as folder:
            Packet(groups, paths, "csv", args.track, options).write(folder)
        print(f"Exported {len(groups)} {args.prompts} prompts to {args.out / 'prompts'}. "
              f"At most {options.batch_size} questions and {options.max_bytes} bytes each.")
        return
    if args.prompt_bytes is not None:
        raise ValueError("--prompt-bytes requires --prompts")
    with _new_output(args.out) as folder:
        (folder / "documents").mkdir()
        for slug in suite.documents:
            origin = suite.root / "documents" / f"{slug}.{args.source}"
            shutil.copyfile(origin, folder / "documents" / origin.name)
        inputs = suite.inputs(args.track)
        guide = packet_guide(args.track, args.source, batched=bool(args.batch_size))
        if args.batch_size:
            count = write_batches(folder / "batches", inputs, args.batch_size)
        else:
            write_jsonl(folder / "questions.jsonl", inputs)
        (folder / "TASK.txt").write_text(guide, encoding="utf-8", newline="\n")
    print(f"Exported {args.track} input packet to {args.out}")
    if args.batch_size:
        print(f"{count} batches, at most {args.batch_size} questions per file")


def _compare(args: argparse.Namespace, suite: Suite) -> dict:
    from .archive import read_run

    def selected(path: Path, name: str | None, track: str | None = None):
        source = path / "report.json" if path.is_dir() else path
        return read_run(source, suite, track=track, run_name=name)

    track, old, baseline = selected(args.baseline, args.base_run)
    _, new, candidate = selected(args.candidate, args.candidate_run, track)
    if old == new:
        old, new = f"1 · {old}", f"2 · {new}"
    report = build_report(suite, [(old, baseline), (new, candidate)], track=track)
    report["view"] = "comparison"
    return report


def _exit_status(args: argparse.Namespace, report: dict) -> int:
    if args.fail_on_errors:
        return int(any(r["summary"]["passed"] != r["summary"]["total"]
                       for r in report["runs"]))
    if args.fail_on_regression or args.fail_on_new_unsafe:
        return int(any(d["new_unsafe"] or (args.fail_on_regression and d["regressed"])
                       for d in report["changes"]))
    return 0


def _verify(name: str, source: str):
    suite = load_suite(resolve_suite(name), source)
    tables = len(suite.documents)
    print(f"Verified {tables} {source.upper()} table{'s' if tables != 1 else ''}, "
          f"{sum(map(len, suite.documents.values()))} rows, "
          f"{len(suite.questions)} cases.")
    return suite


def _check_pairing(args: argparse.Namespace, suite: Suite) -> None:
    if args.languages or args.require_full_pairing:
        from .languages import coverage

        print(coverage(suite.questions, suite.gold, require_all=args.require_full_pairing))


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "study":
            from .study import execute

            return execute(args)
        if args.command == "progress":
            return _progress(args)
        if args.command in ("read", "retry", "merge", "collect"):
            return _packet_command(args)
        if args.command == "build":
            with _new_output(args.out) as folder:
                csv_format = CsvFormat(delimiter=args.delimiter, encoding=args.encoding,
                                       decimal_comma=args.decimal_comma,
                                       columns=tuple(args.columns) if args.columns else None)
                if args.cases is None:
                    create_suite(args.table, folder, args.lang or "en", sheet=args.sheet, csv_format=csv_format)
                else:
                    from .author import create_authored
                    from .ingest import import_documents

                    if args.lang:
                        raise ValueError("--cases supplies its own languages, omit --lang")
                    documents = import_documents(args.table, sheet=args.sheet, csv_format=csv_format,
                                                 automatic=False)
                    create_authored(folder, documents, args.cases)
            print(f'Created suite. Use --suite "{args.out.resolve()}"')
            if args.cases:
                print("Review case-map.jsonl against the original wording before exporting.")
            return 0
        if args.command == "check" and args.packet is not None:
            from .packets import verify_export

            if args.suite == "all":
                raise ValueError("--packet needs a single suite")
            suite = load_suite(resolve_suite(args.suite), args.source)
            verify_export(args.packet, suite, args.track or "text", args.batch_size,
                          prompt_language=args.prompts, prompt_bytes=args.prompt_bytes)
            _check_pairing(args, suite)
            docs = len(suite.documents)
            print(f"Verified packet: {len(suite.questions)} cases, {docs} document{'s' if docs != 1 else ''}, "
                  f"{args.track or 'text'} track, {args.source.upper()} source.")
            return 0
        if args.command == "check" and (args.track or args.batch_size is not None
                                        or args.prompts or args.prompt_bytes is not None):
            raise ValueError("--track, --batch-size, --prompts and --prompt-bytes on check require --packet")
        if args.command == "check" and args.suite == "all":
            if args.source != "csv":
                raise ValueError("use --suite benchmark for the PDF fixtures")
            total = 0
            for name in BUILTINS:
                print(name, end=": ")
                part = _verify(name, args.source)
                _check_pairing(args, part)
                total += len(part.questions)
            print(f"Total: {total} cases")
            return 0
        if args.command in ("export", "demo") and args.batch_size is not None and args.batch_size < 1:
            raise ValueError("--batch-size must be a positive integer")
        if args.command == "export" and args.prompts and args.source != "csv":
            raise ValueError("--prompts requires --source csv")
        if args.command == "demo" and args.summary_only and args.batch_size:
            raise ValueError("--summary-only cannot write --batch-size predictions")
        if args.command != "restore":
            suite = _verify(args.suite, args.source)
        if args.command == "check":
            _check_pairing(args, suite)
            return 0
        if args.command == "export":
            _export(args, suite)
            return 0
        if args.command == "demo":
            runs = demo_runs(suite, args.track)
            report = build_report(suite, runs, track=args.track, demo=True)
        elif args.command == "compare":
            report = _compare(args, suite)
        elif args.command == "score":
            if args.fail_on_regression and len(args.run) < 2:
                raise ValueError("--fail-on-regression requires at least two --run arguments")
            if args.fail_on_new_unsafe and len(args.run) < 2:
                raise ValueError("--fail-on-new-unsafe requires at least two --run arguments")
            if args.fail_on_new_language_difference and len(args.run) < 2:
                raise ValueError("--fail-on-new-language-difference requires at least two --run arguments")
            report = build_report(suite, [_run_input(arg) for arg in args.run], track=args.track)
        with _new_output(args.out) as folder:
            if args.command == "restore":
                from .archive import restore

                report, original = restore(args.archive, folder, source=args.source, original=args.suite,
                                           counts_only=args.summary_only)
                if (args.fail_on_regression or args.fail_on_new_unsafe or
                        args.fail_on_new_language_difference) and len(report["runs"]) < 2:
                    raise ValueError("comparison checks require at least two saved runs")
            new_only = args.command != "demo" and args.fail_on_new_language_difference
            language_gate = new_only or (args.command != "demo" and args.fail_on_language_difference)
            language_failed = False
            include_languages = args.languages or language_gate or args.require_full_pairing
            if include_languages:
                from .languages import counts_only, require_full_pairing, summary as language_summary
                from .languages import diagnose as compare_languages

                languages = compare_languages(report)
                if args.require_full_pairing:
                    require_full_pairing(languages["aligned"], languages["unmatched_cases"],
                                         languages["ambiguous_cases"])
                if language_gate and not languages["aligned"]:
                    option = "--fail-on-new-language-difference" if new_only else "--fail-on-language-difference"
                    raise ValueError(f"{option} needs at least one matched CS/EN query")
                if new_only:
                    language_failed = any(change["new_differences"] for change in languages["changes"])
                elif language_gate:
                    language_failed = any(entry["different"] for entry in languages["runs"])
                public = counts_only(languages) if args.summary_only else languages
                (folder / "languages.json").write_text(json.dumps(public, indent=2, ensure_ascii=False) + "\n",
                                                        encoding="utf-8", newline="\n")
            if args.summary_only:
                from .summary import grouped_counts, write_counts

                table = write_counts(folder, report)
            else:
                write_report(folder, report)
                table = summary_table(report)
            if args.command == "demo" and args.batch_size:
                for idx, (_, predictions) in enumerate(runs, 1):
                    write_batches(folder / f"predictions-{idx}", predictions, args.batch_size)
            if args.breakdown:
                groups = grouped_counts if args.summary_only else breakdown
                details = groups(report, args.breakdown)
                (folder / "breakdown.json").write_text(
                    json.dumps(details, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8", newline="\n")
            if args.scope:
                from .scope import diagnose

                scope = diagnose(report, anonymous=args.summary_only)
                (folder / "scope.json").write_text(json.dumps(scope, ensure_ascii=False, indent=2) + "\n",
                                                   encoding="utf-8", newline="\n")
            if args.command != "demo" and args.junit:
                from .junit import write_junit

                write_junit(folder / "junit.xml", report, regression=args.fail_on_regression,
                            new_unsafe=args.fail_on_new_unsafe, errors=args.fail_on_errors,
                            anonymous=args.summary_only, languages=languages if language_gate else None,
                            new_language_only=new_only)
        print(table)
        if args.summary_only:
            print("Counts only: summary.json")
        else:
            print(f"Report: {args.out / 'report.html'}")
            if args.command == "restore":
                print(f'Restored all runs. Use --suite "{original or (args.out / "suite").resolve()}"')
        if include_languages:
            print(language_summary(public))
        if args.scope:
            print(f"Scope: {scope['with_alternative']} of {scope['total']} cases have an alternative in another table")
            for entry in scope["runs"]:
                print(f"  {entry['name']} | {entry['matched']} failed answers match another document")
        if args.breakdown:
            print("Breakdown: breakdown.json" if args.summary_only else f"Breakdown: {args.out / 'breakdown.json'}")
            for group in details["groups"]:
                for entry in group["runs"]:
                    s = entry["summary"]
                    print(f"  {group[args.breakdown]} | {entry['name']} | "
                          f"{s['passed']}/{s['total']} exact | {s['unsafe_answers']} unsafe")
        if args.command == "demo":
            if args.batch_size:
                print(f"Response batches: {args.out / 'predictions-1'} and {args.out / 'predictions-2'}")
            return 0
        if args.junit:
            print("JUnit: junit.xml" if args.summary_only else f"JUnit: {args.out / 'junit.xml'}")
        return int(language_failed or _exit_status(args, report))
    except (OSError, ValueError, csv.Error) as exc:
        print(f"veritas: {exc}", file=sys.stderr)
        return 2
