"""Recreate both assignments without a model, provider or answer key in either reader."""
from __future__ import annotations

import argparse
from pathlib import Path

from experiments.gguf.prepare import FROZEN
from tools import assign, package_operator
from veritas import study_plan
from veritas.cli import _new_output
from veritas.protocol import Study, encoded, read_file, suites
from . import reader

# Use an allowlist. In particular never copy other experiment data or private journals.
SOURCES = ("__init__.py", "constrained/__init__.py", "constrained/constrained.py", "constrained/reply.gbnf",
           "gguf/__init__.py", "gguf/local_reader.py")


def prepare(out: Path) -> dict:
    task = Study.create(suites(str(FROZEN / "suite")))
    task.verify(FROZEN / "Signal-48.zip")
    if task.packet.sha256 != reader.cpu.TASK:
        raise ValueError("unexpected Signal-48 requests")
    development = Study.create(suites("all"))
    systems = [reader.system(key) for key in reader.MODELS]
    plan = study_plan.create(task, systems, [development.references_sha256], 2)
    runtime = package_operator.runtime()
    runtime["reader.py"] = read_file(Path(reader.__file__))
    for name in SOURCES:
        runtime["experiments/" + name] = read_file(Path(__file__).resolve().parents[1] / name)
    with _new_output(out) as folder:
        pins = {"plan": study_plan.write(folder, plan)}
        for position, key in enumerate(reader.MODELS, 1):
            isolated = folder / key
            for name, blob in runtime.items():
                dest = isolated / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(blob)
            dest = isolated / "assignment"
            pins[key] = assign.issue(task, folder / "plan.json", pins["plan"], position, dest,
                                     disjoint_from=("all",), required_wordings=2)
            if read_file(dest / "Reader.zip") != read_file(FROZEN / "Signal-48.zip"):
                raise ValueError("changed request archive")
        (folder / "pins.json").write_bytes(encoded(pins) + b"\n")
    return pins


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, required=True)
    print(encoded(prepare(parser.parse_args().out)).decode())
