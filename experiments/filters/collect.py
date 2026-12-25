"""Collect isolated first replies and two separate rule controls. Never grade here."""

from __future__ import annotations

import argparse
from pathlib import Path

from experiments.districts.collect import inputs, inventory, record
from experiments.signal48 import spec
from experiments.signal48.collect import launch
from veritas.protocol import Requests, read_file
from veritas.study import example

from .audit_inputs import ROOT, audit, check, registration, sha

INVOKE = "83cda3e068c4f0d369f2242e1ad678b763dfee7ff8977412475a58ed3da5f588"
RULES = ("id", "both")
FROZEN = ROOT / "frozen"


def materials(reader):
    files = inputs(FROZEN, reader)
    files["invoke.py"] = read_file(ROOT / "invoke.py")
    check(sha(files["invoke.py"]) == INVOKE, "changed operator code")
    return files


def collect(out, *, preflight=False):
    check(not out.resolve().is_relative_to(ROOT.parent), "use a new folder outside the experiments")
    audit()
    _, pins = registration(FROZEN)
    gather(out, materials, pins, 756, preflight)
    if not preflight:
        for method in RULES:
            rule(out, FROZEN / "Filters-756.zip", method)


def gather(out, files_for, pins, count, preflight):
    out.mkdir(parents=True, exist_ok=False)
    initial = {}
    for reader in spec.READERS:
        files = files_for(reader)
        initial[reader] = inventory(files)
        check(initial[reader]["assignment/Reader.zip"] == pins["task"]
              and initial[reader]["assignment/assignment.json"] == pins["assignment"][reader]
              and initial[reader]["CREDIT.txt"] == pins["credit"], "unexpected assignment")
        for path, data in files.items():
            dest = out / reader / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(data)
        launch(out / reader, reader, pins["assignment"][reader], check=True)
    if preflight:
        return
    for reader in spec.READERS:
        root = out / reader
        active = {p.relative_to(root).as_posix(): read_file(p) for p in root.rglob("*") if p.is_file()}
        check(inventory(active) == initial[reader], "different operator files")
        launch(root, reader, pins["assignment"][reader], check=False)
    for reader in spec.READERS:
        record(out, reader, initial[reader], expected=count)


def rule(out, path, method):
    packet = Requests.load(path)
    target = out / "original" / method
    target.mkdir()
    example(packet, method).write(target)
    print("Rule", method, len(packet.records), packet.sha256)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--preflight", action="store_true", help="check the assignments without collecting replies")
    args = parser.parse_args()
    collect(args.out, preflight=args.preflight)
