"""Issue the two constrained Signal-48 assignments. Requires only the standard library."""
from __future__ import annotations

import argparse
from pathlib import Path

from tools import assign, package_operator
from veritas import study_plan
from veritas.cli import _new_output
from veritas.protocol import Study, encoded, read_file, suites
from experiments.gguf.prepare import FROZEN
from . import constrained as adapter


def prepare(out: Path) -> dict:
    task = Study.create(suites(str(FROZEN / "suite")))
    task.verify(FROZEN / "Signal-48.zip")
    if task.packet.sha256 != adapter.cpu.TASK:
        raise ValueError("unexpected Signal-48 requests")
    development = Study.create(suites("all"))
    systems = [adapter.system(kind) for kind in adapter.cpu.MODELS]
    plan = study_plan.create(task, systems, [development.references_sha256], 2)
    with _new_output(out) as folder:
        pins = {"plan": study_plan.write(folder, plan)}
        for position, kind in enumerate(adapter.cpu.MODELS, 1):
            reader = folder / kind
            files = package_operator.runtime()
            for src in (Path(adapter.__file__), Path(adapter.cpu.__file__), adapter.GRAMMAR):
                files[src.name] = read_file(src)
            for name, blob in files.items():
                dest = reader / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(blob)
            dest = reader / "assignment"
            pins[kind] = assign.issue(task, folder / "plan.json", pins["plan"], position, dest,
                                      disjoint_from=("all",), required_wordings=2)
            if read_file(dest / "Reader.zip") != read_file(FROZEN / "Signal-48.zip"):
                raise ValueError("changed request archive")
        (folder / "pins.json").write_bytes(encoded(pins)+b"\n")
    return pins


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    print(encoded(prepare(parser.parse_args().out)).decode())
