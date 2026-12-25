"""CLI for collecting and checking comparable one-question runs without network access."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

from . import STUDY_VERSION
from .baselines import predict
from .protocol import Requests, Study, check_separation, encoded, suites, unpack
from .study_files import inspect_workspace, split
from .study_metrics import score, write_report
from .study_plan import exposure_notes, check_exposure
from .submission import CONDITIONS, Submission, check_conditions, parse_reply


def add_parser(commands) -> None:
    study = commands.add_parser("study", help="prepare, verify and compare single-turn model runs")
    actions = study.add_subparsers(dest="action", required=True)
    for name, purpose in (
        ("prepare", "export one independent text prompt per question"),
        ("plan", "record the exact task and ordered reader specifications before collecting replies"),
        ("split", "create prompts/ and replies/ for a file-based reader"),
        ("progress", "list missing and pending attempts without grading or changing replies"),
        ("example", "run a local lookup rule on a study packet"),
        ("collect", "package a system description and unedited raw replies"),
        ("check", "check a packet and optionally validate submissions without scoring"),
        ("score", "recompute results from raw submissions on the same trusted data"),
        ("explain", "show a request, matching table rows and the reason for each verdict"),
    ):
        cmd = actions.add_parser(name, help=purpose, description=purpose)
        if name == "prepare":
            cmd.add_argument("--zip", action="store_true", help="write the reader packet as one new .zip file")
        if name in ("prepare", "plan", "check", "score", "explain"):
            cmd.add_argument("--suite", default="all", help="default all 500 public cases, or one suite")
            cmd.add_argument("--disjoint-from", metavar="SUITE", action="append", default=[],
                             help="reject question or selector reuse from a development set, repeatable")
            cmd.add_argument("--require-wordings", type=int, metavar="N",
                             help="require exactly N phrasings of each annotated query per language (N >= 2)")
        if name == "plan":
            readers = cmd.add_mutually_exclusive_group(required=True)
            readers.add_argument("--system", type=Path, action="append", help="planned system JSON, in run order")
            readers.add_argument("--example", choices=("id", "both"), action="append",
                                 help="plan a local example rule, repeat in run order")
        if name in ("score", "explain"):
            cmd.add_argument("--wordings", action="store_true",
                             help="report same-language changes across repeated queries")
        if name == "explain":
            from .study_explain import FINDINGS

            target = cmd.add_mutually_exclusive_group()
            target.add_argument("--case", help="exact case ID from the evaluator, for example c017")
            target.add_argument("--request", help="full request ID from the task, changes.json or JUnit")
            target.add_argument("--first", choices=FINDINGS, default="failed",
                                help="first matching request in suite order (default failed)")
            display = cmd.add_mutually_exclusive_group()
            display.add_argument("--language", choices=("cs", "en"), default="en",
                                 help="language of the explanation, preserving the original question")
            display.add_argument("--json", action="store_true", help="print only the machine-readable explanation")
        if name == "score":
            cmd.add_argument("--html", action="store_true",
                             help="write review.html with questions, reference answers and parsed replies")
            cmd.add_argument("--changes", action="store_true",
                             help="write changes.json with request IDs for gains and losses against the first run")
            cmd.add_argument("--junit", action="store_true",
                             help="write junit.xml for selected checks, or all requests by default")
            cmd.add_argument("--fail-on-errors", action="store_true",
                             help="exit 1 for any incorrect answer in any run")
            cmd.add_argument("--fail-on-regression", action="store_true",
                             help="exit 1 for any lost pass or new unsupported number vs the first run")
            cmd.add_argument("--fail-on-new-unsafe", action="store_true",
                             help="exit 1 for a new unsupported number on a request vs the first run")
            cmd.add_argument("--fail-on-new-unsafe-query", action="store_true",
                             help="exit 1 for a new query affected by any unsupported number across wordings")
        if name != "prepare":
            cmd.add_argument("--packet", type=Path, required=name not in ("score", "explain"),
                             help="study packet directory or reader ZIP, with no answer key")
        if name == "progress":
            cmd.add_argument("--workspace", type=Path, required=True, help="directory created with study split")
            cmd.add_argument("--json", action="store_true", help="print counts and all missing and pending IDs")
        if name == "example":
            cmd.add_argument("--method", choices=("id", "both"), default="both")
        if name == "collect":
            cmd.add_argument("--system", type=Path, required=True, help="declared model and run conditions")
            source = cmd.add_mutually_exclusive_group(required=True)
            source.add_argument("--responses", type=Path, help="JSONL file with one raw record per request")
            source.add_argument("--workspace", type=Path, help="directory created with study split")
        if name in ("check", "score", "explain"):
            cmd.add_argument("--plan", type=Path, help="match the trusted task and readers against plan.json")
            cmd.add_argument("--plan-sha256", metavar="SHA256", help="require the previously recorded plan digest")
            cmd.add_argument("--run", action="append", type=Path, required=name != "check", default=[],
                             help="submission directory, repeat to compare against the first")
        if name in ("check", "score"):
            cmd.add_argument("--fail-on-invalid", action="store_true",
                             help="return 1 for unusable replies, without dropping their cases")
        if name not in ("check", "progress", "explain"):
            cmd.add_argument("--out", type=Path, required=True,
                             help="new directory, or new .zip file with --zip" if name == "prepare"
                             else "new directory outside the input packet")


def example_system(method: str) -> dict:
    return {"kind": "rule", "provider": "Veritas", "model": "ID only" if method == "id" else "ID and label",
            "interface": "local text lookup", "date": datetime.now(timezone.utc).date().isoformat(),
            "exposure": "public", "parameters": {"method": method}, "conditions": CONDITIONS,
            "revision": STUDY_VERSION}


def example(packet: Requests, method: str) -> Submission:
    """Reproducible rule demonstration. Neither training nor access to the suite is required."""
    rows = []
    for record in packet.records:
        question, table = unpack(record)
        result = predict(question, table, use_label=method == "both")
        rows.append({"id": record["id"], "prompt_sha256": record["prompt_sha256"],
                     "outcome": "response", "output": encoded(result).decode()})
    return Submission.create(packet, example_system(method), rows)


def _check_destination(args: argparse.Namespace) -> None:
    if not hasattr(args, "out"):
        return
    sources = [*getattr(args, "run", []), getattr(args, "packet", None), getattr(args, "workspace", None)]
    for source in sources:
        if source is not None and args.out.resolve().is_relative_to(source.resolve()):
            raise ValueError("choose an output directory outside the packet, workspace and submissions")


def _progress(args: argparse.Namespace) -> int:
    info = inspect_workspace(Requests.load(args.packet), args.workspace).summary()
    if args.json:
        print(encoded(info).decode())
    else:
        print(f"{info['recorded']}/{info['total']} attempts recorded. "
              f"{len(info['missing'])} missing, {len(info['pending'])} pending. No answers graded.")
        if info["pending"]:
            print(f"Check pending attempts before continuing. First pending ID: {info['pending'][0]}")
        if info["missing"]:
            print(f"First missing prompt: {info['missing'][0]}.txt")
    return int(info["recorded"] != info["total"])


def execute(args: argparse.Namespace) -> int:
    from .cli import _new_output

    _check_destination(args)
    if args.action == "progress":
        return _progress(args)
    if args.action == "split":
        packet = Requests.load(args.packet)
        with _new_output(args.out) as folder:
            split(packet, folder)
        print(f"Wrote {len(packet.records)} prompts to {args.out / 'prompts'}. "
              f"Save one unedited output per matching filename in {args.out / 'replies'}.")
        return 0
    if args.action in ("example", "collect"):
        packet = Requests.load(args.packet)
        with _new_output(args.out) as folder:
            if args.action == "example":
                run = example(packet, args.method)
            else:
                run = Submission.collect(packet, args.system, args.responses, workspace=args.workspace)
            run.write(folder)
        print(f"Recorded {len(run.responses)} attempts in {args.out}. No answers graded.")
        return 0

    if getattr(args, "plan_sha256", None) is not None and args.plan is None:
        raise ValueError("--plan-sha256 also needs --plan")
    target = suites(args.suite)
    study = Study.create(target)
    explaining = args.action == "explain"
    grouping = None
    if (args.require_wordings is not None or getattr(args, "wordings", False)
            or getattr(args, "fail_on_new_unsafe_query", False)):
        from . import wordings

        grouping = wordings.group_requests(study, args.require_wordings)
        if not explaining:
            print(f"Wordings: {len(grouping['groups'])} repeated queries, {grouping['singletons']} singletons.")
    checked = []
    for name in args.disjoint_from:
        development = suites(name)
        check_separation(target, development)
        checked.append(Study.create(development).references_sha256)
    if checked and not explaining:
        print(f"No exact question or selector overlap with {len(checked)} development sets.")
    if args.action == "prepare":
        if args.zip:
            study.packet.write_zip(args.out)
        else:
            with _new_output(args.out) as folder:
                study.packet.write(folder)
        print(f"Wrote {len(study.packet.records)} independent prompts to {args.out}.")
        print(f"Requests SHA-256 {study.packet.sha256}")
        return 0
    if args.packet:
        study.verify(args.packet)
        if not explaining:
            print(f"Verified {len(study.packet.records)} prompts, SHA-256 {study.packet.sha256}")
    if args.action == "plan":
        from .study_plan import create, system_file, write

        systems = ([example_system(name) for name in args.example] if args.example
                   else [system_file(path) for path in args.system])
        plan = create(study, systems, checked, args.require_wordings)
        with _new_output(args.out) as folder:
            fingerprint = write(folder, plan)
        print(f"Planned {len(systems)} readers for {plan['questions']} questions. No inference or grading.")
        print(args.out / "plan.json")
        print(f"Plan SHA-256 {fingerprint}")
        return 0
    runs = [Submission.load(study.packet, path) for path in args.run]
    receipt = None
    if args.plan:
        from .study_plan import verify

        receipt, checked = verify(args.plan, args.plan_sha256, study, checked, args.require_wordings, runs)
        if not explaining:
            print(f"Matched plan SHA-256 {receipt['sha256']}")
            if not receipt["expected_digest_supplied"]:
                print("No previously recorded plan digest supplied.")
    if args.action == "check":
        check_conditions([run.system for run in runs])
        exposure = check_exposure(study, runs)
        if exposure:
            print(exposure_notes(exposure)[0])
        invalid = 0
        for i, run in enumerate(runs, 1):
            count = sum(parse_reply(record)[1] is not None for record in run.responses.values())
            invalid += count
            print(f"Run {i} contains {len(run.responses)} attempts, {count} unusable replies.")
        return int(args.fail_on_invalid and invalid > 0)

    report, cases = score(study, runs)
    if "exposure_check" in report:
        checked = sorted(set(checked).union(report["checked_development_sha256"]))
        if not explaining:
            print(exposure_notes(report["exposure_check"])[0])
    report["checked_development_sha256"] = checked
    if receipt is not None:
        report["plan"] = receipt
    if explaining:
        from .study_explain import explain, render

        result = explain(study, runs, report, cases, grouping, request=args.request, case=args.case, first=args.first)
        print(encoded(result).decode() if args.json else render(result, args.language))
        return 0

    from .study_checks import Checks, write_checks

    selected = Checks(errors=args.fail_on_errors, invalid=args.fail_on_invalid,
                      regression=args.fail_on_regression, new_unsafe=args.fail_on_new_unsafe,
                      new_query=args.fail_on_new_unsafe_query)
    analysis = wordings.analyze(study, runs, cases, grouping) if grouping is not None else None
    with _new_output(args.out) as folder:
        write_report(folder, report, cases)
        if analysis is not None:
            wordings.write(folder, analysis)
        if args.html:
            from .study_review import write_review

            write_review(folder, study, runs, report, cases, grouping, analysis)
        failed = write_checks(folder, report, cases, analysis, selected, junit=args.junit,
                              save_changes=args.changes)
    for run in report["runs"]:
        c = run["counts"]
        print(f"Run {run['run']} | {c['passed']}/{c['total']} exact | "
              f"{c['unsupported_number']} unsupported | {c['invalid']} invalid")
    print(args.out / "SUMMARY.md")
    if args.html:
        print(args.out / "review.html")
    return int(failed)
