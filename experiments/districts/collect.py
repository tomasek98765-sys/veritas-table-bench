"""Verify the frozen Districts inputs and collect first replies in two clean folders.

Only data and collection receipts leave the operator folders. This module never grades.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from experiments.signal48 import spec
from experiments.signal48.collect import launch
from tools.package_operator import runtime
from veritas.protocol import digest, encoded, read_file
from .audit_inputs import ROOT, audit, read_pins

SIGNAL = ROOT.parent / "signal48"


def inputs(folder: Path, kind: str) -> dict[str, bytes]:
    files = runtime()
    files["CREDIT.txt"] = read_file(folder / "CREDIT.txt")
    files["invoke.py"] = read_file(ROOT / "invoke.py")
    for name in ("model.py", "spec.py"):
        files[name] = read_file(SIGNAL / name)
    files["weights.npz"] = read_file(SIGNAL / "weights" / (kind + ".npz"))
    spec.check(kind, files["model.py"], files["weights.npz"])
    for name in ("Reader.zip", "assignment.json"):
        files["assignment/" + name] = read_file(folder / kind / name)
    return files


def inventory(files):
    return {name: digest(raw) for name, raw in sorted(files.items())}


def record(work: Path, kind: str, initial: dict, *, expected=576):
    log = work / kind / "log/collection"
    session = read_file(log / "session.json")
    previous = digest(session)
    destination = work / "original" / kind
    destination.mkdir(parents=True, exist_ok=False)
    raw = read_file(log / "submission/responses.jsonl")
    attempts = log / "attempts"
    lines = raw.splitlines(keepends=True)
    if len(lines) != expected or len(list(attempts.iterdir())) != 2 * expected:
        raise ValueError("incomplete collection folder")
    for line in lines:
        response = json.loads(line)
        uid = response["id"]
        start = digest(previous.encode() + encoded([uid, response["prompt_sha256"]]))
        previous = digest(start.encode() + line)
        if (read_file(attempts / (uid + ".start")) != start.encode()
                or read_file(attempts / (uid + ".reply")) != previous.encode() + line):
            raise ValueError("recorded attempt differs from submission")
    if read_file(log / "latest") != start.encode():
        raise ValueError("different final attempt marker")
    receipt = dict(inputs=initial, session=json.loads(session), initial=digest(session),
                   attempts=len(lines), last_start=start, last_reply=previous)
    (destination / "responses.jsonl").write_bytes(raw)
    (destination / "run.json").write_bytes(read_file(log / "submission/run.json"))
    (destination.parent / f"{kind}-receipt.json").write_bytes(encoded(receipt) + b"\n")


def collect(folder: Path, work: Path, *, preflight: bool):
    audit(folder)
    pins = read_pins(folder)
    if work.resolve().is_relative_to(ROOT):
        raise ValueError("choose a new run directory outside the experiment")
    work.mkdir(parents=True, exist_ok=False)
    inventories = {}
    for kind in spec.READERS:
        files = inputs(folder, kind)
        inventories[kind] = inventory(files)
        if (inventories[kind]["assignment/Reader.zip"] != pins["task"]
                or inventories[kind]["assignment/assignment.json"] != pins["assignment"][kind]
                or inventories[kind]["CREDIT.txt"] != pins["credit"]):
            raise ValueError("different task, assignment or credit")
        for name, raw in files.items():
            dest = work / kind / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(raw)
        launch(work / kind, kind, pins["assignment"][kind], check=True)
    if preflight:
        return
    for kind in spec.READERS:
        if inventory({name: read_file(work / kind / name) for name in inventories[kind]}) != inventories[kind]:
            raise ValueError("changed operator inputs")
        launch(work / kind, kind, pins["assignment"][kind], check=False)
    for kind in spec.READERS:
        record(work, kind, inventories[kind])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--preflight", action="store_true", help="check both operators without inference")
    args = parser.parse_args()
    collect(ROOT / "frozen", args.out, preflight=args.preflight)
