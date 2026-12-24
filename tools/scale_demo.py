"""Generate a separate, bilingual workload with 200 fictional station readings."""

import argparse
import csv
import json
from pathlib import Path

from veritas.baselines import demo_runs
from veritas.cli import _new_output
from veritas.data import FIELDS, load_suite
from veritas.datasets import create_suite
from veritas.report import breakdown, build_report, summary_table, write_report

STOPS = ("Nádraží", "Pod lesem", "Pískovna", "U růže", "Náměstí",
         "Město, jih", "Vinohrady", "Jezero", "Nábřeží", "U školy")


def readings(lines: int = 10):
    """Each platform pair has two similar names and opposite signed offsets."""
    for line in range(1, lines + 1):
        for stop, name in enumerate(STOPS, 1):
            ticks = (line * 137 + stop * 31) % 6000
            for platform, sign in ((1, ""), (2, "-")):
                code = f"S{line:02}-{stop:02}-{platform}"
                label = f"{name} L{line:02}" + (", II" if platform == 2 else "")
                yield [code, label, f"{sign}{ticks // 100}.{ticks % 100:02}", "s"]


def generate(folder: Path, *, xlsx: bool = False) -> dict:
    with _new_output(folder) as out:
        if xlsx:
            try:
                from openpyxl import Workbook
            except ImportError as exc:
                raise ValueError("--xlsx needs the optional openpyxl==3.1.5 reader") from exc
            table = out / "stations.xlsx"
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Data"
            sheet.append(FIELDS)
            for row in readings():
                sheet.append(row)
            workbook.save(table)
            workbook.close()
        else:
            table = out / "stations.csv"
            with table.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file, lineterminator="\n")
                writer.writerow(FIELDS)
                writer.writerows(readings())
        suite_dir = out / "suite"
        suite_dir.mkdir()
        create_suite(table, suite_dir, "both")
        suite = load_suite(suite_dir)
        report = build_report(suite, demo_runs(suite, "text"), track="text", demo=True)
        report.update(
            title="Odjezdy vlaků", title_en="Train departures",
            note="Samostatná ukázka dvou pravidel nad 200 fiktivními záznamy. Záporný čas znamená "
                 "dřívější odjezd. Porovnej obě pravidla u podobných názvů nástupišť.",
            note_en="Separate exercise with two rules and 200 fictional readings. Negative times mean early "
                    "departures. Compare the two rules on similar platform names.",
        )
        write_report(out, report)
        (out / "breakdown.json").write_text(
            json.dumps(breakdown(report, "lang"), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8", newline="\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new directory")
    parser.add_argument("--xlsx", action="store_true", help="generate and import an Excel file")
    args = parser.parse_args()
    try:
        report = generate(args.out, xlsx=args.xlsx)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(summary_table(report))
    print(args.out / "report.html")


if __name__ == "__main__":
    main()
