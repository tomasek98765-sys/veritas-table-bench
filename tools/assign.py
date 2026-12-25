"""Project one planned reader and its three-file task from a trusted evaluator checkout."""

from __future__ import annotations

import argparse
from pathlib import Path

from veritas import STUDY_VERSION, study_plan
from veritas.cli import _new_output
from veritas.protocol import (MAX_BYTES, PROTOCOL, Study, check_separation, digest, encoded,
                              object_from, read_file, suites)
from . import assigned_reader


def issue(study: Study, plan: Path, plan_sha256: str, position: int, out: Path, *,
          disjoint_from: tuple[str, ...] = (), required_wordings: int | None = None) -> str:
    """Export only one selected system. Return the assignment digest for separate delivery."""
    assigned_reader._digest(plan_sha256, "plan")
    if type(position) is not int or position < 1:
        raise ValueError("reader positions start at 1")
    checked = []
    for name in disjoint_from:
        development = suites(name)
        check_separation(study.collection, development)
        checked.append(Study.create(development).references_sha256)
    study_plan.verify(plan, plan_sha256, study, checked, required_wordings, [])
    raw = read_file(plan, study_plan.MAX_PLAN)
    if digest(raw) != plan_sha256:
        raise ValueError("the verified plan changed before export")
    systems = object_from(raw.decode(), "plan.json")["systems"]
    if position > len(systems):
        raise ValueError("reader position outside the recorded plan")
    with _new_output(out) as folder:
        path = folder / "Reader.zip"
        study.packet.write_zip(path)
        data = {
            "schema": assigned_reader.SCHEMA, "protocol": PROTOCOL, "version": STUDY_VERSION,
            "plan_sha256": plan_sha256, "reader": position, "system": systems[position - 1],
            "requests_sha256": study.packet.sha256, "count": len(study.packet.records),
            "packet_sha256": digest(read_file(path, MAX_BYTES + 1024 * 1024)),
        }
        description = encoded(data) + b"\n"
        (folder / "assignment.json").write_bytes(description)
        fingerprint = digest(description)
        assigned_reader._load(folder, fingerprint)
    return fingerprint


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", required=True, help="same trusted suite or folder used when planning")
    parser.add_argument("--disjoint-from", action="append", default=[], help="repeat all development checks")
    parser.add_argument("--require-wordings", type=int, help="match any required number of wordings")
    parser.add_argument("--plan", type=Path, required=True, help="trusted plan.json")
    parser.add_argument("--plan-sha256", required=True, help="previously recorded plan digest")
    parser.add_argument("--reader", type=int, required=True, help="one-based reader position")
    parser.add_argument("--out", type=Path, required=True, help="new folder for this reader alone")
    args = parser.parse_args()
    try:
        study = Study.create(suites(args.suite))
        fingerprint = issue(study, args.plan, args.plan_sha256, args.reader, args.out,
                            disjoint_from=tuple(args.disjoint_from), required_wordings=args.require_wordings)
        print(f"Reader {args.reader}, {len(study.packet.records)} requests. No reader called.")
        print("Share only the two files in", args.out)
        print("Supply this assignment SHA-256 separately", fingerprint)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
