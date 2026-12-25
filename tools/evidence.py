"""Export a reviewer-only copy of the two experiments in plain CSV and text."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from veritas.data import read_jsonl
from .wording import NAMES, RECORD

ARCHIVE = RECORD.parent / "evidence"


def export(primary: Path, expanded: Path, destination: Path) -> None:
    """Use only the completed draws. No predictions, scores or expected answers."""
    destination.mkdir()
    suite = primary / "suite"
    prompts = read_jsonl(expanded / "packet/requests.jsonl")
    headers, questions = {}, {}
    for record in prompts:
        prefix, body = record["prompt"].removesuffix("\n").rsplit("\n", 1)
        question, = json.loads(body)["questions"]
        lang = question["lang"]
        if headers.setdefault(lang, prefix) != prefix:
            raise ValueError("different instructions for the same language")
        questions[record["id"]] = question
    for lang in ("cs", "en"):
        (destination / f"instructions-{lang}.txt").write_bytes(headers[lang].encode("utf-8"))

    with (destination / "tables.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["document", "id", "label", "value", "unit"])
        for name in sorted((suite / "documents").glob("*.csv")):
            with name.open(encoding="utf-8", newline="") as doc:
                for row in csv.DictReader(doc):
                    writer.writerow([name.stem, row["id"], row["label"], row["value"], row["unit"]])

    originals = {q["id"]: q for q in read_jsonl(suite / "questions.jsonl")}
    pair = {row["id"]: row["pair"] for row in read_jsonl(suite / "gold.jsonl")}
    with (destination / "queries.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["case", "document", "language", "requested_id", "requested_label",
                         "pair", "original_wording", *NAMES])
        for group in read_jsonl(expanded / "groups.jsonl"):
            source = originals[group["case"]]
            forms = [questions[group["forms"][s]["request"]] for s in NAMES]
            original, = [name for name, q in zip(NAMES, forms, strict=True) if q["id"] == group["request"]]
            writer.writerow([source["id"], source["doc"], source["lang"],
                             source["query"]["id"], source["query"]["label"],
                             pair[source["id"]], original, *(q["question"] for q in forms)])


def check_copy(folder: Path) -> None:
    expected = {"instructions-cs.txt", "instructions-en.txt", "queries.csv", "tables.csv"}
    if {p.name for p in folder.iterdir()} != expected:
        raise ValueError("incomplete reviewer data")
    for name in sorted(expected):
        if (folder / name).read_bytes() != (ARCHIVE / name).read_bytes():
            raise ValueError(f"reviewer data changed in {name}")
