"""Create one deterministic draw for the six-table experiment. This command never runs a reader."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import re

from veritas.author import COLUMNS, create_authored
from veritas.cli import _new_output
from veritas.ingest import document_names
from veritas.protocol import Study, check_separation, digest, encoded, suites

# These templates contain no decision or table-version hints. A cancelled
# mention always denotes the same, distinct row in all versions of a table.
TEMPLATES = (
    ("plain", "Kolik uvádí výkaz pro „{label}“ s kódem {id}?",
     "What value is recorded for “{label}” under code {id}?"),
    ("replace", "Žádost o $code „$name“ už neplatí. Zjisti údaj pro kód {id} a název „{label}“.",
     "The request for $code “$name” was withdrawn. Look up code {id} and name “{label}”."),
    ("exclude", "Najdi údaj pro {id} „{label}“. Vynech prosím $code „$name“, ten patří jiné zakázce.",
     "Find the entry for {id} “{label}”. Leave out $code “$name”, which belongs to another order."),
    ("two-notes", "Kód $code byl na formuláři omylem. Jaká hodnota patří k „{label}“ s kódem {id}? "
     "Poznámka „$other“ se tohoto dotazu netýká.",
     "Code $code was on the form by mistake. What is the value for “{label}” under code {id}? "
     "The note “$other” is unrelated to this request."),
)
UNITS = ("kg", "EUR", "m³", "USD", "°C", "kWh", "CZK", "min")
NAMES = tuple(
    f"{adjective} {noun}"
    for adjectives, nouns in (
        ("Bílá Šedá Zelená Modrá Zlatá Velká Malá Dlouhá Tichá Nová Jarní Lesní",
         "louka stráň brána skála stezka hráz zátoka alej věž zahrada rokle cesta"),
        ("Blue White Grey Green Golden Tall Red Little New Upper Lower Old",
         "Road Gate Lane Court Meadow Tower Field Street Bridge Mill Path Valley"),
    )
    for adjective in adjectives.split() for noun in nouns.split()
)
VERSIONS = ("base", "update", "swap", "swap-update", "missing-common", "missing-options")
FAMILIES = 24


def _order(seed: str, scope: str, values) -> list:
    """The same input bytes give the same ordering on all supported interpreters."""
    return sorted(values, key=lambda item: digest(encoded([seed, scope, item])))


def _values(seed: str, family: int, unit: str) -> list[str]:
    # Nine distinct integer parts. There is no zero or rounding ambiguity.
    numbers = _order(seed, f"amounts-{family}", range(1, 100))[:9]
    result = []
    for number in numbers:
        draw = int(digest(encoded([seed, family, number])), 16)
        sign = "-" if unit == "°C" and draw % 2 else ""
        result.append(f"{sign}{number}.{draw % 100:02d}")
    return result


def _family(seed: str, n: int, names: list[str], prefix: int, unit: str, choice: str) -> tuple:
    codes = [f"MV{prefix}-{code}" for code in _order(seed, f"codes-{n}", range(100, 200))[:10]]
    values = _values(seed, n, unit)
    rows = [{"id": codes[i], "label": names[i], "value": values[i], "unit": unit} for i in range(8)]
    common = "label" if choice == "id" else "id"
    options = [rows[i][choice] for i in (0, 1)]
    queries = [{choice: option, common: rows[0][common]} for option in options]
    alternatives = {"id": codes[8:], "label": names[8:]}
    positions = _order(seed, f"row-order-{n}", range(8))
    tables = {}
    for version in VERSIONS:
        table = [dict(row) for row in rows]
        if version.startswith("swap"):
            table[0][choice], table[1][choice] = options[::-1]
        if version.endswith("update"):
            table[0]["value"] = values[8]
        if version == "missing-common":
            table[0][common] = alternatives[common][0]
        if version == "missing-options":
            table[0][choice], table[1][choice] = alternatives[choice]
        tables[version] = [table[i] for i in positions]
    return tables, queries, rows[2], rows[3]


def _write(seed: str, folder: Path) -> list[dict]:
    names = _order(seed, "sites", NAMES)
    prefixes = _order(seed, "groups", range(10, 100))
    units = [UNITS[i % len(UNITS)] for i in _order(seed, "units", range(FAMILIES))]
    # Randomly assign the 144 neutral table numbers across all roles and families.
    numbers = _order(seed, "documents", document_names(FAMILIES * len(VERSIONS)))
    designs = _order(seed, "designs", [(i, field, copy) for i in range(len(TEMPLATES))
                                      for field in ("id", "label") for copy in range(3)])
    documents, index = {}, []
    recipe = folder / "recipe.csv"
    with recipe.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(COLUMNS)
        for i, (template, field, _) in enumerate(designs):
            tables, queries, ignored, other = _family(
                seed, i, names[10*i:10*i+10], prefixes[i], units[i], field)
            name, cs, en = TEMPLATES[template]
            docs = {role: numbers.pop() for role in VERSIONS}
            index.append({"family": i + 1, "template": name, "selector": field, "documents": docs})
            for role, table in tables.items():
                doc = docs[role]
                documents[doc] = table
                number = int(doc.split("-")[1])
                for lang, template_text in (("cs", cs), ("en", en)):
                    text = (template_text.replace("$code", ignored["id"]).replace("$name", ignored["label"])
                            .replace("$other", other["label"]))
                    if role.startswith("missing"):
                        for query in queries:
                            writer.writerow([number, lang, text, query["id"], query["label"], "", ""])
                    else:
                        first = int(role.startswith("swap"))
                        a, b = queries[first], queries[1-first]
                        writer.writerow([number, lang, text, a["id"], a["label"],
                                         b["id"] if field == "id" else "", b["label"] if field == "label" else ""])
    target = folder / "suite"
    target.mkdir()
    create_authored(target, dict(sorted(documents.items())), recipe)
    return index


def draw(folder: Path, seed: str) -> tuple[Study, list[dict]]:
    """Write a complete evaluator folder. Give readers only the packet directory."""
    if not re.fullmatch(r"[a-f0-9]{32}", seed):
        raise ValueError("use a 32-character lowercase hexadecimal seed")
    with _new_output(folder) as work:
        families = _write(seed, work)
        (work / "families.json").write_bytes(encoded(families) + b"\n")
        (work / "seed.txt").write_text(seed + "\n", encoding="ascii", newline="\n")
        source = suites(str(work / "suite"))
        check_separation(source, suites("all"))
        study = Study.create(source)
        (work / "packet").mkdir()
        study.packet.write(work / "packet")
    return Study.create(suites(str(folder / "suite"))), families


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", required=True, help="32 hexadecimal characters, lowercase")
    parser.add_argument("--out", type=Path, required=True, help="new evaluator directory")
    args = parser.parse_args()
    try:
        study, families = draw(args.out, args.seed)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"{len(families)} families, {len(study.packet.records)} requests. Give readers only {args.out / 'packet'}.")
    print(f"Requests SHA-256 {study.packet.sha256}")


if __name__ == "__main__":
    main()
