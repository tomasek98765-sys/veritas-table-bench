"""Stage the two approved local readers and preserve both first runs before grading."""

from __future__ import annotations

import argparse
from pathlib import Path

from experiments.districts.collect import inputs
from experiments.filters.collect import gather, rule
from veritas.protocol import read_file
from .audit_inputs import ROOT, audit, check, registration, sha

FROZEN = ROOT / "frozen"
INVOKE = "4223836dfb3b5de2867f797b144786720fa4a99dd04f0687db025cb5b485fe46"


def materials(reader):
    files = inputs(FROZEN, reader)
    files["invoke.py"] = read_file(ROOT / "invoke.py")
    check(sha(files["invoke.py"]) == INVOKE, "changed operator code")
    return files


def collect(out, *, preflight=False):
    check(not out.resolve().is_relative_to(ROOT.parent), "use a new folder outside the experiments")
    audit()
    _, pins = registration(FROZEN)
    gather(out, materials, pins, 1512, preflight)
    if not preflight:
        rule(out, FROZEN / "Order-1512.zip", "both")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--preflight", action="store_true")
    args = parser.parse_args()
    collect(args.out, preflight=args.preflight)
