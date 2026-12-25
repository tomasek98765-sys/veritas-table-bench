"""Reproduce a CS/EN consistency check with deliberate, fully specified mistakes."""

import argparse
import json
from pathlib import Path

from tools.prices import order_suite
from veritas.baselines import Lookup
from veritas.cli import _new_output
from veritas.dashboard import render
from veritas.data import key
from veritas.languages import diagnose, summary
from veritas.report import build_report, write_report


def variants(case: dict, tables: dict[str, Lookup]) -> tuple[dict, dict]:
    """Use only the structured packet. Never look up a reference answer."""
    doc, lang, query = case["doc"], case["lang"], case["query"]
    clean = tables[doc].predict(case, use_label=True)
    changed = clean.copy()
    selector = (doc, query["id"], query["label"])
    english = lang == "en"
    if (selector, lang) in ((("table-02", "A12", "Start"), "en"),
                            (("table-02", "D11", "Cestování"), "cs")):
        # A stale price in English and a stale currency in Czech.
        changed = tables["table-01"].predict(case, use_label=True)
    elif (selector, lang) in ((("table-01", "B07", "Start"), "en"),
                              (("table-02", "F08", "Rodina Extra"), "cs")):
        # One answer ignores a conflict, the other ignores an absent label.
        changed = tables[doc].predict(case, use_label=False)
    elif selector == ("table-02", "C19", "Start Mini") and english:
        changed["citations"] = ["A12"]
    elif selector == ("table-01", "A12", "Start"):
        changed["citations"] = []  # Consistent and still wrong.
    elif selector == ("table-02", "E03", "Domov, víkend"):
        changed.update(status="abstain" if english else "unknown", unit=None, value=None, citations=[])
    elif selector == ("table-02", "A12", "Plus") and english:
        changed["citations"] = list(reversed(clean["citations"]))
    elif selector == ("table-02", "F08", "Rodina") and english:
        changed["value"] = "+" + clean["value"].replace(".", ",")
    return clean, changed


def revisions(case: dict, tables: dict[str, Lookup]) -> tuple[dict, dict]:
    """Move a stale price from one question to another, preserving the score."""
    clean, before = variants(case, tables)
    query = case["query"]
    if case["lang"] == "en":
        selector = case["doc"], query["id"], key(query["label"])
        if selector == ("table-02", "A12", "start"):
            return before, clean
        if selector == ("table-01", "C19", "start mini"):
            return before, tables["table-02"].predict(case, use_label=True)
    return before, before.copy()


def generate(folder: Path, *, compare_revisions: bool = False) -> dict:
    with _new_output(folder) as out:
        suite = order_suite(out / "suite")
        tables = {doc: Lookup(rows) for doc, rows in suite.documents.items()}
        predict = revisions if compare_revisions else variants
        left, right = zip(*(predict(case, tables) for case in suite.inputs("structured")))
        if compare_revisions:
            names = (("Dříve", "Before"), ("Nyní", "After"))
            note = ("Oba běhy mají 51 z 60 správně a šest rozdílů. V rozboru vyber Nové rozdíly. "
                    "Ukázka přesunula chybu v ceně z A12 na C19.")
            note_en = ("Both runs score 51/60 with six differences. Select New differences in the decision matrix. "
                       "This example moves a price error from A12 to C19.")
        else:
            names = (("Oba údaje", "ID and label"), ("Záměrné chyby", "Injected errors"))
            note = ("Ve 30 dvojicích je šest záměrných rozdílů. Vyber Rozdíly CS / EN a prozkoumej je. "
                    "U další dvojice chybí citace v obou jazycích.")
            note_en = ("Six of 30 pairs differ by design. Select CS / EN differences to inspect them. "
                       "One more pair is missing citations in both languages.")
        report = build_report(suite, [(names[0][0], list(left)), (names[1][0], list(right))], track="structured")
        for run, (_, name_en) in zip(report["runs"], names, strict=True):
            run["name_en"] = name_en
        report.update(view="comparison", note=note, note_en=note_en,
                      title="Před a po změně" if compare_revisions else "Rozdíly CS / EN",
                      title_en="Before and after" if compare_revisions else "CS / EN differences")
        write_report(out, report)
        result = diagnose(report)
        (out / "languages.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                             encoding="utf-8", newline="\n")
    return result


def showcase(folder: Path) -> tuple[dict, dict]:
    """Package both experiments with independent replayable output directories."""
    with _new_output(folder) as out:
        initial = generate(out / "example")
        updated = generate(out / "revisions", compare_revisions=True)
        reports = [json.loads((out / sub / "report.json").read_text(encoding="utf-8"))
                   for sub in ("example", "revisions")]
        (out / "CS-EN.html").write_text(render(*reports), encoding="utf-8", newline="\n")
    return initial, updated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new directory")
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--revisions", action="store_true", help="compare two equal scores with different errors")
    choice.add_argument("--both", action="store_true", help="build both exercises in one portable CS-EN.html")
    args = parser.parse_args()
    try:
        if args.both:
            for result in showcase(args.out):
                print(summary(result))
            print(args.out / "CS-EN.html")
            return
        result = generate(args.out, compare_revisions=args.revisions)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(summary(result))
    print(args.out / "report.html")


if __name__ == "__main__":
    main()
