"""Build matched question variants from the frozen Beroun direct controls."""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil

from experiments.cells import audit_inputs as parent
from experiments.signal48 import spec
from tools import assign
from veritas import study_plan, wordings
from veritas.cli import _new_output
from veritas.data import load_suite, write_jsonl
from veritas.protocol import Study, digest, encoded, read_file

ROOT = Path(__file__).resolve().parent
SENTENCES = {
    "source": {"cs": "Použij pouze přiloženou tabulku.", "en": "Use only the supplied table."},
    "selectors": {"cs": "Zkontroluj kód i popis buňky.", "en": "Check both the cell code and the label."},
}


def build(dest):
    original = parent.FROZEN / "suite"
    docs = dest / "suite/documents"
    shutil.copytree(original / "documents", docs)
    base = load_suite(original)
    questions, references = [], []
    for q, g in zip(base.questions, base.gold, strict=True):
        if not g["pair"].endswith("-direct"):
            continue
        for reminder, texts in SENTENCES.items():
            text = texts[q["lang"]]
            for where in ("before", "after"):
                parts = (text, q["question"]) if where == "before" else (q["question"], text)
                key = f"p{len(questions)+1:03d}"
                questions.append(dict(q, id=key, question=" ".join(parts)))
                references.append(dict(g, id=key, pair=f"{g['pair']}-{reminder}-{where}"))
    write_jsonl(dest / "suite/questions.jsonl", questions)
    write_jsonl(dest / "suite/gold.jsonl", references)
    study = Study.create({"custom": load_suite(dest / "suite")})
    if len(wordings.group_requests(study, 4)["groups"]) != 192:
        raise ValueError("need four variants of every direct Beroun request")
    return study


def prepare(out):
    original = parent.audit()
    with _new_output(out) as dest:
        study = build(dest)
        if set(original).intersection(row["id"] for row in study.packet.records):
            raise ValueError("repeated Beroun request")
        # These are variants of already measured questions. Do not claim fresh exposure.
        readers = [dict(spec.declaration(r), exposure="public") for r in spec.READERS]
        plan = study_plan.create(study, readers, [], 4)
        pin = study_plan.write(dest, plan)
        (dest / "CREDIT.txt").write_bytes(read_file(parent.ROOT / "CREDIT.txt"))
        pins = dict(plan=pin, parent=parent.PINS, design=digest(read_file(ROOT / "DESIGN.md")),
                    credit=digest(read_file(dest / "CREDIT.txt")), assignment={})
        for i, reader in enumerate(spec.READERS, 1):
            folder = dest / reader
            pins["assignment"][reader] = assign.issue(study, dest / "plan.json", pin, i, folder,
                                                       required_wordings=4)
            study.verify(folder / "Reader.zip")
            identity = digest(read_file(folder / "Reader.zip"))
            if pins.setdefault("task", identity) != identity:
                raise ValueError("unequal packets")
        raw = encoded(pins) + b"\n"
        (dest / "pins.json").write_bytes(raw)
    return digest(raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    print(prepare(parser.parse_args().out))
