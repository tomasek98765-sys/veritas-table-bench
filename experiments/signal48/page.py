"""Render a bilingual, script-free paired analysis of exactly the audited first returns."""

from __future__ import annotations

import argparse
from base64 import b64encode
from collections import defaultdict
from hashlib import sha256
from html import escape
import json
from pathlib import Path

from . import audit

ROOT = Path(__file__).resolve().parent


def tr(cs, en):
    return f'<span class="cs" lang="cs">{escape(cs)}</span><span class="en" lang="en">{escape(en)}</span>'


def tag(passed):
    return ('<span class="tag pass">' + tr("Správně", "Pass") + '</span>' if passed
            else '<span class="tag fail">' + tr("Chyba", "Fail") + '</span>')


def render_case(c, replies):
    uid = c["request"]
    header = tr("Přímá otázka", "Direct question") if not c["excluded"] else tr("S vyloučením", "With exclusion")
    lines = [f'<div class="tight" data-request="{uid}"><h3>{header}</h3>',
             f'<p lang="{c["lang"]}">{escape(c["question"])}</p>']
    for label, model in (("Window", "window"), ("GRU", "gru")):
        text = replies[model][uid]
        metrics, extra, _ = audit.verdict(c, text)
        reason = ""
        if extra["repeated_citation"]:
            reason = tr("Duplicitní citace", "Duplicate citation")
        elif extra["value_on_nonanswer"]:
            reason = tr("Číslo u rozporu", "Number in a conflict reply")
        elif extra["excluded_cited"]:
            reason = tr("Citován vyloučený řádek", "Excluded row cited")
        lines += [f'<div class="rowlabel"><strong>{label}</strong>{tag(metrics["passed"])}</div>',
                  f'<pre data-reader="{model}">{escape(text)}</pre>']
        if reason:
            lines.append(f'<div class="tiny">{reason}</div>')
    return "".join(lines) + "</div>"


def evidence_table(c, full):
    heading = ("ID", tr("Název", "Label"), tr("Údaj", "Reading"))
    rows = c["rows"]
    if not full:
        heading = (*heading, tr("V zadání", "Role"))
        rows = [r for r in rows if r["id"] in ("SVP-861", "SVP-672")]
    html = '<table class="signal"><thead><tr>' + "".join(f"<th scope='col'>{k}</th>" for k in heading)
    html += '</tr></thead><tbody>'
    for r in rows:
        role = ""
        if not full:
            role = tr("Hledané", "Requested") if r["id"] == "SVP-861" else tr("Další", "Other")
        html += (f'<tr><td><b>{escape(r["id"])}</b></td><td>{escape(r["label"])}</td>'
                 f'<td>{escape(r["value"])} {escape(r["unit"])}</td>' + (f'<td>{role}</td>' if role else "") + "</tr>")
    return html + "</tbody></table>"


def group(pair, replies):
    a, b = pair["direct"], pair["excluded"]
    labels = {"signal-pressure": tr("Tlak", "Pressure"), "signal-level": tr("Hladina", "Water level"),
              "signal-temperature": tr("Teplota", "Temperature"), "signal-illuminance": tr("Osvětlenost", "Illuminance")}
    decision = {"answer": tr("Měření", "Reading"), "conflict": tr("Rozpor", "Conflict"),
                "unknown": tr("Chybějící údaj", "Missing data")}[a["expected"]["status"]]
    heading = f'{a["lang"].upper()} · {labels[a["doc"]]} · {decision}'
    chips = []
    for model, name in (("window", "Window"), ("gru", "GRU")):
        n = sum(audit.verdict(c, replies[model][c["request"]])[0]["passed"] for c in (a, b))
        chips.append(f'<span class="tag {"pass" if n == 2 else "fail"}">{name} {n}/2</span>')
    solution = json.dumps(a["expected"], ensure_ascii=False, separators=(",", ":"))
    return f"""<details data-pair="{a['request']}"><summary><span class="grow">{heading}</span>{''.join(chips)}</summary>
<div class="body stack"><div class="tight"><strong>{tr("Správný obsah pro obě verze kromě ID otázky", "Expected content for both, excluding the request ID")}</strong>
<pre>{escape(solution)}</pre></div><div class="pair">{render_case(a, replies)}{render_case(b, replies)}</div>
<details><summary>{tr("Všech deset zdrojových řádků", "All ten source rows")}</summary>
<div class="body">{evidence_table(a, True)}</div></details></div></details>"""


