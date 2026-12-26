"""Verify the exact return from one assigned reader without the answers, network or provider."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
from pathlib import Path
import sys
from zipfile import BadZipFile

from veritas.cli import _new_output
from veritas.protocol import OUTCOMES, Requests, digest, encoded
from veritas.submission import Submission, parse_reply
from . import assigned_reader


def inspect(assignment: Path, assignment_sha256: str, folder: Path, *, expected=None):
    """Match the loaded snapshot against one position and a separately recorded assignment."""
    a, b = assignment.resolve(), folder.resolve()
    if a.is_relative_to(b) or b.is_relative_to(a):
        raise ValueError("use separate folders for the assignment and the two submitted files")
    if expected is not None:
        assigned_reader._digest(expected, "return")
    declared, _ = assigned_reader._load(assignment, assignment_sha256)
    packet = Requests.load(assignment / "Reader.zip")
    run = Submission.load(packet, folder)
    ready = assigned_reader.preflight(assignment, system=run.system, expected_sha256=assignment_sha256)
    if run.requests_sha256 != ready.requests_sha256 or len(run.responses) != ready.count:
        raise ValueError("different request set or number of responses")
    manifest = run.manifest(run.bytes())
    outcomes = Counter()
    invalid = Counter()
    abstained = 0
    for row in run.responses.values():
        outcomes[row["outcome"]] += 1
        prediction, failure = parse_reply(row)
        if failure:
            invalid[failure] += 1
        elif prediction["status"] == "abstain":
            abstained += 1
    # No paths, prompts, model output or labels. This checksum is still linkable.
    record = dict(schema="veritas-reader-return-v1", assignment_sha256=assignment_sha256,
                  plan_sha256=ready.plan_sha256, reader=ready.reader, count=ready.count,
                  packet_sha256=declared["packet_sha256"], requests_sha256=ready.requests_sha256,
                  run_sha256=digest(encoded(manifest) + b"\n"), responses_sha256=manifest["responses_sha256"],
                  outcomes={name: outcomes[name] for name in OUTCOMES},
                  invalid=sum(invalid.values()), failures=dict(invalid), abstained=abstained)
    pin = digest(encoded(record) + b"\n")
    if expected is not None and pin != expected:
        raise ValueError("return differs from the independently recorded SHA-256")
    return pin, record


def check(assignment, assignment_sha256, folder, out=None, *, expected=None):
    if out is not None and any(out.resolve().is_relative_to(p.resolve()) for p in (assignment, folder)):
        raise ValueError("save the private receipt outside the assignment and submission")
    pin, data = inspect(assignment, assignment_sha256, folder, expected=expected)
    if out is not None:
        with _new_output(out) as dest:
            (dest / "return.json").write_bytes(encoded(data) + b"\n")
    return pin, data


def main(argv=None):
    # A redirected Windows log can use a code page without Czech letters.
    # Preserve the console and streams supplied by callers.
    if argv is None:
        for stream in (sys.stdout, sys.stderr):
            if hasattr(stream, "reconfigure") and not stream.isatty():
                stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--assignment", required=True, type=Path, help="Reader.zip and assignment.json")
    cli.add_argument("--assignment-sha256", required=True, help="assignment digest from the evaluator")
    cli.add_argument("--run", required=True, type=Path, help="run.json and responses.jsonl")
    cli.add_argument("--out", type=Path, help="new private directory for return.json")
    cli.add_argument("--sha256", help="compare with a separately recorded return digest")
    cli.add_argument("--fail-on-invalid", action="store_true", help="return 1 if any responses were unusable")
    cli.add_argument("--lang", choices=("cs", "en"), default="en")
    args = cli.parse_args(argv)
    try:
        pin, data = check(args.assignment, args.assignment_sha256, args.run, args.out, expected=args.sha256)
    except (OSError, ValueError, TypeError, KeyError, BadZipFile, csv.Error, RecursionError) as exc:
        cli.error(str(exc))
    if args.lang == "cs":
        print(f'Systém {data["reader"]} · pokusů {data["count"]} · nepoužitelných {data["invalid"]} '
              f'· bez rozhodnutí {data["abstained"]}')
        print("Bez hodnocení správnosti. Ulož otisk zvlášť. Ponech i neplatné odpovědi.")
    else:
        print(f'Reader {data["reader"]} · attempts {data["count"]} · unusable {data["invalid"]} '
              f'· abstentions {data["abstained"]}')
        print("No grading. Record this digest separately. Preserve even unusable replies.")
    print("return SHA-256", pin)
    return int(args.fail_on_invalid and data["invalid"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
