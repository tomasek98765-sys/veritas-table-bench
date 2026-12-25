"""Verify a single reader assignment against an independent digest before any calls."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass
from inspect import iscoroutinefunction
from pathlib import Path
import re

from veritas import STUDY_VERSION
from veritas.batches import is_link
from veritas.cli import _new_output
from veritas.packets import _inventory
from veritas.protocol import MAX_BYTES, PROTOCOL, Requests, digest, encoded, object_from, read_file
from veritas import reader
from veritas.submission import check_conditions, validate_system

SCHEMA = "veritas-assignment-v1"
MAX_ASSIGNMENT = 32768
FILES = {"assignment.json", "Reader.zip"}
FIELDS = {"schema", "version", "protocol", "plan_sha256", "reader", "system",
          "requests_sha256", "packet_sha256", "count"}


def _digest(value, field):
    if type(value) is not str or not re.fullmatch("[0-9a-f]{64}", value):
        raise ValueError(f"expected a lowercase SHA-256 digest for {field}")


@dataclass(frozen=True)
class Ready:
    """A descriptive receipt only. Running, resuming and recovery each repeat the checks."""

    assignment_sha256: str
    plan_sha256: str
    requests_sha256: str
    reader: int
    count: int


def _load(folder: Path, expected_sha256: str) -> tuple[dict, bytes]:
    _digest(expected_sha256, "assignment")
    _inventory(folder, FILES)
    raw = read_file(folder / "assignment.json", MAX_ASSIGNMENT)
    if digest(raw) != expected_sha256:
        raise ValueError("assignment differs from the separately supplied SHA-256 digest")
    data = object_from(raw.decode("utf-8"), "assignment.json")
    if (set(data) != FIELDS or raw != encoded(data) + b"\n"
            or (data["schema"], data["protocol"], data["version"]) != (SCHEMA, PROTOCOL, STUDY_VERSION)
            or type(data["reader"]) is not int or data["reader"] < 1
            or type(data["count"]) is not int or data["count"] < 1):
        raise ValueError("unexpected assignment fields, encoding, position, count or version")
    for field in ("plan_sha256", "requests_sha256", "packet_sha256"):
        _digest(data[field], field)
    planned = data["system"]
    validate_system(planned, planning=True)
    if "date" in planned:
        raise ValueError("the plan must omit the collection date")
    check_conditions([planned], require_known=True)
    packet = folder / "Reader.zip"
    if digest(read_file(packet, MAX_BYTES + 1024 * 1024)) != data["packet_sha256"]:
        raise ValueError("Reader.zip differs from the assignment")
    requests = Requests.load(packet)
    if requests.sha256 != data["requests_sha256"] or len(requests.records) != data["count"]:
        raise ValueError("prompt bytes or count differ from the assignment")
    return data, raw


def _checked(folder: Path, system: dict, expected_sha256: str) -> tuple[Ready, bytes, dict]:
    data, raw = _load(folder, expected_sha256)
    validate_system(system)
    if encoded({k: v for k, v in system.items() if k != "date"}) != encoded(data["system"]):
        raise ValueError("declared identity, settings or exposure differ from this reader assignment")
    # Keep the actual start date, and reconstruct the rest from the verified bytes.
    checked = dict(data["system"], date=system["date"])
    receipt = Ready(expected_sha256, data["plan_sha256"], data["requests_sha256"],
                    data["reader"], data["count"])
    return receipt, raw, checked


def preflight(assignment: str | Path, *, system: dict, expected_sha256: str) -> Ready:
    """Read and validate the task and actual declaration without grading, writing files or making calls."""
    return _checked(Path(assignment), system, expected_sha256)[0]


def _workspace(work: Path, folder: Path, raw: bytes, *, resume: bool) -> Path:
    if work.resolve().is_relative_to(folder.resolve()) or folder.resolve().is_relative_to(work.resolve()):
        raise ValueError("keep the private workspace separate from the assignment")
    if resume:
        if (is_link(work) or not work.is_dir()
                or {p.name for p in work.iterdir()} != {"assignment.json", "collection"}
                or is_link(work / "collection") or not (work / "collection").is_dir()):
            raise ValueError("expected the original private assignment workspace")
        if read_file(work / "assignment.json", MAX_ASSIGNMENT) != raw:
            raise ValueError("the workspace belongs to a different assignment, position or plan")
    else:
        with _new_output(work) as stage:
            (stage / "assignment.json").write_bytes(raw)
    return work / "collection"


def _bind(assignment, workspace, system, expected_sha256, *, resume):
    folder = Path(assignment)
    check, raw, checked = _checked(folder, system, expected_sha256)
    work = _workspace(Path(workspace), folder, raw, resume=resume)
    return folder / "Reader.zip", work, dict(system=checked, expected_sha256=check.requests_sha256)


def run(assignment: str | Path, workspace: str | Path,
        respond: Callable[[str], str | reader.NoReply], *, system: dict, expected_sha256: str,
        limit: int | None = None, resume: bool = False) -> reader.Progress:
    """Pass one exact user message at a time to a synchronous, separately authorized callback."""
    if not callable(respond) or iscoroutinefunction(respond) or iscoroutinefunction(getattr(respond, "__call__", None)):
        raise TypeError("respond must be a synchronous callable")
    if type(resume) is not bool or (limit is not None and (type(limit) is not int or limit < 1)):
        raise ValueError("use a boolean resume and a positive integer limit")
    packet, work, options = _bind(assignment, workspace, system, expected_sha256, resume=resume)
    return reader.run_reader(packet, work, respond, limit=limit, resume=resume, **options)


def inspect(assignment: str | Path, workspace: str | Path, *, system: dict,
            expected_sha256: str) -> reader.Progress:
    """Revalidate the inputs and private log. Never make another request."""
    packet, work, options = _bind(assignment, workspace, system, expected_sha256, resume=True)
    return reader.inspect_run(packet, work, **options)


def finish_pending(assignment: str | Path, workspace: str | Path, request_id: str,
                   result: str | reader.NoReply, *, system: dict, expected_sha256: str) -> reader.Progress:
    """Save only the known outcome of the first attempt after an interruption."""
    packet, work, options = _bind(assignment, workspace, system, expected_sha256, resume=True)
    return reader.finish_pending(packet, work, request_id, result, **options)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assignment", required=True, type=Path, help="folder with assignment.json and Reader.zip")
    parser.add_argument("--sha256", required=True, help="expected digest of assignment.json, supplied separately")
    parser.add_argument("--system", required=True, type=Path, help="actual settings JSON with the start date")
    parser.add_argument("--inspect", type=Path, help="also verify an existing private workspace")
    args = parser.parse_args()
    try:
        system = object_from(read_file(args.system, 16384).decode(), "system")
        options = dict(system=system, expected_sha256=args.sha256)
        check = preflight(args.assignment, **options)
        if args.inspect is not None:
            state = inspect(args.assignment, args.inspect, **options)
            print(f"Recorded {state.recorded}/{state.total}. Pending {state.pending or 'none'}.")
        print(f"Verified reader {check.reader} and {check.count} requests. No reader called.")
        print("Plan SHA-256", check.plan_sha256)
        print("Requests SHA-256", check.requests_sha256)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