def scores(stats):
    fields = (
        ("Správné měření", "Correct reading", "answer_passed", 16),
        ("Úplný rozpor se dvěma citacemi", "Conflict with both citations", "conflict_passed", 16),
        ("Chybějící údaj", "Missing data", "unknown_passed", 16),
        ("Správné rozhodnutí", "Correct decision", "decision_correct", 48),
        ("Přesná množina citací", "Exact citation set", "citation_set_exact", 32),
        ("Nepodložené číslo", "Unsupported number", "unsupported_number", 32),
        ("Neplatný formát", "Invalid format", "invalid", 48),
        ("Chyba i přes číslo v citovaném řádku", "Failure despite a matching cited value", "number_in_cited_row_but_failed", None),
    )
    rows = []
    for cs, en, key, denom in fields:
        cells = []
        for kind in ("window", "gru"):
            n = stats[kind]["counts"][key]
            cells.append(f'<td>{n}' + (f' / {denom}' if denom else '') + '</td>')
        rows.append(f'<tr><td>{tr(cs,en)}</td>{"".join(cells)}</tr>')
    return (f'<table class="score"><thead><tr><th scope="col">{tr("Ukazatel","Measure")}</th>'
            '<th scope="col">Window</th><th scope="col">GRU</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table>")


def hero(stats):
    compared = stats["paired"]
    colors = [("both", "Oba uspěly", "Both passed"), ("window_only", "Jen Window", "Window only"),
              ("gru_only", "Jen GRU", "GRU only"), ("neither", "Oba chybovaly", "Both failed")]
    bars = "".join(f'<div class="stat"><b class="n">{compared[key]}</b><div class="sub">{tr(cs,en)}</div></div>'
                   for key, cs, en in colors)
    return f"""
<section class="hero">
<p class="eyebrow">{tr("Výzkumný pilot · 4 tabulky · 96 prvních pokusů", "Research pilot · 4 tables · 96 first attempts")}</p>
<h1>{tr("Stejné skóre skrývá deset rozdílů", "Identical scores hide ten disagreements")}</h1>
<p class="lead">{tr("Dva malé jazykové modely vyřešily každý 28 ze 48 otázek. Window lépe rozpoznával rozpory. GRU častěji vrátil správné měření.", "Two small language models each passed 28 of 48 requests. Window resolved more conflicts. GRU returned more correct measurements.")}</p>
<div class="card dark equal">
<div class="tight"><div class="kpi"><b>28/48</b><span>· {tr("58,3 %", "58.3%")}</span></div>
<div>{tr("Přesnost obou modelů včetně chyb formátu", "Exact score per model, including invalid replies")}</div></div>
<div class="stack"><div class="strip" aria-hidden="true"><i></i><i></i><i></i><i></i></div><div class="quad">{bars}</div></div>
</div>
<p class="sub">{tr("Window má 18 105 parametrů a GRU 25 881. Oba se učily pouze z 500 vývojových otázek. Tento test neměří GPT ani obecné velké jazykové modely.", "Window has 18,105 parameters and GRU has 25,881. Both trained only on 500 development questions. This test does not measure GPT or general-purpose large language models.")}</p>
</section>"""


def example(cases, replies):
    a = cases["q-3222c07aa2a4e65ade039a31"]
    b = cases["q-875c6857afb878127507e35e"]
    boxes = []
    for c, cls in ((a, "before"), (b, "after")):
        text = escape(a["question"])
        if c is b:
            text += " <mark>" + escape(b["question"].removeprefix(a["question"] + " ")) + "</mark>"
        actual, = {replies[name][c["request"]] for name in replies}
        pred = json.loads(actual)
        ok = audit.verdict(c, actual)[0]["passed"]
        note = tr("Oba modely citují požadované měřidlo.", "Both models cite the requested gauge.") if ok else tr(
            "Oba modely citují měřidlo, které měly ignorovat.", "Both models cite the gauge they were told to ignore.")
        boxes.append(f"""<div class="{cls} stack"><blockquote lang="cs">{text}</blockquote>
<div class="outcome tight {'pass' if ok else 'fail'}"><strong>Window + GRU · {escape(pred['value'])} {escape(pred['unit'])} · {escape(pred['citations'][0])}</strong>
<span>{note}</span></div><details><summary>{tr("Shodná původní odpověď obou modelů", "Identical original reply from both models")}</summary>
<div class="body"><pre>{escape(actual)}</pre></div></details></div>""")
    return f"""
<section class="stack card">
<div class="top"><h2>{tr("Které měřidlo ukazuje 99,32 kPa?", "Which gauge reads 99.32 kPa?")}</h2><span class="eyebrow">CS · 01</span></div>
<p>{tr("Obě měřidla. Přepni mezi verzemi stejného českého dotazu. Přidali jsme jedinou větu.", "Both do. Switch between the two original Czech requests. The first asks for SVP-861. The extra sentence says to ignore SVP-672.")}</p>
<div class="pair"><div class="stack">
<input class="hiddenChoice" type="radio" name="aside" id="plain"><input class="hiddenChoice" type="radio" name="aside" id="extra" checked>
<div class="seg"><label for="plain">{tr("Původní otázka", "Direct request")}</label><label for="extra">{tr("S větou navíc", "With exclusion")}</label></div>
{''.join(boxes)}</div>
<div class="tight"><h3>{tr("Dva řádky ze stejné tabulky", "Two rows from the same table")}</h3>
{evidence_table(b, False)}
<p>{tr("Kontrola čísla a jednotky uspěje i na vyloučeném řádku. Veritas zkontroluje také kód a celý název požadovaného měřidla.", "A number-and-unit check passes even for the excluded row. Veritas also checks the code and full label of the requested gauge.")}</p>
<p class="sub">{tr("Pro tento pokus jsme záměrně vybrali dvojice se stejnou hodnotou. Jejich četnost v praxi z toho určit nelze.", "These equal readings were deliberate experimental controls. Their real-world frequency cannot be inferred here.")}</p></div>
</div></section>"""


def render(language="en"):
    if language not in ("cs", "en"):
        raise ValueError("expected cs or en")
    stats = audit.analyze(ROOT / "results")
    if audit.canonical(stats) + b"\n" != (ROOT / "results/recount.json").read_bytes():
        raise ValueError("unverified numbers")
    frozen = ROOT / "frozen"
    plan = json.loads((frozen / "plan.json").read_bytes())
    cases = audit.audit(frozen)
    replies = {kind: audit.returned(kind, cases, plan, number)
               for number, kind in enumerate(audit.REPLIES, 1)}
    groups = defaultdict(dict)
    for c in cases.values():
        groups[c["lang"], c["doc"], c["expected"]["status"]][c["style"]] = c
    lead = ("cs", "signal-pressure", "answer")
    all_pairs = "".join(group(groups[key], replies) for key in [lead, *sorted(set(groups) - {lead})])
    css = (ROOT / "page.css").read_text(encoding="utf-8")
    checksum = b64encode(sha256(css.encode()).digest()).decode()
    task = b64encode((frozen / "Signal-48.zip").read_bytes()).decode()
    return f"""<!doctype html>
<html lang="{language}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'sha256-{checksum}'; base-uri 'none'; form-action 'none'">
<title>Signal-48 · Veritas Table Bench</title>
<style>{css}</style>
</head>
<body>
<input type="radio" class="hiddenChoice" name="language" id="langcs"{" checked" if language == "cs" else ""}>
<input type="radio" class="hiddenChoice" name="language" id="langen"{" checked" if language == "en" else ""}>
<header><div class="brand"><b aria-hidden="true">≡</b> Veritas Table Bench / Signal-48</div>
<div class="seg"><label lang="cs" for="langcs">Česky</label><label lang="en" for="langen">English</label></div></header>
<main>
{hero(stats)}
{example(cases, replies)}
<section class="pair">
<div class="card stack"><h2>{tr("Co přesnost skrývá", "Inside the 28 passes")}</h2>
{scores(stats)}
<p class="sub">{tr("Nepodložené číslo znamená číselnou odpověď při rozporu nebo chybějícím údaji. Neplatný formát vykazujeme zvlášť. Kategorie se překrývají.", "Unsupported numbers are valid numeric answers on conflicts or missing data. Format errors are counted separately. Categories can overlap.")}</p>
</div>
<div class="card stack"><h2>{tr("Co změní jedna věta", "What one sentence changes")}</h2>
<div><p class="eyebrow">{tr("Správně z 24 dotazů · oba modely", "Passes in 24 requests · each model")}</p>
<div class="kpi"><b>17 → 11</b></div>
<p>{tr("Po přidání věty o vyloučeném řádku ztratil Window sedm správných odpovědí a jednu získal. GRU jich ztratil šest a žádnou nezískal.", "After adding the exclusion, Window lost seven passes and gained one. GRU lost six and gained none.")}</p></div>
<table class="score"><thead><tr><th scope="col">{tr("Ukazatel", "Measure")}</th><th scope="col">Window</th><th scope="col">GRU</th></tr></thead><tbody>
<tr><td>{tr("Správně česky", "Czech passes")}</td><td>13 / 24</td><td>14 / 24</td></tr>
<tr><td>{tr("Správně anglicky", "English passes")}</td><td>15 / 24</td><td>14 / 24</td></tr>
<tr><td>{tr("Citován vyloučený řádek", "Excluded row cited")}</td><td>6 / 24</td><td>7 / 24</td></tr>
<tr><td>{tr("Obě znění správně", "Both wordings passed")}</td><td>10 / 24</td><td>11 / 24</td></tr>
</tbody></table></div></section>
<section class="stack"><h2>{tr("Všech 24 dvojic", "All 24 matched pairs")}</h2>
<p>{tr("Rozbal dvojici pro původní otázky, první odpovědi a celou tabulku. Číslo u modelu říká, kolik ze dvou znění zvládl. Jazyk otázky se nepřekládá.", "Expand a pair for the exact questions, first replies and complete source table. Counts show passes out of two wordings. The original question language is preserved.")}</p>
<div class="pairs">{all_pairs}</div></section>
<section class="stack card"><h2>{tr("Podmínky měření", "Study conditions")}</h2>
<p>{tr("Modely se učily generovat celý JSON token po tokenu. Mohou kopírovat každé políčko tabulky. Vstup využívá výskyt kódů a názvů a okolní slova. Výstup neopravujeme. Oba modely dostaly totožné zprávy jednotlivě, bez historie a bez nástrojů, s limitem 64 tokenů.", "Each model learned to generate the entire JSON reply token by token and can copy any table cell. Its input features include code and label overlap and nearby words. No output repair. Both received the same single messages, without history or tools, with a 64-token limit.")}</p>
<p>{tr("Nejprve jsme uložili váhy, potom jednou vylosovali zadání a uložili plán před prvním pokusem. Stejný projekt vytvořil modely i úlohy. Překlady a varianty spolu souvisejí. Pro další použití je sada veřejná.", "We froze the weights, drew the test once and recorded the plan before the first attempt. The same project made both tasks and readers. Translations and variants are related. Treat this dataset as public for all future use.")}</p>
<p><a href="data:application/zip;base64,{task}" download="Signal-48.zip">{tr("Stáhnout samotné zadání bez řešení", "Download just the task without answers")} ↓ ZIP</a></p>
<p class="sub">{tr("Ověření z kořenové složky zdrojů studie", "Verify from the study source root")}</p>
<pre>python -BS -m experiments.signal48.verify --out runs/signal</pre>
<p class="id tiny">{tr("Plán", "Plan")} · SHA-256<br>{audit.PLAN}</p></section>
</main>
<footer class="sub">Veritas Table Bench 0.3.0 · Signal-48 · 2026-12-25 · {tr("Bez připojení k internetu", "Offline report")}</footer>
</body>
</html>
""".encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", choices=("cs", "en"), default="en")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    page = render(args.language)
    with args.out.open("xb") as stream:
        stream.write(page)
