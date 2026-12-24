"""Lossless field conversion of recorded reader batches. No answer key needed."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def convert(text):
    for line in text.splitlines():
        case, status, value, unit, citations = line.split("\t")
        yield {"id": case, "status": status, "value": None if value == "*" else value,
               "unit": None if unit == "*" else unit,
               "citations": [] if citations == "*" else citations.split(",")}


def recorded_run(suite):
    if suite in ("benchmark", "challenge"):
        folder = ROOT if suite == "benchmark" else ROOT / "challenge"
        sources = [folder / "answers.tsv"]
    elif suite in ("stress", "reference"):
        folder = ROOT / "extended"
        names = ["stress-" + x for x in "abcd"] if suite == "stress" else ["reference"]
        sources = [folder / f"{name}.tsv" for name in names]
    else:
        raise ValueError(f"Unknown recorded suite {suite}")
    for source in sources:
        yield from convert(source.read_text(encoding="utf-8"))


def prediction_file(suite):
    if suite in ("benchmark", "challenge"):
        folder = ROOT if suite == "benchmark" else ROOT / "challenge"
        return folder / "predictions.jsonl"
    return ROOT / "extended" / f"{suite}.jsonl"


if __name__ == "__main__":
    for slug in ("benchmark", "challenge", "stress", "reference"):
        dest = prediction_file(slug)
        records = list(recorded_run(slug))
        with dest.open("w", encoding="utf-8", newline="\n") as out:
            for record in records:
                out.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
