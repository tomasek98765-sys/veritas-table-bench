"""Recreate the registered task and rescore both saved submissions. No network."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas.cli import main as veritas
from veritas.protocol import digest, encoded, read_file

from . import audit, draw, spec

PINS = "ca251d8365676b5d5e842ee8fcf6ec9199c73028aa77ae9ba8677b99005e1c96"
ROOT = Path(__file__).resolve().parent


def _compare(left, right):
    if read_file(left) != read_file(right):
        raise ValueError(f"changed bytes for {right.name}")


def verify(out: Path, *, inference=False):
    # Keep the original attempts immutable, including their actual date.
    if out.exists() or out.is_symlink() or out.resolve().is_relative_to(ROOT):
        raise ValueError("use a new output directory outside the evidence folder")
    frozen = ROOT / "frozen"
    if digest(read_file(frozen / "pins.json")) != PINS:
        raise ValueError("different assignment registration")
    if encoded(audit.analyze()) + b"\n" != read_file(ROOT / "results/recount.json"):
        raise ValueError("independent recount differs")
    with TemporaryDirectory() as temp:
        rebuilt = Path(temp) / "rebuilt"
        pins = draw.build((ROOT / "draw-seed.txt").read_text(encoding="ascii").strip(), rebuilt)
        if pins["plan"] != audit.PLAN:
            raise ValueError("different regenerated plan")
        for path in rebuilt.rglob("*"):
            if path.is_file():
                _compare(path, frozen / path.relative_to(rebuilt))
        print("Identical task, plan, interfaces and assignments.")
        if inference:
            # Repeat the original configuration only as a byte-level reproducibility test.
            # The throwaway manifests are never presented as new unseen evaluations.
            from .collect import collect
            replay = Path(temp) / "verification-only"
            collect(rebuilt, PINS, replay, check=False)
            for kind in spec.READERS:
                _compare(replay / "returns" / kind / "responses.jsonl", ROOT / "original" / kind / "responses.jsonl")
                if (replay / (kind + "-inputs.json")).read_bytes() != encoded(
                        json.loads((ROOT / "original" / (kind + "-receipt.json")).read_bytes())["inputs"]
                ) + b"\n":
                    raise ValueError("different reader inputs")
            print("Replayed 96/96 archived responses with identical bytes.")
    args = ["study", "score", "--suite", str(frozen / "suite"), "--packet", str(frozen / "Signal-48.zip"),
            "--disjoint-from", "all", "--require-wordings", "2", "--plan", str(frozen / "plan.json"),
            "--plan-sha256", audit.PLAN, "--html", "--junit", "--changes", "--out", str(out)]
    for kind in spec.READERS:
        args.extend(["--run", str(ROOT / "original" / kind)])
    if veritas(args) != 0:
        raise ValueError("evaluation did not complete")
    for path in (ROOT / "results").iterdir():
        if path.name != "recount.json":
            _compare(out / path.name, path)
    receipt = encoded(audit.analyze(out)) + b"\n"
    if receipt != read_file(ROOT / "results/recount.json"):
        raise ValueError("different paired counts")
    (out / "recount.json").write_bytes(receipt)
    print("All 96 original verdicts and both readers' totals independently reconciled.")
    print("The JUnit failures describe the models' answers. They are retained by design.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--inference", action="store_true", help="also regenerate replies with NumPy 2.3.5")
    args = ap.parse_args()
    verify(args.out, inference=args.inference)
