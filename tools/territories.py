"""Build a public Czech Statistical Office pilot with an evaluator suite and a reader ZIP."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
from pathlib import Path

from veritas.cli import _new_output
from veritas.data import FIELDS, load_suite, write_jsonl
from veritas.protocol import Study, check_separation, digest, encoded, read_file, suites
from veritas.study_plan import _check_depots, _check_tables
from veritas.territories import PACKET, REFERENCES

ARCHIVE = Path(__file__).resolve().parents[1] / "examples/study/territories"
CELLS = "b61bc85ad58a74889b416b9657558bd3beabad00f86bcfb069be2f74e5deb548"

# Each tuple names the intent, current code and label, and the second (conflict)
# selector when present. Keep the two translations parallel, including distractors.
INTENTS = (
    ("prague", "CZ010", "Hlavní město Praha", ("id", "CZ01"),
     "Vyhledej {field} pro kód {id} a název „{label}“.",
     "Look up {field} for code {id} and name “{label}”."),
    ("central", "CZ020", "Středočeský kraj", ("label", "Střední Čechy"),
     "Oprava původního požadavku na CZ02. Teď potřebuji {field} pro kód {id} a název „{label}“.",
     "Correction to my earlier request for CZ02. I now need {field} for code {id} and name “{label}”."),
    ("city", "CZ0323", "Plzeň-město", ("id", "CZ0324"),
     "Ruším požadavek na „Plzeňský kraj“ (CZ032). Zjisti místo něj {field} pro „{label}“ ({id}).",
     "I withdraw the request for “Plzeňský kraj” (CZ032). Find {field} for “{label}” ({id}) instead."),
    ("south", "CZ0324", "Plzeň-jih", ("label", "Plzeň-sever"),
     "Zjisti {field} pro kód {id} a název „{label}“. Vynech CZ0323 „Plzeň-město“, patří k jinému dotazu.",
     "Find {field} for code {id} and name “{label}”. Leave out CZ0323 “Plzeň-město”, which belongs to a different query."),
    ("absent-code", "CZ0322", "Plzeň-jih", None,
     "V tomto výřezu vyhledej {field} pro „{label}“ s kódem {id}.",
     "In this extract, look up {field} for “{label}” with code {id}."),
    ("absent-name", "CZ0323", "Klatovy", None,
     "Potřebuji {field} z přiložené tabulky pro kód {id} a název „{label}“.",
     "I need {field} from the supplied table for code {id} and name “{label}”."),
)
MEASURES = {
    "people": {"cs": "celkový počet obyvatel", "en": "the total population"},
    "years": {"cs": "průměrný věk všech obyvatel", "en": "the average age of all residents"},
}


def source() -> list[dict]:
    data = read_file(ARCHIVE / "cells.csv")
    if digest(data) != CELLS:
        raise ValueError("the checked Czech Statistical Office extract changed")
    rows = list(csv.DictReader(data.decode().splitlines()))
    if len(rows) != 16 or any(int(r["men"]) + int(r["women"]) != int(r["people"]) for r in rows):
        raise ValueError("the component populations disagree with the published totals")
    return rows


def _cases(doc: str, year: str, metric: str, table: list[dict]):
    ids = {x["id"]: x for x in table}
    names = {x["label"]: x["id"] for x in table}
    for intent, code, label, edit, cs, en in INTENTS:
        for lang, pattern in (("cs", cs), ("en", en)):
            field = MEASURES[metric][lang] + (f" k 1. 1. {year}" if lang == "cs" else f" on 1 January {year}")
            active = {"id": code, "label": label}
            pair = f"{doc}-{intent}-{lang}" if edit else None
            for status in (("answer", "conflict") if edit else ("unknown",)):
                query = dict(active)
                if status == "conflict":
                    query[edit[0]] = edit[1]
                text = pattern.format(field=field, **query)
                question = dict(doc=doc, lang=lang, question=text, query=query)
                value = ids[code]["value"] if status == "answer" else None
                unit = metric if status == "answer" else None
                evidence = [] if status == "unknown" else sorted({query["id"], names[query["label"]]})
                gold = dict(status=status, value=value, unit=unit, citations=evidence, pair=pair)
                yield (question, gold, intent)


def build(folder: Path) -> Study:
    cells = source()
    suite = folder / "suite"
    docs = suite / "documents"
    docs.mkdir(parents=True)
    records = []
    for year in ("2024", "2025"):
        for metric in MEASURES:
            doc = f"czso-{year}-{metric}"
            rows = [dict(id=r["id"], label=r["label"], value=r[metric], unit=metric)
                    for r in cells if r["year"] == year]
            with (docs / f"{doc}.csv").open("x", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
            records.extend(_cases(doc, year, metric, rows))

    records.sort(key=lambda item: digest(encoded(item[0])))
    questions, references, intents = [], [], {}
    for index, (q, g, intent) in enumerate(records, 1):
        uid = f"cz{index:03d}"
        questions.append(dict(id=uid, **q))
        references.append(dict(id=uid, **g))
        intents[uid] = intent
    if Counter(item["status"] for item in references) != {"answer": 32, "conflict": 32, "unknown": 16}:
        raise ValueError("expected 80 pilot cases")
    write_jsonl(suite / "questions.jsonl", questions)
    write_jsonl(suite / "gold.jsonl", references)
    (folder / "intents.json").write_bytes(encoded(intents) + b"\n")
    notice = (ARCHIVE / "README.md").read_text(encoding="utf-8")
    plan = (ARCHIVE.parents[2] / "docs/territories-plan.md").read_text(encoding="utf-8")
    (suite / "SOURCES.md").write_bytes(notice.replace("../../../docs/territories-plan.md", "plan.md").encode())
    local = plan.replace("../examples/study/territories/README.md", "SOURCES.md")
    local = local.replace("[BernoulliNB and decision tree](study-plan.md#freeze-before-sampling)",
                          "BernoulliNB and decision tree (see docs/study-plan.md in the source distribution)")
    (suite / "plan.md").write_bytes(local.encode())
    (suite / "cells.csv").write_bytes((ARCHIVE / "cells.csv").read_bytes())
    study = Study.create({"custom": load_suite(suite)})
    check_separation(study.collection, suites("all"))
    _check_depots(study)
    _check_tables(study)
    if (study.packet.sha256, study.references_sha256) != (PACKET, REFERENCES):
        raise ValueError("the pilot questions or references differ from the checked version")
    return study


def prepare(out: Path) -> Study:
    with _new_output(out) as folder:
        study = build(folder)
        path = folder / "Territories-80.zip"
        study.packet.write_zip(path)
        study.verify(path)
    return Study.create({"custom": load_suite(out / "suite")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new directory for evaluator files and reader inputs")
    args = parser.parse_args()
    try:
        study = prepare(args.out)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print("80 requests, two dates, two measures, two languages. Public diagnostic pilot.")
    print("Requests SHA-256", study.packet.sha256)
    print("References SHA-256", study.references_sha256)
    print("Give the reader only", args.out / "Territories-80.zip")


if __name__ == "__main__":
    main()
