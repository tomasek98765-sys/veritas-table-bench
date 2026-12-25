"""Try veritas.reader with a deterministic local rule. No client, API key or model required."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from veritas.baselines import predict
from veritas.protocol import encoded, object_from, read_file
from veritas.reader import run_reader
from veritas.study import example_system


def respond(prompt: str) -> str:
    """This demonstration is the ID-and-name rule. A model should receive the whole prompt."""
    table = json.loads(prompt.split("\n")[-2])
    question, = table["questions"]
    return encoded(predict(question, table["rows"], use_label=True)).decode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, required=True, help="a reader ZIP or its three-file folder")
    parser.add_argument("--work", type=Path, required=True, help="private reader directory")
    parser.add_argument("--limit", type=int, help="maximum new attempts this time")
    parser.add_argument("--resume", action="store_true", help="continue the same run")
    parser.add_argument("--requests-sha256", help="expected digest of requests.jsonl")
    args = parser.parse_args()
    try:
        system = example_system("both")
        if args.resume:
            # Keep the actual start date even if the example resumes after midnight.
            state = object_from(read_file(args.work / "session.json", 16384).decode(), "session")
            system["date"] = state["system"]["date"]
        progress = run_reader(args.packet, args.work, respond, system=system,
                              expected_sha256=args.requests_sha256, limit=args.limit, resume=args.resume)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(f"{progress.added} new attempts. {progress.recorded}/{progress.total} recorded.")
    if progress.submission:
        print(progress.submission)
    else:
        print("Continue the same run with --resume.")


if __name__ == "__main__":
    main()
