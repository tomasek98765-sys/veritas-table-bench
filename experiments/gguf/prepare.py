"""Prepare the prospective, explicitly public GGUF pilot. No model or network needed."""

from __future__ import annotations

import argparse
from pathlib import Path

from tools import assign, package_operator
from veritas import study_plan
from veritas.cli import _new_output
from veritas.protocol import Study, digest, encoded, read_file, suites
from . import local_reader

ROOT = Path(__file__).resolve().parent
FROZEN = ROOT.parent / "signal48/frozen"


def build(out: Path):
    with _new_output(out) as folder:
        study = Study.create(suites(str(FROZEN / "suite")))
        study.verify(FROZEN / "Signal-48.zip")
        if study.packet.sha256 != local_reader.TASK:
            raise ValueError("different public task")
        public = Study.create(suites("all"))
        systems = [local_reader.specification(kind) for kind in local_reader.MODELS]
        spec = study_plan.create(study, systems, [public.references_sha256], 2)
        fingerprint = study_plan.write(folder, spec)
        pins = {"plan": fingerprint}
        for pos, kind in enumerate(local_reader.MODELS, 1):
            entry = folder / kind
            files = package_operator.runtime()
            files["local_reader.py"] = read_file(ROOT / "local_reader.py")
            for name, blob in files.items():
                dest = entry / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(blob)
            pins[kind] = assign.issue(study, folder / "plan.json", fingerprint, pos,
                                      entry / "assignment", disjoint_from=("all",), required_wordings=2)
            if digest(read_file(entry / "assignment/Reader.zip")) != digest(read_file(FROZEN / "Signal-48.zip")):
                raise ValueError("changed public prompts")
        (folder / "pins.json").write_bytes(encoded(pins) + b"\n")
    return pins


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    result = build(parser.parse_args().out)
    print("PUBLIC TEST PLAN ONLY. NO MODEL RUNS OR SCORES.")
    print(encoded(result).decode())
