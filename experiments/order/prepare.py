"""Pin two word orders of the public filtered tables with matched reader assignments."""

from __future__ import annotations

import argparse
from pathlib import Path

from experiments.filters import audit_inputs as base
from experiments.signal48 import spec
from tools import assign, filtered_tables
from veritas import study_plan, wordings
from veritas.cli import _new_output
from veritas.protocol import digest, encoded, read_file

ROOT = Path(__file__).resolve().parent
NAME = "Order-1512.zip"


def prepare(out):
    base.audit()
    table = base.ROOT / "municipalities.csv"
    with _new_output(out) as dest:
        study, _ = filtered_tables.build(table, dest, orders=True)
        groups = wordings.group_requests(study, 2)
        if len(groups["groups"]) != 756:
            raise ValueError("expected 756 complete groups of two wordings")
        operators = [dict(spec.declaration(kind), exposure="public") for kind in spec.READERS]
        plan = study_plan.create(study, operators, [], 2)
        pin = study_plan.write(dest, plan)
        study.packet.write_zip(dest / NAME)
        study.verify(dest / NAME)
        (dest / "CREDIT.txt").write_bytes(read_file(base.ROOT / "CREDIT.txt"))
        pins = dict(plan=pin, task=digest(read_file(dest / NAME)), assignment={}, parent=base.PINS,
                    design=digest(read_file(ROOT / "DESIGN.md")), credit=digest(read_file(dest / "CREDIT.txt")),
                    factors=digest(read_file(dest / "factors.json")))
        for i, reader in enumerate(spec.READERS, 1):
            folder = dest / reader
            pins["assignment"][reader] = assign.issue(study, dest / "plan.json", pin, i, folder,
                                                       required_wordings=2)
            if read_file(folder / "Reader.zip") != read_file(dest / NAME):
                raise ValueError("different reader input")
        raw = encoded(pins) + b"\n"
        (dest / "pins.json").write_bytes(raw)
    return digest(raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    print(prepare(parser.parse_args().out))
