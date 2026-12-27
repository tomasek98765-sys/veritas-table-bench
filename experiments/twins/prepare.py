"""Verify the paired orders and issue four prompt-only operator folders."""
from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path
import re

from experiments.gguf.prepare import FROZEN
from experiments.matched.prepare import SOURCES
from tools import assign, package_operator
from veritas import study_plan
from veritas.cli import _new_output
from veritas.data import load_suite
from veritas.protocol import Study, check_separation, digest, encoded, read_file, suites, unpack

from . import reader

ROOT = Path(__file__).resolve().parent
SOURCES_TO_CHECK = ("all", str(FROZEN / "suite"))
LANG = {
    "cs": r"Jakou hodnotu uvádí tabulka pro senzor s ID ([0-9]+) a úplným názvem „([^“]+)“\?",
    "en": r"What reading does the table give for the sensor with ID ([0-9]+) and the full label “([^”]+)”\?",
}


def derive(request: dict) -> tuple[dict, list[dict], dict]:
    """Recover the literal selectors and expected answer from the public prompt alone."""
    q, rows = unpack(request)
    match = re.fullmatch(LANG[q["lang"]], q["question"])
    if not match or len(rows) != 6 or q["doc"] != "sensors":
        raise ValueError("unexpected question or table")
    code, label = match.groups()
    hits = [r for r in rows if r["id"] == code]
    names = [r for r in rows if r["label"] == label]
    if hits and names and hits == names:
        ref = dict(status="answer", value=hits[0]["value"], unit=hits[0]["unit"], citations=[code])
    elif hits and names:
        ref = dict(status="conflict", value=None, unit=None, citations=[code, names[0]["id"]])
    elif hits or names:
        ref = dict(status="unknown", value=None, unit=None, citations=[])
    else:
        raise ValueError("both selectors absent")
    return dict(id=code, label=label), rows, ref


def study() -> Study:
    listed = load_suite(ROOT / "suite")
    rows = listed.documents["sensors"]
    if len(rows) != 6 or len({int(r["id"]) for r in rows}) != 3:
        raise ValueError("expected three pairs of distinct string identifiers")
    for left, right in zip(rows[::2], rows[1::2], strict=True):
        if (int(left["id"]) != int(right["id"]) or left["value"] != right["value"]
                or left["unit"] != right["unit"]):
            raise ValueError("the two measurements do not match")
    swapped = replace(listed, documents={"sensors": [rows[i ^ 1] for i in range(len(rows))]})
    task = Study.create({"listed": listed, "swapped": swapped})
    if len(task.packet.records) != reader.COUNT or task.packet.sha256 != reader.PACKET:
        raise ValueError("expected the frozen pair of row orders")
    prompts = {p["id"]: p for p in task.packet.records}
    for order, part in task.collection.items():
        counts = {(lang, status): 0 for lang in LANG for status in ("answer", "conflict", "unknown")}
        for q, gold in zip(part.questions, part.gold, strict=True):
            query, table, ref = derive(prompts[task.ids[order, q["id"]]])
            if (query != q["query"] or table != part.documents["sensors"]
                    or any(gold[k] != value for k, value in ref.items())):
                raise ValueError("public prompt and stored reference disagree")
            counts[q["lang"], ref["status"]] += 1
        if set(counts.values()) != {6}:
            raise ValueError("unbalanced language or decision")
    return task


def development(task: Study) -> list[str]:
    earlier = []
    for name in SOURCES_TO_CHECK:
        collection = suites(name)
        check_separation(task.collection, collection)
        earlier.append(Study.create(collection).references_sha256)
    return earlier


def prepare(out: Path) -> dict:
    task = study()
    systems = [reader.system(key) for key in reader.MODELS]
    plan = study_plan.create(task, systems, development(task), None)
    runtime = package_operator.runtime()
    runtime["reader.py"] = read_file(Path(reader.__file__))
    for name in SOURCES:
        runtime["experiments/" + name] = read_file(ROOT.parent / name)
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
                                     disjoint_from=SOURCES_TO_CHECK)
            packet = digest(read_file(dest / "Reader.zip"))
            if pins.setdefault("packet", packet) != packet:
                raise ValueError("readers received different requests")
        (folder / "pins.json").write_bytes(encoded(pins) + b"\n")
    return pins


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, required=True)
    print(encoded(prepare(parser.parse_args().out)).decode())
