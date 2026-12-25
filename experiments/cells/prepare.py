"""Materialize the registered Beroun cell experiment. No model calls or scores."""

from __future__ import annotations

import argparse
import csv
from itertools import product
from pathlib import Path

from experiments.signal48 import spec
from tools import fresh_study
from veritas.cli import _new_output
from veritas.data import FIELDS, write_jsonl
from veritas.protocol import digest, encoded, read_file

ROOT = Path(__file__).resolve().parent
SOURCE = "23e1e756ba217a9b1ad22d28a8eb304034442f82b9772193abdd5fa59a5d9b27"
GROUPS = {"men": "muži / men", "women": "ženy / women"}
YEARS = ("2024", "2025")
AXES = ("direct", "year", "column")
WORDING = {
    "cs": ("Jaký byl k 1. lednu počet obyvatel pro „{label}“ (buňka {id})?", " Vynech „{label}“ ({id})."),
    "en": ("What was the population on 1 January for “{label}” (cell {id})?", " Ignore “{label}” ({id})."),
}


def selected():
    data = read_file(ROOT / "population.csv")
    if digest(data) != SOURCE:
        raise ValueError("the verified ČSÚ selection changed")
    rows = list(csv.DictReader(data.decode().splitlines()))
    if len(rows) != 54 or len({r["code"] for r in rows}) != 54:
        raise ValueError("incorrect municipality count")
    for row in rows:
        for year in YEARS:
            if sum(int(row[g + "_" + year]) for g in GROUPS) != int(row["total_" + year]):
                raise ValueError("incorrect population sum")
        if (any(row[f"men_{y}"] == row[f"women_{y}"] for y in YEARS)
                or any(row[f"{g}_2024"] == row[f"{g}_2025"] for g in GROUPS)):
            yield row


def observations(municipalities):
    addresses = product((r["code"] for r in municipalities), YEARS, GROUPS)
    ordered = sorted(addresses, key=lambda a: digest(("beroun-v1|" + "|".join(a)).encode()))
    codes = {address: f"B{i:03d}" for i, address in enumerate(ordered, 1)}
    for index, item in enumerate(municipalities):
        rows = {}
        for year, group in product(YEARS, GROUPS):
            rows[year, group] = dict(id=codes[item["code"], year, group],
                                     label=f"{item['name']} · {year} · {GROUPS[group]}",
                                     value=item[group + "_" + year], unit="people")
        # In a year-major two by two grid, bit 1 toggles year and bit 0 toggles column.
        original = list(rows.values())
        visible = [original[i ^ (index % 4)] for i in range(4)]
        yield item, original, visible


def cases(original, doc):
    for pos, target in enumerate(original):
        for lang, (base, tail) in WORDING.items():
            for axis, excluded, rival in (("direct", None, 3), ("year", 2, 1), ("column", 1, 2)):
                suffix = "" if excluded is None else tail.format(**original[pos ^ excluded])
                pair = "-".join((target["id"], lang, axis))
                for conflict in (False, True):
                    label = original[pos ^ rival if conflict else pos]
                    query = dict(id=target["id"], label=label["label"])
                    prompt = dict(doc=doc, lang=lang, question=base.format(**query) + suffix, query=query)
                    if conflict:
                        truth = dict(status="conflict", citations=[target["id"], label["id"]], value=None, unit=None)
                    else:
                        truth = dict(status="answer", citations=[target["id"]], value=target["value"], unit="people")
                    yield prompt, dict(truth, pair=pair)


def build(suite):
    rows = list(selected())
    if len(rows) != 12:
        raise ValueError("unexpected number of tied municipalities")
    docs = suite / "documents"
    docs.mkdir(parents=True)
    prompts, refs = [], []
    for item, original, visible in observations(rows):
        doc = "beroun-" + item["code"]
        with (docs / (doc + ".csv")).open("x", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(visible)
        for question, answer in cases(original, doc):
            uid = f"b{len(prompts)+1:03d}"
            prompts.append(dict(question, id=uid))
            refs.append(dict(answer, id=uid))
    write_jsonl(suite / "questions.jsonl", prompts)
    write_jsonl(suite / "gold.jsonl", refs)


def prepare(out):
    with _new_output(out) as dest:
        suite, registration = dest / "suite", dest / "registration"
        build(suite)
        systems = [spec.declaration(kind) for kind in spec.READERS]
        pin, receipt = fresh_study.reconstruct_beroun(suite, systems, registration)
        if receipt["questions"] != 576 or len(receipt["screening"]["known_requests_sha256"]) != 9:
            raise ValueError("check the study size and list of screened tasks")
        packet = read_file(registration / "reader-1/Reader.zip")
        if read_file(registration / "reader-2/Reader.zip") != packet:
            raise ValueError("unequal reader inputs")
        (dest / "CREDIT.txt").write_bytes(read_file(ROOT / "CREDIT.txt"))
        pins = dict(registration=pin, source=SOURCE, task=digest(packet), plan=receipt["plan_sha256"],
                    credit=digest(read_file(dest / "CREDIT.txt")), design=digest(read_file(ROOT / "DESIGN.md")),
                    assignment={r: receipt["assignment_sha256"][f"reader-{i}"]
                                for i, r in enumerate(spec.READERS, 1)})
        raw = encoded(pins) + b"\n"
        (dest / "pins.json").write_bytes(raw)
    return digest(raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    print(prepare(parser.parse_args().out))
