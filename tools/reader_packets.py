"""Recreate the exact input batches for the recorded text pilots, without references."""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil

from veritas.cli import _new_output
from veritas.data import load_suite, write_jsonl

ROOT = Path(__file__).resolve().parents[1]
BATCHES = {
    "stress-a": ("stress", ("apiary", "cold-store")),
    "stress-b": ("stress", ("harbor", "kilns")),
    "stress-c": ("stress", ("looms", "optics")),
    "stress-d": ("stress", ("trams", "turbines")),
    "reference": ("reference", ("residents-2010", "residents-2020")),
}


def export_batch(name, directory):
    slug, doc_ids = BATCHES[name]
    suite = load_suite(ROOT / slug)
    inputs = [q for q in suite.inputs("text") if q["doc"] in doc_ids]
    (directory / "documents").mkdir(parents=True)
    for doc in doc_ids:
        source = suite.root / "documents" / (doc + ".csv")
        shutil.copyfile(source, directory / "documents" / source.name)
    write_jsonl(directory / "questions.jsonl", inputs)
    shutil.copyfile(ROOT / "examples/astra/extended/task.txt", directory / "task.txt")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with _new_output(args.out) as folder:
        for name in BATCHES:
            export_batch(name, folder / name)
