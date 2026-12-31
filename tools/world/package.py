"""Build an offline multilingual kit from a trusted source tree."""
from __future__ import annotations

import argparse
from html import escape
from pathlib import Path

from tools.collection_verify import audit as verify_files
from tools.package_release import write_zip
from veritas import CLASSIC_VERSION
from veritas.cli import _new_output
from veritas.protocol import digest, encoded, read_file
from .audit import matrix
from veritas.world.catalog import CATALOG
from veritas.world.engine import SAMPLE, build, parse_csv
from .page import _policy, page
from .portable import HERE, PAGE, PROGRAM, ROOT, program
from veritas.world.results import practice, report, rules, save
from .review_page import review

KIT = "Veritas-Languages"
STYLE = """
*{box-sizing:border-box;min-width:0}body{max-width:63rem;margin:auto;padding:clamp(1rem,4vw,2.4rem);
font:100%/1.6 system-ui,sans-serif;background:#f4f7f5;color:#102f36;overflow-wrap:anywhere}
header,footer{display:flex;align-items:baseline;gap:1rem;flex-wrap:wrap;justify-content:space-between}
header{margin-bottom:2rem}header strong{font-size:1.26rem;letter-spacing:-.03em}
h1{font-size:clamp(2rem,4vw,2.7rem);line-height:1.13;letter-spacing:-.042em;margin:.7rem 0}
p{max-width:66ch}a{color:#006451;font-weight:650;text-underline-offset:.2rem}
nav{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,11.2rem),1fr));
gap:.57rem;margin:1.75rem 0}
nav a,.button{border-radius:.7rem;text-decoration:none;padding:.76rem .94rem;
background:white;border:1px solid #c9dcd4;display:flex;align-items:center;gap:.45rem;justify-content:space-between}
nav a[dir=rtl]{line-height:1.9}
nav i{font-style:normal;font-size:.81rem;color:#48636a}
.button{background:#006451;color:white;display:inline-flex}a:focus-visible{outline:3px solid #a34a00;outline-offset:3px}
nav a:hover{background:#e1f4ec}.button:hover{background:#004d40}
section{padding:1.2rem 1.4rem;background:white;border-radius:1rem;border:1px solid #d5e0dc}
h2{font-size:1.2rem;margin:0}ol{padding-left:1.32rem}li+li{margin-top:.65rem}
footer{color:#48636a;font-size:.92rem;margin-top:1.4rem}
"""


