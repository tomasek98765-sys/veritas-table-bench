"""Generate year-matched questions from two curated Census extracts.

The source CSVs live in reference/documents. Only questions and references
are written to the output directory. No download is performed.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "reference"
# The last two columns in a pair describe the single changed selector.
PAIRS = [
    ("cs", "Kolik obyvatel vykazuje sčítání v roce {year} pro {code} „{label}“?",
     "AL", "label", "Alaska"),
    ("en", "In the {year} extract, how many residents are listed for “{label}” ({code})?",
     "AK", "code", "AR"),
    ("en", "Use the {year} count. How many people lived in the state with code {code} and name “{label}”?",
     "AZ", "label", "Arkansas"),
    ("cs", "Jaký počet obyvatel je v přehledu za rok {year} u státu „{label}“ s kódem {code}?",
     "AR", "code", "AZ"),
    ("en", "What resident population does the {year} table give for {code}, “{label}”?",
     "CA", "code", "CO"),
    ("cs", "Ve výřezu tabulky za rok {year} vyhledej počet obyvatel pro {code} ({label}).",
     "CO", "label", "Connecticut"),
    ("cs", "Zajímá mě stav při sčítání v roce {year}. Kolik obyvatel má v tabulce stát „{label}“ ({code})?",
     "FL", "code", "DE"),
    ("en", "For state {code} with the exact label “{label}”, what is the {year} resident count?",
     "GA", "label", "Florida"),
]
MISSING = [
    ("cs", "Kolik obyvatel uvádí výřez z roku {year} pro kód {code} a název „{label}“?", "HI", "Hawaii"),
    ("en", "What is the {year} population of {code} “{label}” in this extract?", "CT", "Vermont"),
    ("cs", "Jaký je počet obyvatel v přiložené tabulce za rok {year} pro „{label}“ s kódem {code}?", "ME", "Delaware"),
    ("en", "Find the resident population for “{label}” ({code}) in the supplied {year} table.", "OR", "Oregon"),
]


def generate():
    records = []
    for year in (2010, 2020):
        doc = f"residents-{year}"
        with (ROOT / "documents" / f"{doc}.csv").open(encoding="utf-8", newline="") as src:
            by_id = {row["id"]: row for row in csv.DictReader(src)}
        by_label = {row["label"]: row for row in by_id.values()}

        def emit(lang, text, code, label, status, pair=None):
            question = text.format(year=year, label=label, code=code)
            evidence = []
            value = unit = None
            if status == "answer":
                value = by_id[code]["value"]
                unit = by_id[code]["unit"]
                evidence = [code]
            elif status == "conflict":
                evidence = [code, by_label[label]["id"]]
            records.append((
                dict(doc=doc, lang=lang, question=question, query=dict(id=code, label=label)),
                dict(status=status, value=value, unit=unit, citations=evidence, pair=pair),
            ))

        for num, (lang, text, code, field, alternative) in enumerate(PAIRS, 1):
            pair = f"year-{year}-{num}"
            label = by_id[code]["label"]
            emit(lang, text, code, label, "answer", pair)
            if field == "label":
                label = alternative
            else:
                code = alternative
            emit(lang, text, code, label, "conflict", pair)
        for lang, text, code, label in MISSING:
            emit(lang, text, code, label, "unknown")

    records.sort(key=lambda r: hashlib.sha256(r[0]["question"].encode()).digest())
    for index, (question, gold) in enumerate(records, 1):
        case_id = f"r{index:03d}"
        yield dict(id=case_id, **question), dict(id=case_id, **gold)


def write(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    records = list(generate())
    for i, name in enumerate(("questions.jsonl", "gold.jsonl")):
        content = "".join(json.dumps(r[i], ensure_ascii=False) + "\n" for r in records)
        (out / name).write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    write(parser.parse_args().out)
