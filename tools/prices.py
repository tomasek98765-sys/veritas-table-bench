"""Two fictional price lists. Compare looking in January with using the assigned list."""

import argparse
import json
from pathlib import Path

from veritas.author import create_authored
from veritas.baselines import Lookup, demo_runs
from veritas.cli import _new_output
from veritas.data import Suite, load_suite
from veritas.datasets import create_suite
from veritas.ingest import CsvFormat, import_documents
from veritas.report import build_report, summary_table, write_report
from veritas.scope import diagnose

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
PRICES = (EXAMPLES / "ceny-leden.csv", EXAMPLES / "ceny-unor.csv")
ORDERS = EXAMPLES / "objednavky.csv"
FORMAT = CsvFormat(delimiter="semicolon", columns=("Kód", "Název", "Cena", "Měna"), decimal_comma=True)


def generate(folder: Path) -> dict:
    with _new_output(folder) as out:
        suite_dir = out / "suite"
        suite_dir.mkdir()
        create_suite(PRICES, suite_dir, "both", csv_format=FORMAT)
        suite = load_suite(suite_dir)
        lookups = {doc: Lookup(rows) for doc, rows in suite.documents.items()}
        cases = suite.inputs("text")
        stale = [lookups["table-01"].predict(c, use_label=True) for c in cases]
        assigned = [lookups[c["doc"]].predict(c, use_label=True) for c in cases]
        report = build_report(suite, [("Vždy leden", stale), ("Zadaný měsíc", assigned)], track="text")
        report["runs"][0]["name_en"] = "Always January"
        report["runs"][1]["name_en"] = "Assigned month"
        report.update(
            title="Dva ceníky", title_en="Two price lists",
            note="Leden je table-01, únor table-02. První pravidlo vždy čte leden. Sleduj změny cen, "
                 "měny a dvojici prohozených názvů. Jde o samostatnou ukázku s fiktivními daty.",
            note_en="January is table-01 and February is table-02. The first rule always reads January. "
                    "Look for price changes, a currency switch and swapped labels in this fictional exercise.",
        )
        write_report(out, report)
        (out / "scope.json").write_text(json.dumps(diagnose(report), ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8", newline="\n")
    return report


def order_suite(folder: Path) -> Suite:
    """Create the same authored questions for the text and structured exercises."""
    folder.mkdir()
    documents = import_documents(list(PRICES), sheet=None, csv_format=FORMAT, automatic=False)
    create_authored(folder, documents, ORDERS)
    return load_suite(folder)


def orders(folder: Path) -> dict:
    """Rehearse free-form bilingual orders with the two existing lookup policies."""
    with _new_output(folder) as out:
        suite = order_suite(out / "suite")
        report = build_report(suite, demo_runs(suite, "text"), track="text", demo=True)
        report.update(
            title="Opravy objednávek", title_en="Order corrections",
            note="Dva ceníky a 30 dotazů v češtině i angličtině. Všímej si škrtů, změny měny a "
                 "prohozených názvů. Obě pravidla čtou běžný text. Jde o samostatnou fiktivní ukázku.",
            note_en="Two price lists and 30 requests in Czech and English. Look for corrections, a change "
                    "of currency and swapped names. Both rules read plain text in this separate fictional exercise.",
        )
        write_report(out, report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new directory")
    args = parser.parse_args()
    try:
        report = generate(args.out)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(summary_table(report))
    print(args.out / "report.html")


if __name__ == "__main__":
    main()
