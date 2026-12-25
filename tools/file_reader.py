"""A resumable local rule for the file-based single-turn study. No network or key."""

from __future__ import annotations

import argparse
from pathlib import Path

from veritas.baselines import predict
from veritas.protocol import Requests, encoded, object_from, read_file, unpack
from veritas.study import example_system
from veritas.study_files import inspect_workspace
from veritas.submission import validate_system


def _start(system: Path, already_started: bool) -> None:
    declared = example_system("both")
    if already_started:
        previous = object_from(read_file(system, 16384).decode("utf-8"), "rule metadata")
        validate_system(previous)
        if previous != dict(declared, date=previous["date"]):
            raise ValueError("the saved rule version or settings changed. Use a new workspace.")
        return
    # Never overwrite another reader's metadata.
    with system.open("xb") as stream:
        stream.write(encoded(declared) + b"\n")


def read(packet_dir: Path, workspace: Path, system: Path, limit: int | None) -> int:
    if limit is not None and limit < 1:
        raise ValueError("use a positive --limit")
    if any(system.resolve().is_relative_to(path.resolve()) for path in (packet_dir, workspace)):
        raise ValueError("keep the rule metadata outside the packet and workspace")

    packet = Requests.load(packet_dir)
    progress = inspect_workspace(packet, workspace)
    if progress.pending:
        raise ValueError("an earlier attempt is still pending. Check the original attempt before continuing.")
    _start(system, bool(progress.records))
    requests = {row["id"]: row for row in packet.records}
    todo = progress.missing[:limit]
    for uid in todo:
        prompt = read_file(workspace / "prompts" / (uid + ".txt")).decode("utf-8")
        question, rows = unpack(dict(requests[uid], prompt=prompt))
        marker = workspace / "replies" / (uid + ".pending")
        target = marker.with_suffix(".txt")
        # One worker per folder. A crash leaves a visible marker, never a silent retry.
        marker.touch(exist_ok=False)
        raw = encoded(predict(question, rows, use_label=True))
        with target.open("xb") as stream:
            stream.write(raw)
        marker.unlink()
    return len(todo)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, required=True, help="directory created with study split")
    parser.add_argument("--system", type=Path, required=True, help="metadata file for this local rule")
    parser.add_argument("--limit", type=int, help="process at most this many missing requests")
    args = parser.parse_args()
    try:
        count = read(args.packet, args.workspace, args.system, args.limit)
        print(f"Saved {count} new replies from the local ID-and-label rule. No answers graded.")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
