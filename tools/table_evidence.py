"""Export the 144 tables and 96 questions as CSV for the separate standard-library audit."""

import argparse
import csv
from pathlib import Path

from veritas.cli import _new_output
from veritas.protocol import Study, unpack
from .table_design import groups
from .table_trial import load


def export(study: Study, families: list[dict], destination: Path):
    """Evaluator material. Includes selectors. Never include this in the reader packet."""
    index = groups(study, families)
    source = study.collection["custom"]
    by_uid = {study.ids["custom", q["id"]]: q for q in source.questions}
    prefixes = {}
    for item in study.packet.records:
        q, _ = unpack(item)
        prefix = item["prompt"].removesuffix("\n").rsplit("\n", 1)[0]
        if prefixes.setdefault(q["lang"], prefix) != prefix:
            raise ValueError("inconsistent single-turn instructions")
    with _new_output(destination) as folder:
        for lang in ("cs", "en"):
            (folder / f"instructions-{lang}.txt").write_bytes(prefixes[lang].encode())
        with (folder / "tables.csv").open("x", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["family", "version", "document", "position", "id", "label", "value", "unit"])
            for family in families:
                for version, doc in sorted(family["documents"].items()):
                    for n, row in enumerate(source.documents[doc], 1):
                        writer.writerow([family["family"], version, doc, n, row["id"], row["label"],
                                         row["value"], row["unit"]])
        with (folder / "questions.csv").open("x", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["family", "template", "selector", "language", "requested_id", "requested_label",
                             "question"])
            for group in index:
                q = by_uid[group["requests"]["value"]]
                writer.writerow([group["family"], group["template"], group["selector"], q["lang"],
                                 q["query"]["id"], q["query"]["label"], q["question"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draw", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.out.resolve().is_relative_to(args.draw.resolve()):
            raise ValueError("write evidence outside the draw")
        export(*load(args.draw), args.out)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Evaluator material written to {args.out}. Keep this away from readers.")


if __name__ == "__main__":
    main()
