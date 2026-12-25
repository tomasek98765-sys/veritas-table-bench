"""Recompute the four comparisons without a network or model call.

From the project root run python -m tools.replay --out runs/replay.
"""
import argparse
from pathlib import Path

from examples.astra.convert import prediction_file, recorded_run
from veritas.baselines import demo_runs
from veritas.cli import _new_output
from veritas.dashboard import render
from veritas.data import load_suite, read_jsonl
from veritas.report import build_report, summary_table, write_report

ROOT = Path(__file__).resolve().parents[1]
PANELS = {
    "benchmark": (
        "Základní sada", "Core",
        "Pět fiktivních tabulek. Dvě pravidla a jeden zaznamenaný průchod Astry nad CSV.",
        "Five fictional tables. Two lookup rules and one recorded Astra run on CSV files.",
    ),
    "challenge": (
        "Opravené údaje", "Corrections",
        "Fiktivní měření s odvolanými kódy a podobnými názvy. Astra řešila sadu v samostatném chatu.",
        "Fictional readings with withdrawn codes and similar labels. Astra read this batch in a separate chat.",
    ),
    "stress": (
        "Zátěžová sada", "Stress",
        "Osm fiktivních tabulek. Astra řešila čtyři dávky po 80 otázkách. Sleduj rizikové a vynechané odpovědi.",
        "Eight fictional tables. Astra read four batches of 80 questions. Compare unsafe answers and abstentions.",
    ),
    "reference": (
        "Sčítání v USA", "US census",
        "Dva výřezy dat U.S. Census Bureau z let 2010 a 2020. Kódy zůstávají stejné, počty obyvatel se mění.",
        "Two U.S. Census Bureau extracts for 2010 and 2020. The state codes stay the same as the counts change.",
    ),
}
PILOTS = ("benchmark", "challenge")


def comparison(slug):
    title, title_en, note, note_en = PANELS[slug]
    suite = load_suite(ROOT / slug)
    runs = demo_runs(suite, "text")
    recorded = list(recorded_run(slug))
    if recorded != read_jsonl(prediction_file(slug)):
        raise ValueError(f"{slug} TSV and JSONL predictions differ")
    runs.append(("GPT-6.3 Astra Ultra", recorded))
    report = build_report(suite, runs, track="text")
    report["runs"][0]["name_en"] = "ID only"
    report["runs"][1]["name_en"] = "ID and label"
    return dict(report, title=title, title_en=title_en, note=note, note_en=note_en)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new directory")
    parser.add_argument("--with-trains", action="store_true",
                        help="include the separate 1,200-case synthetic departure exercise")
    parser.add_argument("--with-prices", action="store_true",
                        help="include a separate two-month Czech CSV exercise")
    parser.add_argument("--with-orders", action="store_true",
                        help="include a separate bilingual exercise with custom wording")
    args = parser.parse_args()
    try:
        with _new_output(args.out) as folder:
            reports = []
            for slug in PANELS:
                report = comparison(slug)
                dest = folder / slug
                dest.mkdir()
                write_report(dest, report)
                reports.append(report)
                print(report["title_en"])
                print(summary_table(report))
            if args.with_prices:
                from tools.prices import generate as prices

                exercise = prices(folder / "prices")
                print("Separate price exercise, generated questions and local rules only")
                print(summary_table(exercise))
                reports.append(exercise)
            if args.with_orders:
                from tools.prices import orders

                exercise = orders(folder / "orders")
                print("Separate bilingual order exercise, authored cases and local rules only")
                print(summary_table(exercise))
                reports.append(exercise)
            if args.with_trains:
                from tools.scale_demo import generate

                exercise = generate(folder / "trains")
                print("Separate train exercise, generated questions and local rules only")
                print(summary_table(exercise))
                reports.append(exercise)
            (folder / "START.html").write_text(render(*reports), encoding="utf-8", newline="\n")
        print(args.out / "START.html")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
