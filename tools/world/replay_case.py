"""Copy a public Signal-48 prompt, inspect an archived reply or check one answer offline."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

from veritas.protocol import encoded, read_file
from veritas.scoring import _errors
from veritas.submission import parse_reply
from veritas.world.engine import MAX_OUTPUT
from .recording import CASES, JOURNALS, build


def grade(sample: dict, output: str) -> dict:
    """Return only public reference fields and verdicts. Never include submitted text."""
    request, item = sample["request"], sample["item"]
    parsed, failure = parse_reply(dict(id=request["id"], output=output, outcome="response"))
    errors = [failure] if failure else _errors(item["gold"], parsed)
    return dict(case=item["group"], prompt_sha256=request["prompt_sha256"],
                expected={k: v for k, v in item["gold"].items() if k != "pair"},
                passed=not errors, failure=failure, errors=errors)


def export(path: Path | None, data: bytes) -> None:
    if path is None:
        sys.stdout.buffer.write(data)
    else:
        with path.open("xb") as target:
            target.write(data)


def read_reply(name: str) -> str:
    if name == "-":
        data = sys.stdin.buffer.read(MAX_OUTPUT + 1)
        if len(data) > MAX_OUTPUT:
            raise ValueError(f"reply exceeds {MAX_OUTPUT} bytes")
    else:
        data = read_file(Path(name), limit=MAX_OUTPUT)
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("the reply file must be UTF-8") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = parser.add_subparsers(dest="action", required=True)
    for command, label in (("prompt", "export the original prompt only, without the key"),
                           ("first", "export the unedited output of a recorded model"),
                           ("score", "check a single raw reply and print JSON without echoing it")):
        p = actions.add_parser(command, help=label, description=label, allow_abbrev=False)
        p.add_argument("case", choices=CASES, metavar="CASE", help="public question ID, s01 to s48")
        if command == "first":
            p.add_argument("model", choices=tuple(JOURNALS))
        if command == "score":
            p.add_argument("reply", help="UTF-8 text file or - for standard input")
            p.add_argument("--require-pass", action="store_true", help="exit with status 1 on a failed answer")
        else:
            p.add_argument("--out", type=Path, help="write the exact bytes to a new file instead of stdout")
    args = parser.parse_args()
    try:
        sample = build()["cases"][args.case]
        if args.action == "score":
            result = grade(sample, read_reply(args.reply))
            export(None, encoded(result) + b"\n")
            if args.require_pass and not result["passed"]:
                return 1
        else:
            text = (sample["request"]["prompt"] if args.action == "prompt" else
                    sample["replies"][args.model]["output"])
            export(args.out, text.encode("utf-8"))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
