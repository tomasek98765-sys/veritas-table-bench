"""Verify the frozen row deletions, stage separate readers, collect once and stop before scoring."""

from __future__ import annotations

import argparse
from pathlib import Path

from experiments.districts.collect import inventory, record
from experiments.signal48 import spec
from experiments.signal48.collect import launch
from tools import omission
from tools.package_operator import runtime
from veritas.protocol import read_file
from .audit_inputs import BASES, RECEIPT, ROOT, audit, check, checked

CREDIT = "1527e114accacd96ef99b27e0d78bc1e6350c592482f38d3a71fe33c0ba13d4b"
INVOKE = "4185306aa888d3a3d89f273a3655d9b6134a94c32abece2249cfd1d7e24dd867"
SIGNAL = ROOT.parent / "signal48"


def bases():
    for name, (directory, _, _) in BASES.items():
        src = ROOT.parent / directory
        yield (src / "frozen" / (name + ".zip"), *(src / "original" / k for k in spec.READERS))


def verified_plan():
    receipt = audit()
    study = omission.plan(bases())
    check(omission.verify(study, ROOT / "frozen", RECEIPT) == receipt, "different registration")
    return study, receipt


def files_for(kind, position):
    files = runtime()
    files["CREDIT.txt"] = checked(ROOT / "CREDIT.txt", CREDIT)
    files["invoke.py"] = checked(ROOT / "invoke.py", INVOKE)
    for name in ("model.py", "spec.py"):
        files[name] = read_file(SIGNAL / name)
    files["weights.npz"] = read_file(SIGNAL / "weights" / (kind + ".npz"))
    spec.check(kind, files["model.py"], files["weights.npz"])
    for name in ("Reader.zip", "assignment.json"):
        files["assignment/" + name] = read_file(ROOT / "frozen" / f"reader-{position}" / name)
    return files


def collect(out: Path, *, preflight=False):
    check(not out.resolve().is_relative_to(ROOT.parent), "use a new folder outside the experiments")
    _, receipt = verified_plan()
    out.mkdir(parents=True, exist_ok=False)
    assignments = dict(zip(spec.READERS, receipt["assignments"], strict=True))
    initial = {}
    for position, kind in enumerate(spec.READERS, 1):
        files = files_for(kind, position)
        items = inventory(files)
        check(items["assignment/Reader.zip"] == receipt["packet_sha256"]
              and items["assignment/assignment.json"] == assignments[kind], "unexpected reader material")
        initial[kind] = items
        for path, data in files.items():
            dest = out / kind / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(data)
        launch(out / kind, kind, assignments[kind], check=True)
    if preflight:
        return
    for kind in spec.READERS:
        current = {p.relative_to(out / kind).as_posix(): read_file(p)
                   for p in (out / kind).rglob("*") if p.is_file()}
        check(inventory(current) == initial[kind], "inputs changed after preflight")
        launch(out / kind, kind, assignments[kind], check=False)
    for kind in spec.READERS:
        record(out, kind, initial[kind], expected=342)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--preflight", action="store_true", help="validate only, do not collect")
    args = parser.parse_args()
    collect(args.out, preflight=args.preflight)
