"""An offline, script-free transition matrix with keyboard-accessible filters."""

from __future__ import annotations

from collections import Counter
from html import escape
from pathlib import Path

from .language_pairs import OUTCOMES


def render(data, lang="en"):
    if lang not in ("en", "cs"):
        raise ValueError("use cs or en")

    def tr(en, cs):
        return cs if lang == "cs" else en

    names = dict(zip(OUTCOMES, tr(("Both", "CS only", "EN only", "Neither"),
                                 ("Oba", "Jen CS", "Jen EN", "Ani jeden")), strict=True))
    events = {
        "fixed": tr("Now correct", "Nově správně"),
        "regressed": tr("Lost a correct answer", "Dříve správně, nyní chyba"),
        "new_unsupported": tr("New unsupported number", "Nové nepodložené číslo"),
        "resolved_unsupported": tr("No longer gives an unsupported number", "Už neuvádí nepodložené číslo"),
        "new_invalid": tr("Newly unusable", "Nově nepoužitelná odpověď"),
        "resolved_invalid": tr("Now usable", "Nově použitelná odpověď"),
    }
    states = {"answer": tr("Lookup", "Hodnota"), "unknown": tr("Missing", "Chybějící údaj"),
              "conflict": tr("Conflict", "Rozpor")}
    first, second = data["readers"]
    labels = ("Window 6", "GRU") if data["archived_districts"] else tr(("Baseline", "Candidate"),
                                                                      ("Výchozí", "Porovnávaný"))
    count = data["coverage"]["pairs"]
    rows, filters = [], Counter()
    for i, row in enumerate(data["pairs"], 1):
        a, b = row["before"], row["after"]
        event_keys = {key for ks in row["events"].values() for key in ks}
        classes = [a + "-" + b, *sorted(event_keys)]
        if {a, b} == {"cs_only", "en_only"}:
            classes.append("swap")
        filters.update(classes)
        details = []
        for code in ("cs", "en"):
            info = " · ".join(events[k] for k in row["events"][code])
            text = f"<em>{info}</em>" if info else ""
            details.append(f'<div><b>{code.upper()}</b><code>{escape(row[code])}</code>{text}</div>')
        rows.append(f'<li class="{" ".join(classes)}"><div class="line"><small>#{i}</small>'
                    f'<b>{names[a]} → {names[b]}</b><small>· {states[row["expected"]]}</small></div>'
                    f'<div class="row">{"".join(details)}</div></li>')
    if len(rows) != count:
        raise ValueError("different number of registered pairs")
    reset = (f'<a href="#all">{tr("Show all", "Zobrazit vše")} ({count})</a>'
             f'<a href="#matrix">{tr("Back to the matrix", "Zpět k přehledu")}</a>')
    picks, rules = [], []

    def selector(key, title, *, tile=False):
        n = filters[key]
        if not n:
            return "<span>0</span>" if tile else ""
        picks.append(f'<div id="show-{key}" class="pick" tabindex="-1"><h3>{title} · {n}/{count}</h3>{reset}</div>')
        rules.append(f"#show-{key}:target~ul>li:not(.{key}){{display:none}}")
        label = f"{title} · {n}"
        return f'<a href="#show-{key}" aria-label="{label}">{n if tile else label}</a>'

    matrix = []
    for a in OUTCOMES:
        line = []
        for b in OUTCOMES:
            key = a + "-" + b
            if data["transitions"][a][b] != filters[key]:
                raise ValueError("matrix cell differs from its examples")
            link = selector(key, f"{names[a]} → {names[b]}", tile=True)
            kind = "minus" if a == "both" and b != a else "plus" if b == "both" and a != b else ""
            line.append(f'<td class="{kind}">{link}</td>')
        matrix.append(f'<tr><th scope="row">{names[a]}</th>{"".join(line)}</tr>')
    chips = "".join(selector(k, label) for k, label in
                    [*events.items(), ("swap", tr("Switched language", "Záměna jazyků"))])
    css = Path(__file__).with_suffix(".css").read_text(encoding="utf-8") + "\n".join(rules)
    cards = [(tr("Strict passes", "Správné odpovědi"), f'{first["strict"]} → {second["strict"]}'),
             (tr("Both languages correct", "Oba jazyky správně"),
              f'{first["counts"]["both"]} → {second["counts"]["both"]}'),
             (tr("Unsupported numbers", "Nepodložená čísla"),
              f'{first["unsupported"]} → {second["unsupported"]}')]
    headline = "".join(f"<div>{k}<strong>{v}</strong></div>" for k, v in cards)
    totals = []
    for i, reader in enumerate((first, second)):
        c = reader["counts"]
        values = (c["both"]+c["cs_only"], c["both"]+c["en_only"], c["both"], c["neither"],
                  reader["invalid"], c["same_failed"], c["comparable"])
        cells = "".join(f"<td>{n}</td>" for n in values)
        totals.append(f'<tr><th scope="row">{labels[i]}</th>{cells}</tr>')
    headings = ("CS", "EN", names["both"], names["neither"], tr("Unusable", "Nepoužitelné"),
                tr("Same error", "Stejná chyba"), tr("Comparable", "Porovnatelné"))
    steps = []
    for key, name in events.items():
        counts = (data["by_language"]["cs"][key], data["by_language"]["en"][key], data["changes"][key])
        steps.append(f'<tr><th scope="row">{name}</th>' + "".join(f"<td>{n}</td>" for n in counts) + "</tr>")
    provenance = [("ID", data["task"]), ("Requests", data["requests_sha256"]),
                  ("References", data["references_sha256"]), ("CS/EN", data["coverage"]["mapping_sha256"])]
    provenance += [(labels[i] + " · run.json", row["run_sha256"]) for i, row in enumerate((first, second))]
    provenance += [(labels[i] + " · responses.jsonl", row["responses_sha256"]) for i, row in enumerate((first, second))]
    hashes = "".join(f'<p><b>{name}</b><br><code>{escape(val)}</code></p>' for name, val in provenance)
    warn = tr("Both response files are identical.", "Soubory odpovědí jsou totožné.") if data["identical_responses"] else ""
    if data["archived_districts"]:
        note = tr("Districts-576 · Reanalysis of the same first attempts from two small local language models.",
                  "Districts-576 · Nový rozbor stejných prvních odpovědí dvou malých místních jazykových modelů.")
    else:
        note = tr("Check the two run manifests and the declared conditions before drawing conclusions.",
                  "Před vyvozením závěrů ověř oba popisy běhu a uvedené podmínky.")
    title = tr("Which answers changed?", "Které odpovědi se změnily?")
    nav = tr('<a lang="cs" href="Pairs.cs.html">Česky</a>', '<a lang="en" href="Pairs.html">English</a>')
    head = "".join(f'<th scope="col">{s}</th>' for s in headings)
    top = "".join(f'<th scope="col">{s}</th>' for s in names.values())
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{title} · Veritas</title><style>{css}</style></head>
<body><nav><strong>Veritas / CS + EN</strong>{nav}</nav>
<main id="main">
<header><p class="tag">{labels[0]} → {labels[1]} · {count} {tr("pairs", "dvojic")} · {count*2} {tr("requests per reader","dotazů na systém")}</p>
<h1>{title}</h1><p>{note} {warn}</p><div class="cards">{headline}</div></header>
<section id="matrix"><h2>{tr("From one reader to the next", "Jak se změnila úspěšnost dvojic")}</h2>
<p>{tr("Rows show the original result. Columns show the second result on the same pair. Select a count to see the IDs.",
       "Řádek ukazuje původní výsledek, sloupec výsledek druhého systému na stejné dvojici. Výběrem počtu otevřeš seznam ID.")}</p>
