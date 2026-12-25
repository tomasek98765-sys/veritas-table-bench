"""Reproduce a CS/EN consistency check with deliberate, fully specified mistakes."""

import argparse
import json
from pathlib import Path

from tools.prices import order_suite
from veritas.baselines import Lookup
from veritas.cli import _new_output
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


def generate(folder: Path) -> dict:
    with _new_output(folder) as out:
        suite = order_suite(out / "suite")
        tables = {doc: Lookup(rows) for doc, rows in suite.documents.items()}
        responses = [variants(case, tables) for case in suite.inputs("structured")]
        clean, changed = zip(*responses)
        report = build_report(suite, [("Oba údaje", list(clean)), ("Záměrné chyby", list(changed))],
                              track="structured")
        report["runs"][0]["name_en"] = "ID and label"
        report["runs"][1]["name_en"] = "Injected errors"
        report.update(
            view="comparison", title="Rozdíly CS / EN", title_en="CS / EN differences",
            note="Ve 30 dvojicích je šest záměrných rozdílů. Vyber Rozdíly CS / EN a prozkoumej je. "
                 "U další dvojice chybí citace v obou jazycích.",
            note_en="Six of 30 pairs differ by design. Select CS / EN differences to inspect them. "
                    "One more pair is missing citations in both languages.",
        )
        write_report(out, report)
        result = diagnose(report)
        (out / "languages.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                             encoding="utf-8", newline="\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new directory")
    args = parser.parse_args()
    try:
        result = generate(args.out)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(summary(result))
    print(args.out / "report.html")


if __name__ == "__main__":
    main()
