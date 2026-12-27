"""Write or check the two GitHub-readable tables. No models or network required."""
from __future__ import annotations

import argparse

from veritas.protocol import read_file
from .board import studies
from .hosted import labels
from .portable import ROOT

DOCS = ROOT / "docs"
DEMO = "https://tomasek98765-sys.github.io/veritas-table-bench/"
NOTES = {
    "en": (
        "Compare two columns in the same table. Each table uses a single set of prompts and generation "
        "settings. The studies differ in task, training or decoding. A combined ranking would hide these differences.",
        "The four fictional tables in Signal-48 have two wordings per query in both languages. Districts-576 "
        "reuses rows from Czech Statistical Office tables. Related questions can fail together, so these fractions "
        "describe only the recorded attempts.",
        "The [archived Astra example](results.md#design-and-limits) used batches and lacked an exact model "
        "snapshot. It cannot be placed alongside these paired single-question runs.",
        "Check the tables and re-score the four studies with public replies using Python 3.10 or later. "
        "Choose unused output directories. The earlier free-form study allows only an aggregate check.",
    ),
    "cs": (
        "Porovnávej vždy dva sloupce jedné tabulky. Oba modely v ní dostaly stejná zadání se stejným nastavením "
        "generování. Studie se liší úlohou, tréninkem nebo způsobem generování. Společný žebříček by rozdíly zakryl.",
        "Signal-48 používá čtyři smyšlené tabulky a dvě znění každého dotazu v obou jazycích. Districts-576 "
        "opakovaně používá řádky z tabulek Českého statistického úřadu. Příbuzné otázky mohou selhat společně, "
        "proto výsledky popisují pouze tyto pokusy.",
        "[Archivovaný příklad s Astrou](results.md#design-and-limits) používal dávky otázek a přesné označení "
        "verze modelu nebylo dostupné. S těmito dvojicemi měřenými po jedné otázce ho nelze přímo srovnat.",
        "S Pythonem 3.10 nebo novějším si můžeš ověřit tabulky a přepočítat čtyři studie se zveřejněnými "
        "odpověďmi. Zvol dosud nepoužité výstupní složky. Ve starší studii s volným výstupem lze "
        "zkontrolovat jen souhrny.",
    ),
}


def render(code: str) -> bytes:
    w = labels()[code]
    intro, scope, archive, command = NOTES[code]
    language = "[English](model-results.md)" if code == "cs" else "[Česky](model-results.cs.md)"
    lines = [f"# Veritas · {w['board']}", "", f"{language} · [{w['board']}]({DEMO}?models=1#{code})",
             "", intro, "", scope, ""]
    measures = (("exact", "exact"), ("cs", "passCs"), ("en", "passEn"), ("grounded", "grounded"),
                ("unsupported", "unsupported"), ("invalid", "invalid"))
    for s in studies():
        name = s["name"]
        mode = {"gguf": "plain", "constrained": "constrained", "matched": "size"}.get(name, "trained")
        method_name = "Qwen2.5 · Q8_0" if name == "matched" else w[mode]
        labels_line = " | ".join(m["model"] for m in s["models"])
        lines += [f"## {s['task']} · {method_name}", "", w[mode + "Note"], "",
                  f"| {w['measure']} | {labels_line} |", "| --- | ---: | ---: |"]
        for key, label in measures:
            cells = [w[label]]
            for model in s["models"]:
                pair = model["values"][key]
                cells.append(f"{pair[0]}/{pair[1]}" if pair else "—")
            lines.append("| " + " | ".join(cells) + " |")
        method = f"../experiments/{name}/README" + (".cs.md" if code == "cs" else ".md")
        sources = [f"{w['started']} {s['date']}", f"[{w['method']}]({method})", f"[{w['evidence']}](../{s['report']})"]
        if s.get("cases"):
            sources.append(f"[{w['cases']}](../{s['cases']})")
        if name == "constrained":
            lines += ["", w["signalNote"]]
        lines += ["", " · ".join(sources), ""]
        if all(m["source"] for m in s["models"]):
            refs = [f"[{m['model']}](../{m['source']})" for m in s["models"]]
            lines += [" · ".join([w["raw"], *refs]), ""]
    lines += [f"## {w['how']}", "", w["readExact"], "", w["readGround"], "", w["readMissing"], "",
              archive, "", command, "", "~~~sh", "python -BS -m tools.world.results_page",
              "python -BS -m experiments.constrained.verify",
              "python -BS -m experiments.matched.verify",
              "python -BS -m experiments.signal48.verify --out runs/signal-check",
              "python -BS -m experiments.districts.verify --out runs/districts-check",
              "python -BS -m unittest experiments.gguf.test_results.PublicResults.test_signal_aggregate_is_bound_to_the_earlier_plan",
              "~~~", ""]
    return "\n".join(lines).encode()


def files() -> dict:
    return {DOCS / "model-results.md": render("en"), DOCS / "model-results.cs.md": render("cs")}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--write", action="store_true", help="regenerate both tracked Markdown files")
    args = parser.parse_args()
    pages = files()
    if args.write:
        for path, content in pages.items():
            path.write_bytes(content)
    if any(read_file(k) != v for k, v in pages.items()):
        raise SystemExit("published model tables disagree with the paired reports")
    print(f"Verified the English and Czech tables against {len(studies())} separate studies.")


if __name__ == "__main__":
    main()
