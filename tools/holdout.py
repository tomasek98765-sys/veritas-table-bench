"""Build one reproducible, balanced draw of fictional depot records and bilingual questions."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
from pathlib import Path
import re

from veritas.author import COLUMNS, create_authored
from veritas.cli import _new_output
from veritas.data import load_suite
from veritas.ingest import document_names
from veritas.languages import alignment
from veritas.protocol import Study, check_separation, digest, encoded, suites

UNITS = ("kg", "CZK", "min", "m³", "EUR", "kWh", "°C", "l", "cm", "h", "USD", "t")
SITES = (
    "Březový dvůr", "Solná brána", "Javorový sad", "Západní hala", "Věž pod lesem", "Severní rampa",
    "Říční dok", "Nový sklad", "Černý lom", "Tovární blok", "Jižní točna", "Mlýnská cesta",
    "Bell Point", "Outer Quay", "Amber Steps", "High Depot", "Stone Fork", "Upper Terminal",
    "Walnut Hall", "Fox Lane", "Cedar Works", "Middle Park", "Granite Arch", "Fern Wharf",
)
STYLES = (
    ("direct", "Jaká hodnota je uvedena pro kód {id} a název „{label}“?",
     "Which value is listed for code {id} and name “{label}”?"),
    ("earlier-code", "Kód $code na první žádance byl chybný. Kolik je u položky „{label}“ s kódem {id}?",
     "The code $code on the first slip was incorrect. What is the value for “{label}” under code {id}?"),
    ("later-name", "Potřebuji hodnotu pro {id} „{label}“. Poznámka o místě „$name“ patří jiné směně.",
     "I need the value for {id} “{label}”. The note about “$name” belongs to another shift."),
    ("replacement", "Ruším požadavek na „$name“ ($code). Přečti mi místo něj údaj pro „{label}“ ({id}).",
     "Cancel my request for “$name” ($code). Read the entry for “{label}” ({id}) instead."),
    ("full-name", "Záleží i na případném dodatku v názvu. Jaká hodnota patří k položce „{label}“, kód {id}?",
     "Any suffix on the name matters. Which value goes with “{label}”, code {id}?"),
    ("other-record", "Kolik uvádí výkaz pro kód {id} s názvem „{label}“? Údaj $value $unit u $code "
     "s názvem „$name“ je z jiného požadavku.",
     "What does the sheet give for code {id} with the name “{label}”? The $value $unit entry at $code "
     "named “$name” comes from a different request."),
)


def _number(seed: str, *keys) -> int:
    # Stable across Python versions. All choices and the seed are public.
    return int(digest(encoded([seed, *keys])), 16)


def _ordered(seed: str, key: str, doc: int, values) -> list:
    return sorted(values, key=lambda item: _number(seed, key, doc, item))


def _table(seed: str, n: int) -> tuple[list[dict], list[str], list[str]]:
    stems = _ordered(seed, "sites", n, SITES)
    labels = _ordered(seed, "present", n, [s + extra for s in stems[:6] for extra in ("", " II")])
    codes = _ordered(seed, "codes", n, [f"DP{n+1:02d}-{i:03d}" for i in range(100, 124)])
    rows, absent_names = [], []
    for i, label in enumerate(labels):
        scaled = _number(seed, "amount", n, i) % 80000
        sign = "-" if n in (5, 6, 8) and scaled and i % 3 == 1 else ""
        value = f"{sign}{scaled // 100}.{scaled % 100:02d}"
        rows.append({"id": codes[i], "label": label, "value": value, "unit": UNITS[n]})
        # Some missing terms are close to real names. Others are different sites.
        absent_names.append((label + " C") if i % 2 == 0 else stems[6 + i])
    return rows, codes[12:], absent_names


def _recipe(seed: str, documents: dict, stream) -> None:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(COLUMNS)
    for n, doc in enumerate(document_names(len(UNITS))):
        rows, missing_ids, missing_labels = _table(seed, n)
        documents[doc] = rows
        for i, row in enumerate(rows):
            other, withdrawn = rows[(i + 1) % len(rows)], rows[(i + 4) % len(rows)]
            switch = i >= len(STYLES)
            absent_id = switch != bool(n % 2)
            style = STYLES[i % len(STYLES)]
            for language, template in zip(("cs", "en"), style[1:], strict=True):
                text = (template.replace("$code", withdrawn["id"]).replace("$name", withdrawn["label"])
                        .replace("$value", withdrawn["value"]).replace("$unit", withdrawn["unit"]))
                writer.writerow([n + 1, language, text, row["id"], row["label"],
                                 other["id"] if switch else "", "" if switch else other["label"]])
                writer.writerow([n + 1, language, text, missing_ids[i] if absent_id else row["id"],
                                 row["label"] if absent_id else missing_labels[i], "", ""])


def audit(folder: Path) -> Study:
    suite = load_suite(folder)
    study = Study.create({"custom": suite})
    check_separation(study.collection, suites("all"))
    by_cell = Counter((q["doc"], q["lang"], g["status"])
                      for q, g in zip(suite.questions, suite.gold, strict=True))
    expected = {(doc, lang, status): 12 for doc in document_names(12)
                for lang in ("cs", "en") for status in ("answer", "conflict", "unknown")}
    if by_cell != expected or any(len(rows) != 12 for rows in suite.documents.values()):
        raise ValueError("unbalanced table, language or decision counts")
    indices = alignment(suite.questions)
    if len(indices["pairs"]) != 432 or indices["ambiguous_cases"] or indices["unmatched_cases"]:
        raise ValueError("unexpected CS/EN coverage")
    for i, j in indices["pairs"]:
        if (suite.questions[i]["query"] != suite.questions[j]["query"]
                or any(suite.gold[i][k] != suite.gold[j][k] for k in ("status", "value", "unit", "citations"))):
            raise ValueError("CS/EN references differ")
    return study


def generate(target: Path, seed: str) -> dict:
    if not re.fullmatch("[0-9a-f]{16}", seed):
        raise ValueError("use 16 lowercase hexadecimal digits for the public draw seed")
    with _new_output(target) as folder:
        suite, packet = folder / "suite", folder / "packet"
        suite.mkdir()
        packet.mkdir()
        documents = {}
        recipe = folder / "recipe.csv"
        with recipe.open("w", encoding="utf-8", newline="") as output:
            _recipe(seed, documents, output)
        create_authored(suite, documents, recipe)
        study = audit(suite)
        study.packet.write(packet)
        study.verify(packet)
        meta = {"schema": "veritas-depots-v1", "seed": seed, "tables": len(documents),
                "questions": len(study.ids), "styles": [s[0] for s in STYLES],
                "recipe_sha256": digest(recipe.read_bytes()), "requests_sha256": study.packet.sha256,
                "references_sha256": study.references_sha256}
        (folder / "draw.json").write_bytes(encoded(meta) + b"\n")
    return meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="new directory for the suite and packet")
    parser.add_argument("--seed", required=True, help="16 lowercase hexadecimal digits")
    args = parser.parse_args()
    try:
        print(encoded(generate(args.out, args.seed)).decode())
        print("Give the reader only the packet subdirectory.")
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