def welcome(lang: str) -> bytes:
    def msg(cs, en):
        return escape(cs if lang == "cs" else en)

    choices = []
    for code, meta in CATALOG.items():
        choices.append(f'<a href="{PAGE}#{code}" lang="{meta["tag"]}" dir="{meta["dir"]}">'
                       f'<bdi>{escape(meta["name"])}</bdi><i dir="ltr">{code.upper()}</i></a>')
    options = "\n".join(choices)
    policy = "; ".join(("default-src 'none'", "form-action 'none'", "base-uri 'none'", _policy("style", STYLE)))
    other = '<a lang="en" href="index.html">English</a>' if lang == "cs" else (
        '<a lang="cs" href="index.cs.html">Česky</a>')
    doc = "README.cs.md" if lang == "cs" else "README.md"
    label = msg("Offline nástroj", "Offline workspace")
    title = msg("Jedna tabulka ve 14 jazycích", "One table in 14 languages")
    intro = msg("Najdi správnou hodnotu, poznej rozpor a dolož odpověď přesným řádkem. "
                "Prohlížeč zpracuje tabulku místně. Před odesláním zadání vybranému modelu zkontroluj jeho obsah.",
                "Find the right value, spot conflicts and cite the exact supporting row. "
                "Your browser processes the table locally. Check what is in a prompt before sharing it with a model.")
    tips = [
        msg("V části Test AI vyber jeden až pět modelů. Pro každou otázku otevři nový chat a zkopíruj zpět "
            "první odpověď. Výsledky si můžeš uložit jako HTML nebo PDF.",
            "Choose Test AI to compare up to five models. Use a fresh chat for each question and paste back "
            "the first reply. Save the results as HTML or PDF."),
        msg("V části Test AI vyber „Porovnat pokyny A/B“. U stejného modelu změň jen pokyn a zkontroluj zisky i ztráty. "
            "Kliknutím na „Změnil pokyn výsledek?“ otevřeš skutečné odpovědi z Anchor-72 II.",
            "In Test AI, choose “Compare prompts A/B”. Change one instruction for the same model and check gains and losses. "
            "Choose “Did the instruction help?” to see the original replies in Anchor-72 II."),
        msg("V Anchor-72 II rozbal Výsledky podle skupiny. Pro vlastní záznamy zvol Porovnat více testů A/B.",
            "Expand Results by group in Anchor-72 II. Choose Compare several A/B tests for your own trials."),
        msg("V Relay-48 vyber sloupec grafu a ověř citace i po obrácení pořadí řádků.",
            "In Relay-48, choose a bar to check citations after reversing the rows."),
        msg("Zvol „Přehrát chybu AI“. U všech 48 otázek můžeš přepínat mezi uloženými odpověďmi. "
            "V otázce s01 porovnej řádek podle kódu s řádkem podle názvu.",
            "Choose “Replay the AI error” to explore first replies to all 48 questions. "
            "In s01, compare the row matching the ID with the row matching the label."),
        msg("Ve cvičení si dej pozor na dva řádky se stejnou hodnotou. Po změně jazyka zůstane první volba zachovaná.",
            "Watch for two rows with the same value in the exercise. Your first choice survives a language change."),
        msg("V části Tabulka vyber jazyky otázek a pokynů zvlášť. Zkus němčinu a japonštinu se stejnými pokyny.",
            "In Table, select question and instruction languages separately. Try German and Japanese with fixed instructions."),
        msg("Ve výsledcích porovnej pravidla nebo načti vlastní odpovědi. Pravidla slouží jen k ukázce hodnocení.",
            "In Results, compare the practice rules or import your own answers. The rules only illustrate scoring."),
        msg("Před zavřením ulož připravený projekt. Zadání obsahuje celou tabulku. Projekt a výsledky ponech v soukromí.",
            "Save the prepared workspace before closing. Requests include the whole table. Keep workspaces and results private."),
    ]
    tips = "".join("<li>" + line + "</li>" for line in tips)
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{policy}">
<title>Veritas Table Bench · {title}</title>
<style>{STYLE}</style>
</head>
<body>
<header><strong>Veritas Table Bench</strong>{other}</header>
<main>
<b>{label}</b>
<h1>{title}</h1>
<p>{intro}</p>
<a class="button" href="{PAGE}">{msg("Otevřít cvičení", "Start practice")} →</a>
<nav>{options}</nav>
<section>
<h2>{msg("Jak začít", "Getting started")}</h2>
<ol>{tips}</ol>
<a href="{doc}">{msg("Podrobný návod", "Full guide")}</a> ·
<a href="REVIEW.html">{msg("Porovnat překlady", "Review translations")}</a>
</section>
</main>
<footer><span>{msg("Překlady čekají na nezávislou kontrolu.", "Independent language review is pending.")}</span>
<span>Veritas {CLASSIC_VERSION} · {label}</span></footer>
</body></html>
""".encode()


def files() -> dict[str, bytes]:
    project = build(parse_csv(SAMPLE))
    sources = practice()
    entries = {
        "index.html": welcome("en"),
        "index.cs.html": welcome("cs"),
        PAGE: page(),
        PROGRAM: program(),
        "REVIEW.html": review(),
        "README.md": read_file(HERE / "README.md"),
        "README.cs.md": read_file(HERE / "README.cs.md"),
        "LICENSE": read_file(ROOT / "LICENSE"),
        "vendor/NOTICE.txt": read_file(HERE / "vendor/NOTICE.txt"),
        "verify.py": read_file(ROOT / "tools/collection_verify.py"),
        "checks/languages.json": encoded(matrix()) + b"\n",
        "example/table.csv": SAMPLE.encode(),
        "example/reader/requests.jsonl": project.requests(),
        "example/workspace.json": save(project, sources),
        "example/report.json": encoded(report(project, sources)) + b"\n",
    }
    for mode in ("id", "both"):
        entries[f"example/practice-{mode}.jsonl"] = b"".join(encoded(row) + b"\n" for row in rules(project, mode))
    return entries


def manifest(entries: dict[str, bytes]) -> bytes:
    if "SHA256SUMS" in entries:
        raise ValueError("the manifest cannot list itself")
    return "".join(f"{digest(entries[name])}  {name}\n" for name in sorted(entries)).encode()


def write(target: Path) -> None:
    entries = files()
    entries["SHA256SUMS"] = manifest(entries)
    with _new_output(target) as stage:
        folder = stage / KIT
        for name, body in entries.items():
            dest = folder / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
        verify_files(folder, digest(entries["SHA256SUMS"]), strict=True)
        zipped = stage / f"{KIT}.zip"
        write_zip(zipped, entries)
        checksum = digest(read_file(zipped))
    print(checksum, f"{KIT}.zip")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, required=True, help="new directory for the standalone kit")
    write(parser.parse_args().out)


if __name__ == "__main__":
    main()
