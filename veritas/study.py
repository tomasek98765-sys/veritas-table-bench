"""CLI for collecting and checking comparable one-question runs without network access."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .baselines import predict
from .protocol import Requests, Study, check_separation, encoded, suites, unpack
from .study_metrics import score, write_report
from .submission import CONDITIONS, Submission, check_conditions, parse_reply


def add_parser(commands) -> None:
    study = commands.add_parser("study", help="prepare, verify and compare single-turn model runs")
    actions = study.add_subparsers(dest="action", required=True)
    for name, purpose in (
        ("prepare", "export one independent text prompt per question"),
        ("example", "run a local lookup rule on a study packet"),
        ("collect", "package a system description and unedited raw replies"),
        ("check", "check a packet and optionally validate submissions without scoring"),
        ("score", "recompute results from raw submissions on the same trusted data"),
    ):
        cmd = actions.add_parser(name, help=purpose, description=purpose)
        if name in ("prepare", "check", "score"):
            cmd.add_argument("--suite", default="all", help="default all 500 public cases, or one suite")
            cmd.add_argument("--disjoint-from", metavar="SUITE", action="append", default=[],
                             help="reject question or selector reuse from a development set, repeatable")
        if name in ("check", "example", "collect", "score"):
            cmd.add_argument("--packet", type=Path, required=name != "score",
                             help="directory created with study prepare")
        if name == "example":
            cmd.add_argument("--method", choices=("id", "both"), default="both")
        if name == "collect":
            cmd.add_argument("--system", type=Path, required=True, help="declared model and run conditions")
            cmd.add_argument("--responses", type=Path, required=True, help="one raw record per request")
        if name in ("check", "score"):
            cmd.add_argument("--run", action="append", type=Path, required=name == "score", default=[],
                             help="submission directory, repeat to compare against the first")
            cmd.add_argument("--fail-on-invalid", action="store_true",
                             help="return 1 for unusable replies, without dropping their cases")
        if name != "check":
            cmd.add_argument("--out", type=Path, required=True, help="new directory outside the input packet")


def example(packet: Requests, method: str) -> Submission:
    """Reproducible rule demonstration. Neither training nor access to the suite is required."""
    system = {"kind": "rule", "provider": "Veritas", "model": "ID only" if method == "id" else "ID and label",
              "interface": "local text lookup", "date": datetime.now(timezone.utc).date().isoformat(),
              "exposure": "public", "parameters": {"method": method}, "conditions": CONDITIONS,
              "revision": __version__}
    rows = []
    for record in packet.records:
        question, table = unpack(record)
        result = predict(question, table, use_label=method == "both")
        rows.append({"id": record["id"], "prompt_sha256": record["prompt_sha256"],
                     "outcome": "response", "output": encoded(result).decode()})
    return Submission.create(packet, system, rows)


def _check_destination(args: argparse.Namespace) -> None:
    if args.action == "check":
        return
    sources = [*getattr(args, "run", []), getattr(args, "packet", None)]
    for source in sources:
        if source is not None and args.out.resolve().is_relative_to(source.resolve()):
            raise ValueError("choose an output directory outside the input packet and submissions")


def execute(args: argparse.Namespace) -> int:
    from .cli import _new_output

    _check_destination(args)
    if args.action in ("example", "collect"):
        packet = Requests.load(args.packet)
        with _new_output(args.out) as folder:
            if args.action == "example":
                run = example(packet, args.method)
            else:
                run = Submission.collect(packet, args.system, args.responses)
            run.write(folder)
        print(f"Recorded {len(run.responses)} attempts in {args.out}. No answers graded.")
        return 0

    target = suites(args.suite)
    study = Study.create(target)
    checked = []
    for name in args.disjoint_from:
        development = suites(name)
        check_separation(target, development)
        checked.append(Study.create(development).references_sha256)
    if checked:
        print(f"No exact question or selector overlap with {len(checked)} development sets.")
    if args.action == "prepare":
        with _new_output(args.out) as folder:
            study.packet.write(folder)
        print(f"Wrote {len(study.packet.records)} independent prompts to {args.out}.")
        print(f"Requests SHA-256 {study.packet.sha256}")
        return 0
    if args.packet:
        study.verify(args.packet)
        print(f"Verified {len(study.packet.records)} prompts, SHA-256 {study.packet.sha256}")
    runs = [Submission.load(study.packet, path) for path in args.run]
    if args.action == "check":
        check_conditions([run.system for run in runs])
        invalid = 0
        for i, run in enumerate(runs, 1):
            count = sum(parse_reply(record)[1] is not None for record in run.responses.values())
            invalid += count
            print(f"Run {i} contains {len(run.responses)} attempts, {count} unusable replies.")
    else:
        report, cases = score(study, runs)
        report["checked_development_sha256"] = checked
        with _new_output(args.out) as folder:
            write_report(folder, report, cases)
        invalid = 0
        for run in report["runs"]:
            c = run["counts"]
            invalid += c["invalid"]
            print(f"Run {run['run']} | {c['passed']}/{c['total']} exact | "
                  f"{c['unsupported_number']} unsupported | {c['invalid']} invalid")
        print(args.out / "SUMMARY.md")
    return int(args.fail_on_invalid and invalid > 0)
