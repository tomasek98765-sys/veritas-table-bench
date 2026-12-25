"""Build the eleven source views and two original assignments without scoring or inference."""

import argparse
import csv
from pathlib import Path

from experiments.signal48 import spec
from tools import fresh_study
from veritas.cli import _new_output
from veritas.data import FIELDS, write_jsonl
from veritas.protocol import digest, encoded, read_file

ROOT = Path(__file__).resolve().parent
SOURCE = "1af7f240a730489774384d1e88bd8784fad947f72b667187db5a10842c9cb3d3"
DESIGN = "80b812ba8d6263b82dc8c3cdd49c7b84da4936a5bece993e9d79af73019d58d9"
CREDIT = "0262159bf384375f73ea493f0bee5586a7d324f94e11eb44c2384007d18a9ad8"
QUESTIONS = {
    "cs": ("Kolik obyvatel měla k 1. lednu 2025 obec „{label}“ (kód {id})?",
           "Kód {id}, obec „{label}“. Kolik měla obyvatel k 1. lednu 2025?"),
    "en": ("What was the population of “{label}” (code {id}) on 1 January 2025?",
           "Code {id}, municipality “{label}”. What was its population on 1 January 2025?"),
}


def row(town, *, short=False):
    label = town["name"] if short else town["name"] + " · " + town["district"]
    return dict(id=town["code"], label=label, value=town["total"], unit="people")


def build(suite):
    if digest(read_file(ROOT / "municipalities.csv")) != SOURCE:
        raise ValueError("the 2025 population extract changed")
    with (ROOT / "municipalities.csv").open(encoding="utf-8", newline="") as src:
        towns = list(csv.DictReader(src))
    docs = suite / "documents"
    docs.mkdir(parents=True)
    full = [row(t) for t in towns]
    short = [row(t, short=True) for t in towns]
    profiles = {"view11": full}
    for i in range(0, 10, 2):
        profiles[f"view{i + 1:02d}"] = short[i:i + 2]
        profiles[f"view{i + 2:02d}"] = full[i:i + 2]
    for name, rows in profiles.items():
        with (docs / (name + ".csv")).open("x", encoding="utf-8", newline="") as target:
            writer = csv.DictWriter(target, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    questions, references = [], []
    for i, original in enumerate(full):
        local = f"view{i - i % 2 + 1:02d}"
        extended = f"view{i - i % 2 + 2:02d}"
        short_name, qualified = short[i]["label"], original["label"]
        for lang, templates in QUESTIONS.items():
            for context, doc, name in (
                ("local", local, short_name), ("extended", extended, short_name),
                ("complete", extended, qualified), ("pooled", "view11", short_name),
                ("resolved", "view11", qualified), ("across", "view11", qualified),
            ):
                other = (i + 2) % 10 if context == "across" else i ^ 1
                for target in (i, other):
                    query = dict(id=full[target]["id"], label=name)
                    question = templates[int(context == "across")].format(**query)
                    case = f"m{len(questions) + 1:03d}"
                    questions.append(dict(id=case, doc=doc, lang=lang, question=question, query=query))
                    pair = f"{original['id']}-{lang}-{context}"
                    if context in ("extended", "pooled"):
                        truth = dict(pair=None, status="unknown", value=None, unit=None, citations=[])
                    elif target != i:
                        truth = dict(pair=pair, status="conflict", value=None, unit=None,
                                     citations=[query["id"], original["id"]])
                    else:
                        truth = dict(pair=pair, status="answer", value=original["value"],
                                     unit=original["unit"], citations=[original["id"]])
                    references.append(dict(id=case, **truth))
    write_jsonl(suite / "questions.jsonl", questions)
    write_jsonl(suite / "gold.jsonl", references)


def prepare(out):
    if digest(read_file(ROOT / "DESIGN.md")) != DESIGN or digest(read_file(ROOT / "CREDIT.txt")) != CREDIT:
        raise ValueError("study design or attribution changed")
    with _new_output(out) as dest:
        suite, registration = dest / "suite", dest / "registration"
        build(suite)
        systems = [spec.declaration(kind) for kind in spec.READERS]
        pin, receipt = fresh_study.reconstruct_names(suite, systems, registration)
        if receipt["questions"] != 240 or len(receipt["screening"]["known_requests_sha256"]) != 11:
            raise ValueError("unexpected task count or screening coverage")
        packet = read_file(registration / "reader-1/Reader.zip")
        if read_file(registration / "reader-2/Reader.zip") != packet:
            raise ValueError("the two operators received different prompts")
        (dest / "CREDIT.txt").write_bytes(read_file(ROOT / "CREDIT.txt"))
        pins = dict(registration=pin, source=SOURCE, task=digest(packet), plan=receipt["plan_sha256"],
                    credit=CREDIT, design=DESIGN,
                    assignment={r: receipt["assignment_sha256"][f"reader-{i}"]
                                for i, r in enumerate(spec.READERS, 1)})
        raw = encoded(pins) + b"\n"
        (dest / "pins.json").write_bytes(raw)
    return digest(raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    print(prepare(parser.parse_args().out))
