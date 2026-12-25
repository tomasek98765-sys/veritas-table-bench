"""Freeze the six archive comparisons using the reader ZIPs and saved replies only."""

from __future__ import annotations

import argparse
from pathlib import Path

from tools import agreement
from veritas.cli import _new_output
from veritas.protocol import digest, encoded, read_file

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[1]
TASKS = {
    "Districts-576": ("experiments/districts/original", "window", "gru"),
    "Signal-48": ("experiments/signal48/original", "window", "gru"),
    "Territories-80": ("examples/study/territories", "bayes", "tree"),
    "Tables-576": ("examples/study/tables", "bayes", "tree"),
    "Depots-864": ("examples/study/depots", "bayes", "tree"),
    "Wordings-5184": ("examples/study/wording", "bayes", "tree"),
}


def freeze(packets: Path, out: Path):
    pins = {}
    with _new_output(out) as stage:
        for name, (directory, first, second) in TASKS.items():
            source = PROJECT / directory
            packet = packets / (name + ".zip")
            target = stage / name
            result = agreement.run(packet, source / first, source / second, target)
            pins[name] = {key: result[key] for key in ("requests_sha256", "run_sha256", "decisions_sha256")}
            pins[name]["screen_sha256"] = digest(read_file(target / "screen.json"))
            print(name, result["total"], "cases", result["retained"], flush=True)
        (stage / "screens.json").write_bytes(encoded(pins) + b"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packets", required=True, type=Path, help="explore/reader-tasks from the collection")
    parser.add_argument("--out", required=True, type=Path)
    freeze(**vars(parser.parse_args()))
