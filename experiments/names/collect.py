"""Collect the frozen two-reader Names task, with no scoring or answer repair."""

from __future__ import annotations

import argparse
from pathlib import Path

from experiments.filters.collect import gather, rule
from experiments.signal48 import spec
from tools import fresh_study
from tools.package_operator import runtime
from veritas.protocol import read_file
from .audit_inputs import ROOT, FROZEN, audit, check, registration, sha

# The operator consumes exactly 240 single-turn prompts and never loads a suite.
INVOKE = "2dfe0ce0895eb6921e0205812388edda58139d5c6a78371df9af3a29223325e8"


def materials(reader):
    slot = spec.READERS.index(reader) + 1
    assignment = FROZEN / "registration" / f"reader-{slot}"
    source = ROOT.parent / "signal48"
    files = runtime()
    files["CREDIT.txt"] = read_file(FROZEN / "CREDIT.txt")
    files["invoke.py"] = read_file(ROOT / "invoke.py")
    check(sha(files["invoke.py"]) == INVOKE, "changed isolated operator")
    for name in ("model.py", "spec.py"):
        files[name] = read_file(source / name)
    files["weights.npz"] = read_file(source / "weights" / (reader + ".npz"))
    spec.check(reader, files["model.py"], files["weights.npz"])
    for name in ("Reader.zip", "assignment.json"):
        files["assignment/" + name] = read_file(assignment / name)
    return files


def collect(out, *, preflight=False):
    check(not out.resolve().is_relative_to(ROOT.parent), "keep collection outside the experiments")
    _, pins = registration(FROZEN)
    audit()
    fresh_study.verify(FROZEN / "suite", FROZEN / "registration", pins["registration"])
    gather(out, materials, pins, 240, preflight)
    if not preflight:
        for control in ("id", "both"):
            rule(out, FROZEN / "registration/reader-1/Reader.zip", control)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--preflight", action="store_true", help="check inputs with no generation")
    collect(**vars(parser.parse_args()))
