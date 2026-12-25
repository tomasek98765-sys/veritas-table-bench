"""Recheck both operators before collecting either model's first replies."""

from __future__ import annotations

import argparse
from pathlib import Path

from experiments.districts.collect import inputs
from experiments.filters.collect import gather, rule
from veritas.protocol import read_file
from .audit_inputs import FROZEN, ROOT, audit, check, registration, sha

INVOKE = "a014f3f01b1c6655b7f1b2a83182e672931fb0ac2370ef705af22f3fc27ae964"


def materials(reader):
    files = inputs(FROZEN, reader)
    files["invoke.py"] = read_file(ROOT / "invoke.py")
    check(sha(files["invoke.py"]) == INVOKE, "changed isolated operator")
    return files


def collect(out, *, preflight=False):
    check(not out.resolve().is_relative_to(ROOT.parent), "keep collection outside the experiments")
    _, pins = registration(FROZEN)
    audit()
    gather(out, materials, pins, 768, preflight)
    if not preflight:
        rule(out, FROZEN / "window/Reader.zip", "both")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--preflight", action="store_true", help="check inputs with no generation")
    collect(**vars(parser.parse_args()))
