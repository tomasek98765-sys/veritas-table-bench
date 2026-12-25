"""Stage independent local operators, verify both assignments, then collect once.

The launch directory never receives evaluation data, development prompts,
training code, the second model's weights or files from the other run.
This is file separation for audited code, not a security sandbox.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys

from tools import package_operator
from veritas.protocol import digest, encoded, object_from, read_file
from . import spec

ROOT = Path(__file__).resolve().parent


def stage(kind, source: Path, destination: Path, pin: str):
    files = package_operator.runtime()
    for name in ("model.py", "invoke.py", "spec.py"):
        files[name] = read_file(ROOT / name)
    files["weights.npz"] = read_file(ROOT / "weights" / (kind + ".npz"))
    spec.check(kind, files["model.py"], files["weights.npz"])
    for name in ("assignment.json", "Reader.zip"):
        files["assignment/" + name] = read_file(source / name)
    if digest(files["assignment/assignment.json"]) != pin:
        raise ValueError("wrong assignment digest")
    destination.mkdir(parents=True, exist_ok=False)
    for filename, blob in sorted(files.items()):
        path = destination / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blob)
    return {f: digest(data) for f, data in sorted(files.items())}


def launch(folder: Path, kind: str, pin: str, *, check: bool):
    cmd = [sys.executable, "-IB", "invoke.py", kind, pin]
    if check:
        cmd.append("--check")
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ}
    env.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", LC_ALL="C.UTF-8")
    subprocess.run(cmd, cwd=folder.resolve(), env=env, stdin=subprocess.DEVNULL, check=True)


def collect(frozen: Path, pins_sha256: str, out: Path, *, check: bool):
    pins_blob = read_file(frozen / "pins.json")
    if digest(pins_blob) != pins_sha256:
        raise ValueError("different assignment pins")
    pins = object_from(pins_blob.decode(), "pins.json")
    out.mkdir(parents=True, exist_ok=False)
    for kind in spec.READERS:
        pin = pins["assignment"][kind]
        inventory = stage(kind, frozen / kind, out / kind, pin)
        if inventory["assignment/Reader.zip"] != pins["task"]:
            raise ValueError("different tasks")
        (out / (kind + "-inputs.json")).write_bytes(encoded(inventory) + b"\n")
        launch(out / kind, kind, pin, check=True)
    if check:
        return
    for kind in spec.READERS:
        launch(out / kind, kind, pins["assignment"][kind], check=False)
    # Copy only the data-only returns after BOTH operators finish. Never score here.
    for kind in spec.READERS:
        submission = out / kind / "log/collection/submission"
        returns = out / "returns" / kind
        returns.mkdir(parents=True)
        for name in ("run.json", "responses.jsonl"):
            (returns / name).write_bytes(read_file(submission / name))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frozen", type=Path, required=True)
    ap.add_argument("--pins-sha256", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--check", action="store_true", help="verify inputs only, without a single generation")
    args = ap.parse_args()
    collect(args.frozen, args.pins_sha256, args.out, check=args.check)
