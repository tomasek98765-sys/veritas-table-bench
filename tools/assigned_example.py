"""Rehearse the assigned-reader workflow using an offline Veritas rule and no credentials."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from veritas import STUDY_VERSION
from veritas.baselines import predict
from veritas.protocol import encoded, object_from, read_file
from veritas.submission import CONDITIONS
from . import assigned_reader as operator


def settings(method: str, work: Path | None = None) -> dict:
    """Declare our own implementation independently of the task supplied by the evaluator."""
    if method not in ("both", "id"):
        raise ValueError("use the ID and label rule or the ID only rule")
    date = datetime.now(timezone.utc).date().isoformat()
    if work is not None:
        previous = read_file(work / "collection/session.json", 16384)
        date = object_from(previous.decode(), "session")["system"]["date"]
    return {"kind": "rule", "provider": "Veritas", "model": "ID only" if method == "id" else "ID and label",
            "interface": "local text lookup", "date": date, "revision": STUDY_VERSION, "exposure": "public",
            "parameters": {"method": method}, "conditions": dict(CONDITIONS)}


def respond(prompt: str, *, method: str) -> str:
    """The demonstration rule needs the visible question and rows only."""
    if method not in ("both", "id"):
        raise ValueError("unknown local rule")
    data = json.loads(prompt.split("\n")[-2])
    question, = data["questions"]
    return encoded(predict(question, data["rows"], use_label=method == "both")).decode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assignment", type=Path, required=True)
    parser.add_argument("--sha256", required=True, help="the separately supplied assignment digest")
    parser.add_argument("--method", choices=("both", "id"), default="both")
    parser.add_argument("--work", type=Path, help="new private directory, required for collection")
    parser.add_argument("--limit", type=int, help="maximum new attempts for this invocation")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--resume", action="store_true", help="continue the original private run")
    mode.add_argument("--check", action="store_true", help="check the assignment without collecting replies")
    args = parser.parse_args()
    try:
        if args.check:
            if args.limit is not None or args.work is not None:
                raise ValueError("--check does not need a workspace or limit")
            state = operator.preflight(args.assignment, system=settings(args.method), expected_sha256=args.sha256)
            print(f"Verified reader {state.reader} and {state.count} requests. No reader called.")
            return
        if args.work is None:
            raise ValueError("use --work for collection")
        system = settings(args.method, args.work if args.resume else None)
        progress = operator.run(args.assignment, args.work, lambda prompt: respond(prompt, method=args.method),
                                system=system, expected_sha256=args.sha256, limit=args.limit, resume=args.resume)
        print(f"{progress.added} new attempts. {progress.recorded}/{progress.total} recorded by the local rule.")
        if progress.submission:
            print("Submission", progress.submission)
        else:
            print("Continue the same run with --resume.")
    except (OSError, KeyError, ValueError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
