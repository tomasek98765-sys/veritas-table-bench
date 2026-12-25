"""Recreate the registered Filters-756 questions and two matched assignments."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from experiments.signal48 import spec
from tools import assign, filtered_tables, review_run
from veritas import study_plan
from veritas.cli import _new_output
from veritas.protocol import Study, check_separation, digest, encoded, read_file, suites

ROOT = Path(__file__).resolve().parent
SOURCE = "eef1dc6ac451db2de498921ff4008d6d6dbb4f9b2774eb097f7a762f649ee6cb"
PREVIOUS = ("all", *(str(ROOT.parent / task / "frozen/suite") for task in ("signal48", "districts")))
NAME = "Filters-756.zip"


def prepare(out):
    table = ROOT / "municipalities.csv"
    if digest(read_file(table)) != SOURCE:
        raise ValueError("the verified municipality extract changed")
    with _new_output(out) as dest:
        study, _ = filtered_tables.build(table, dest)
        suite = study.collection["custom"]
        if (len(suite.documents) != 54 or any(len(view) != 54 for view in suite.documents.values())
                or Counter(g["status"] for g in suite.gold) != {"answer": 216, "conflict": 216, "unknown": 324}):
            raise ValueError("unexpected question or table coverage")
        prior = []
        for source, task in zip(PREVIOUS, ("public-500", "signal-48", "districts-576"), strict=True):
            earlier = Study.create(suites(source))
            if review_run.REGISTERED_REQUESTS.get(earlier.packet.sha256) != task:
                raise ValueError("earlier task changed")
            check_separation(study.collection, earlier.collection)
            prior.append(earlier.references_sha256)
        # An unseen study plan also checks Depots, Wordings, Tables and Territories.
        systems = []
        for kind in spec.READERS:
            src = ROOT.parent / "signal48"
            spec.check(kind, read_file(src / "model.py"), read_file(src / "weights" / (kind + ".npz")))
            systems.append(spec.declaration(kind))
        plan = study_plan.create(study, systems, prior, None)
        pin = study_plan.write(dest, plan)
        study.packet.write_zip(dest / NAME)
        study.verify(dest / NAME)
        (dest / "CREDIT.txt").write_bytes(read_file(ROOT / "CREDIT.txt"))
        pins = dict(plan=pin, task=digest(read_file(dest / NAME)), assignment={}, source=SOURCE,
                    design=digest(read_file(ROOT / "DESIGN.md")), credit=digest(read_file(dest / "CREDIT.txt")),
                    factors=digest(read_file(dest / "factors.json")))
        for i, reader in enumerate(spec.READERS, 1):
            folder = dest / reader
            pins["assignment"][reader] = assign.issue(study, dest / "plan.json", pin, i, folder,
                                                       disjoint_from=PREVIOUS)
            if read_file(folder / "Reader.zip") != read_file(dest / NAME):
                raise ValueError("different reader input")
        raw = encoded(pins) + b"\n"
        (dest / "pins.json").write_bytes(raw)
    return digest(raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    print(prepare(parser.parse_args().out))