<table class="matrix" aria-label="{tr('Correct languages before and after','Správné jazyky před a po změně')}">
<thead><tr><th scope="col">↓ / →</th>{top}</tr></thead><tbody>{"".join(matrix)}</tbody></table>
<p><b>+{data["gained_both"]}</b> {tr("newly correct in both", "nově správně v obou jazycích")} ·
<b>−{data["lost_both"]}</b> {tr("no longer correct in both", "ztratilo správnost alespoň v jednom jazyce")} ·
<b>{data["swapped_single"]}</b> {tr("switched CS only ↔ EN only", "záměn jen CS ↔ jen EN")}</p></section>
<section><h2>{tr("Changes per request", "Změny po jednotlivých dotazech")}</h2>
<p>{tr("A failure can count in several rows. A number is unsupported when the task requires a conflict or missing data verdict.",
       "Jedna chyba může patřit do více řádků. Číslo je nepodložené, pokud úloha vyžaduje rozpor nebo chybějící údaj.")}</p>
<table><thead><tr><th scope="col">{tr("Change","Změna")}</th><th scope="col">CS</th><th scope="col">EN</th>
<th scope="col">{tr("Total","Celkem")}</th></tr></thead><tbody>{"".join(steps)}</tbody></table></section>
<section><h2>{tr("Check the denominators", "Jak číst počty")}</h2>
<div class="scroll" role="region" aria-label="{tr('Reader counts','Výsledky systémů')}" tabindex="0">
<table><thead><tr><th scope="col">{tr("Reader","Systém")}</th>{head}</tr></thead><tbody>{"".join(totals)}</tbody></table></div>
<p>{tr("CS and EN each count exact passes out of", "CS a EN počítají správné odpovědi v každém jazyce z")} {count}.
{tr("Unusable replies fail and count per request. A pair is comparable if both replies parse. Same error counts comparable pairs where both replies agree on content and citations yet fail.",
    "Nepoužitelné odpovědi se počítají po dotazech a neprojdou. Porovnat lze dvojice se dvěma platnými odpověďmi. Stejná chyba znamená, že obě mají stejný obsah i citace a obě selhaly.")}</p>
<p>{tr("The same tables occur repeatedly. Differences may reflect wording or formatting. No causal language effect follows.",
       "Tabulky se opakují. Rozdíly mohou souviset se zněním nebo formátem. Samostatný vliv jazyka z výsledků nelze určit.")}</p></section>
<details><summary>{tr("Verify the source files", "Ověření vstupních souborů")} · SHA-256</summary>{hashes}</details>
<section id="records"><h2>{tr("Inspect pairs", "Prohlédnout dvojice")}</h2>
<p>{tr("Counts below are pairs. A change in one or both languages counts once. Find each ID in the original responses.jsonl.",
       "Počty níže udávají dvojice. Změna v jednom i obou jazycích se počítá jednou. ID vyhledej v původním souboru responses.jsonl.")}</p>
<div class="filters">{chips}</div>{"".join(picks)}
<div id="all" tabindex="-1" class="unfiltered"><h3>{tr("All pairs", "Všechny dvojice")} · {count}</h3>
<a href="#matrix">{tr("Back to the matrix","Zpět k přehledu")}</a></div>
<ul>{"".join(rows)}</ul><a href="#matrix">{tr("Back to the matrix","Zpět k přehledu")}</a></section>
</main></body></html>
""".encode()
