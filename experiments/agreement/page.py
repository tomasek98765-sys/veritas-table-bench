"""Create the portable EN/CS shared-error report with no executable scripts."""

from __future__ import annotations

import argparse
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
from pathlib import Path

from veritas.protocol import digest, read_file
from veritas.territories import CREDIT
from experiments.omission.show import highlights
from .verify import REPORTS, ROOT, TASKS, require

EXAMPLES = "8a17c04c0b05dd49d83f969d12303f72a600d465686a42ade75930fb4d6f73d4"
NAMES = {
    "correct": ("Correct value and row", "Správná hodnota i řádek"),
    "wrong_row": ("Right value, wrong row", "Správná hodnota, chybný řádek"),
    "wrong_measurement": ("Wrong value or unit", "Chybná hodnota nebo jednotka"),
    "expected_unknown": ("Missing information", "Chybějící údaj"),
    "expected_conflict": ("Conflicting identifiers", "Rozpor mezi kódem a názvem"),
}
RULES = {
    "decision_value": ("Decision and value", "Rozhodnutí a hodnota"),
    "same_citations": ("Same citations", "Stejné citace"),
    "row_check": ("Row check", "Kontrola řádků"),
    "numeric_row": ("Numbers only", "Jen čísla"),
    "one_id": ("One table ID", "Jediný kód z tabulky"),
}


def tr(en, cs):
    return f'<span class="en" lang="en">{escape(en)}</span><span class="cs" lang="cs">{escape(cs)}</span>'


def load(path):
    raw = read_file(path / "reports.json")
    require(digest(raw) == REPORTS, "unexpected agreement results")
    files = {name: read_file(path / name / "examples.json") for name in TASKS}
    require(digest(b"".join(files.values())) == EXAMPLES, "unexpected examples or reader outputs")
    results = json.loads(raw)
    examples = {name: json.loads(data) for name, data in files.items()}
    for name in TASKS:
        errors = examples[name]
        r = results[name]["counts"]["rules"]
        require(len(errors) == r["numeric_row"]["both_wrong"]
                and sum(e["one_id"] for e in errors) == r["one_id"]["both_wrong"]
                and (errors[0]["id"] if errors else None) == results[name]["first_numeric_error"],
                "unexpected error count or order")
    a, b = ({e["id"]: e for e in examples[k]} for k in ("Depots-864", "Wordings-5184"))
    require(len(a) == 24 and a.keys() <= b.keys() and all(a[k]["prompt_sha256"] == b[k]["prompt_sha256"]
                                                        for k in a), "changed overlap between the two studies")
    require(len({e["id"] for entries in examples.values() for e in entries}) == 94,
            "changed number of distinct failing numeric requests")
    return results, examples


def chart(numbers):
    kept, misses = numbers["retained"], numbers["both_wrong"]
    parts = dict(correct=numbers["both_correct"], **numbers["errors"])
    dots, key = [], []
    for name in NAMES:
        count = parts[name]
        if count:
            dots.append(f'<i class="{name}"></i>' * count)
            key.append(f'<div><i aria-hidden="true" class="{name}"></i><b>{count}</b><div>{tr(*NAMES[name])}</div></div>')
    require(sum(parts.values()) == kept and kept - parts["correct"] == misses, "inconsistent chart")
    return f"""<figure><div class="label">{tr("Shared errors", "Společné chyby")}<b>Districts-576</b></div>
    <div class="count">{misses} <span>/ {kept}</span></div>
    <div class="dots" aria-hidden="true">{''.join(dots)}</div>
    <figcaption class="legend">{''.join(key)}</figcaption></figure>"""


def cell(row, wrong):
    caption = tr("Cited by both", "Oba uvedly") if wrong else tr("Required row", "Potřebný řádek")
    unit, value = row["unit"], row["value"]
    quantity = tr(value + " " + unit, value.replace(".", ",") + " " + ("roku" if unit == "years" else unit))
    return f"""<div class="segment{' bad' if wrong else ''}">
      <div><small>{caption}</small><b>{escape(row['label'])}</b> · <code>{escape(row['id'])}</code></div>
      <b>{quantity}</b></div>"""


def evidence(item):
    cells = cell(item["cited"], True) + "".join(cell(row, False) for row in item["required"])
    decision = tr("Expected decision", "Správné rozhodnutí")
    if item["expected"] != "answer":
        cells += f'<p>{decision} · <code>{item["expected"]}</code></p>'
    return f"""<blockquote lang="{item['lang']}">{escape(item['question'])}</blockquote>{cells}"""


def raw(item, readers):
    outputs = "".join(f"<p><b>{reader}</b></p><pre>{escape(reply)}</pre>"
                      for reader, reply in zip(readers, item["raw"], strict=True))
    kept = tr("Kept", "Prošla") if item["one_id"] else tr("Withheld", "Neprošla")
    return f"""<p class="note">{tr("One-ID check", "Kontrola jediného kódu")} · {kept}</p>
    <details><summary>{tr("Both first replies and prompt digest", "Obě první odpovědi a otisk zadání")}</summary>
    {outputs}<p>{tr("Document", "Dokument")} · <code>{escape(item['doc'])}</code></p>
    <p>SHA-256 · <code>{item['prompt_sha256']}</code></p></details>"""


def table(stats):
    rows = []
    for key, names in RULES.items():
        score = stats["rules"][key]
        rows.append(f"""<tr><th scope="row">{tr(*names)}</th><td>{score['retained']}</td>
          <td>{score['both_wrong']}</td><td>{score['one_correct']}</td><td>{score['both_correct']}</td></tr>""")
    return f"""<table><caption>{tr("Each step keeps a subset of the previous row.",
      "Každý krok vybírá z předchozího řádku.")}</caption><thead><tr>
      <th scope="col" rowspan="2">{tr("Check", "Kontrola")}</th><th scope="col" rowspan="2">{tr("Kept", "Shod")}</th>
      <th scope="colgroup" colspan="3">{tr("Correct replies per question", "Správných odpovědí na otázku")}</th></tr>
      <tr><th scope="col">0</th><th scope="col">1</th><th scope="col">2</th></tr></thead>
      <tbody>{''.join(rows)}</tbody></table>"""


def task(name, result, errors):
    readers = ("Window", "GRU") if name in ("Districts-576", "Signal-48") else ("BernoulliNB", "DecisionTreeClassifier")
    rows = []
    for item in errors:
        rows.append(f"""<details class="case" id="{name}-{item['id']}"><summary>
        {item['lang'].upper()} · {escape(item['cited']['label'])} · {tr(*NAMES[item['error']])}
        <br><small>{item['id']}</small></summary>{evidence(item)}{raw(item, readers)}</details>""")
    nums = result["counts"]["rules"]["numeric_row"]
    samples = f'<h3 class="shift">{tr("Every shared numeric error", "Všechny společné chyby u čísel")}</h3>' if rows else ""
    breakdown = []
    for lang in ("cs", "en"):
        r = result["by_language"][lang]["rules"]["numeric_row"]
        breakdown.append(f"<b>{lang.upper()}</b> {r['both_wrong']}/{r['retained']}")
    return f"""<details class="task"><summary><strong>{name}</strong>
      <span class="summary-count">{nums['both_wrong']}/{nums['retained']} {tr("numbers failed", "chybných shod u čísel")}</span>
      </summary><div class="task-body"><p>{' + '.join(readers)} · {result['counts']['total']} {tr("questions", "otázek")}</p>
      {table(result["counts"])}
      <p>{tr("Wrong numbers or citations by question language", "Chybné shody u čísel podle jazyka otázky")} · {' · '.join(breakdown)}</p>
      <details><summary>{tr("Verification data", "Údaje pro kontrolu")}</summary>
      <p>{tr("First pass", "Výběr bez klíče")} · SHA-256</p><pre>{result['screen_sha256']}</pre>
      <p>{tr("Scored pairs", "Hodnocené dvojice")} · SHA-256</p><pre>{result['checks_sha256']}</pre></details>
      {samples}{''.join(rows)}</div></details>"""


def render(path, lang="en"):
    require(lang in ("cs", "en"), "expected cs or en")
    reports, examples = load(path)
    name = "Districts-576"
    stats = reports[name]["counts"]
    numeric, one = (stats["rules"][k] for k in ("numeric_row", "one_id"))
    first = examples[name][0]
    last, = [e for e in examples[name] if e["one_id"]]
    require(first["cited"]["label"] == "Semily" and first["required"][0]["label"] == "Šumperk"
            and first["error"] == "wrong_row" and first["cited"]["value"] == "44.2"
            and first["required"][0]["value"] == "44.2" and last["cited"]["label"] == "Jihlava"
            and last["expected"] == "unknown" and "XCZ0422" in last["question"], "example changed")
    require((stats["total"], numeric["retained"], numeric["both_wrong"], one["retained"], one["both_wrong"],
             numeric["both_correct"] - one["both_correct"]) == (576, 157, 18, 94, 1, 46), "headline changed")
    css = (ROOT / "report.css").read_text(encoding="utf-8")
    sha = b64encode(sha256(css.encode()).digest()).decode()
    credits = (ROOT.parent / "omission/CREDIT.txt").read_text(encoding="utf-8") + "\n" + CREDIT
    title = "Veritas · " + ("Shared errors" if lang == "en" else "Společné chyby")
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; base-uri 'none'; form-action 'none'; style-src 'sha256-{sha}'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><style>{css}</style></head>
<body>
<input class="control" type="radio" name="language" id="cs"{" checked" if lang=="cs" else ""}>
<input class="control" type="radio" name="language" id="en"{" checked" if lang=="en" else ""}>
<header><div class="brand"><span class="mark" aria-hidden="true"><i></i></span>
<div>Veritas <small>Table Bench</small></div></div>
<div class="lang"><label for="cs" lang="cs">Česky</label><label for="en" lang="en">English</label></div></header>
<main id="main">
<section class="hero"><div>
<div class="kicker">{tr("Evidence review", "Kontrola citací")} · 01</div>
<h1>{tr("Can both models agree on the wrong row?", "Mohou oba modely shodně citovat chybný řádek?")}</h1>
<p class="lead">{tr("Yes. Of 576 questions on Czech districts, two small language models returned the same number, unit and matching source row 157 times. Both were wrong 18 times.",
"Ano. Z 576 otázek o českých okresech uvedly dva malé jazykové modely 157krát stejné číslo, jednotku i řádek, kde hodnota skutečně je. V 18 případech se oba spletly.")}</p>
<p class="note">{tr("Window and GRU, trained on the same 500 examples. Each mark is one retained question. The other 419 fall outside this check.",
"Window a GRU se učily na stejných 500 příkladech. Každá značka představuje jednu vybranou otázku. Dalších 419 podmínku nesplnilo.")}</p>
<nav><a href="#sample">{tr("See the question", "Ukázat otázku")} ↓</a>
<a href="#omission">{tr("Remove a row", "Odebrat řádek")}</a>
<a href="#tasks">{tr("Inspect all six studies", "Projít všech šest studií")}</a></nav>
</div>{chart(numeric)}</section>
<section id="sample"><div class="kicker">Districts-576 · 02</div>
<h2>{tr("The same age for two districts", "Dva okresy se stejným věkem")}</h2>
<p>{tr("The first shared numeric error in request ID order. The question asks about Šumperk on 1 January 2025 and explicitly excludes Semily. Both models cited the excluded district.",
"První společná chyba u čísel podle pořadí identifikátorů. Oba modely citovaly okres, který otázka výslovně vyloučila.")}</p>
<div class="pair"><article class="panel"><div class="kicker">{tr("Original question", "Původní otázka")} · CS</div>
{evidence(first)}<p class="note">{tr("Two of the 50 visible rows. The Czech Statistical Office reports both ages to one decimal place.",
"Dva z 50 zobrazených řádků. ČSÚ uvádí průměrný věk s přesností na desetiny.")}</p>
{raw(first, ("Window","GRU"))}</article>
<article class="panel"><h3>{tr("From 576 requests to 157 numbers", "Od 576 otázek ke 157 číslům")}</h3>
{table(stats)}<p class="note">{tr("A row check tests that the cited rows exist and that any numeric answer matches its row. It cannot tell which district was requested.",
"Kontrola řádků ověří jejich existenci a u čísel i shodu hodnoty s řádkem. Sama nezjistí, na který okres se otázka ptá.")}</p>
</article></div></section>
<section><div class="kicker">{tr("A stricter rule", "Přísnější pravidlo")} · 03</div>
<h2>{tr("What if we require one matching ID?", "Co když požadujeme jediný odpovídající kód?")}</h2>
<div class="pair"><div><p>{tr("Keep a number only if the question names exactly one ID from the table and both readers cite it. Of 157 agreements, 94 remain. One is still wrong.",
"Číslo ponecháme, jen když otázka zmiňuje jediný kód z tabulky a oba modely ho citují. Ze 157 shod zůstane 94. Jedna je stále chybná.")}</p>
<div class="grid"><div class="panel"><span class="stat">17 / 18</span>{tr("errors sent to review", "chyb k prověření")}</div>
<div class="panel"><span class="stat">46 / 139</span>{tr("correct answers also withheld", "správných odpovědí také vyřazeno")}</div></div>
<p class="note shift">{tr("The cost depends on the questions. On Depots-864 the same rule discarded 48 correct agreements and kept all 24 errors.",
"Výsledek závisí na otázkách. U Depots-864 stejné pravidlo vyřadilo 48 správných shod a ponechalo všech 24 chyb.")}</p></div>
<article class="edge"><div class="kicker">{tr("The remaining error", "Zbývající chyba")}</div>
{evidence(last)}<p class="note">{tr("The request excludes Jihlava. The invented code XCZ0422 is missing, so the only real code in the question belongs to the district to ignore.",
"Vymyšlený kód XCZ0422 v tabulce chybí. Jediný skutečný kód v otázce tak patří okresu, který máme vynechat.")}</p>
{raw(last, ("Window","GRU"))}</article></div></section>
{highlights(tr)}
<section id="tasks"><div class="kicker">{tr("All cases", "Všechny případy")} · 05</div>
<h2>{tr("Check the original replies", "Ověř si původní odpovědi")}</h2>
<p>{tr("Expand a study for the counts and every shared numeric error in request ID order. The original wording stays in its own language. Each denominator is the number of matching numeric answers supported by their shared row.",
"Rozbal studii pro výsledky a všechny společné chyby u čísel v pořadí podle ID otázky. Zadání zůstává v původním jazyce. Jmenovatelem je počet stejných číselných odpovědí, které odpovídají společně citovanému řádku.")}</p>
<h3 class="shift">Window + GRU</h3>
<p class="note">{tr("Small task-specific language models. Real district ages and fictional instruments.",
"Malé jazykové modely trénované pro tuto úlohu. Skutečné okresní údaje a smyšlená měřidla.")}</p>
{''.join(task(n,reports[n],examples[n]) for n in list(TASKS)[:2])}
<h3 class="shift">BernoulliNB + DecisionTreeClassifier</h3>
<p class="note">{tr("Classifiers with shared features. Territories uses published statistics. The other tables are generated. All 24 shared numeric errors from Depots recur in Wordings. Count these questions only once.",
"Klasifikátory se stejnými vstupními znaky. Territories využívá zveřejněné statistiky. Další tabulky vytvořil generátor. Všech 24 společných číselných chyb ze sady Depots se opakuje i v sadě Wordings. Tyto otázky počítej jen jednou.")}</p>
{''.join(task(n,reports[n],examples[n]) for n in list(TASKS)[2:])}
</section>
<section id="method"><div class="kicker">{tr("Method", "Postup")} · 06</div>
<h2>{tr("Repeat the check offline", "Zopakuj kontrolu bez připojení")}</h2>
<p>{tr("We screened saved first replies without the key, fixed the selections, then verified every pair against the original answers. The first step requires matching decisions and, for answers, equal decimals and units. Next compare row IDs as sets. A conflict requires two existing rows, an unknown requires none. Unusable replies and abstentions never qualify.",
"Nejdřív jsme bez klíče porovnali první uložené odpovědi, zaznamenali výběr a potom každou dvojici ověřili proti řešení. Nejprve musí souhlasit rozhodnutí a u čísel hodnota i jednotka. Dále porovnáme množiny kódů. Rozpor musí uvádět dva existující řádky, chybějící údaj žádný. Neplatné odpovědi a zdržení se odpovědi výběrem neprojdou.")}</p>
<p>{tr("These retrospective counts describe six separate tasks with reused questions, translations and shared training. Do not combine the counts or infer performance for a general assistant. The separate omission experiment used new answers on previously studied questions.",
"Jde o zpětný rozbor šesti samostatných úloh. Některé využívají stejné otázky, překlady i tréninková data. Výsledky nesčítej a nevyvozuj z nich výkon obecných asistentů. Samostatný pokus s odebíráním řádků využil nové odpovědi na dříve zkoumané otázky.")}</p>
<p class="note">{tr("Run in the source checkout or developer folder with Python 3.10+ and a new output directory.",
"Spusť v kořeni zdrojového kódu nebo ve složce developer s Pythonem 3.10 či novějším. Zvol nový výstupní adresář.")}</p>
<pre><code>python -BS -m experiments.agreement.verify --out runs/paired
python -BS -m experiments.omission.verify --out runs/omissions</code></pre>
<details><summary>{tr("Source data and license", "Zdroje dat a licence")} · ČSÚ · CC BY 4.0</summary>
<pre>{escape(credits)}</pre></details></section>
</main><footer><div class="actions"><b>Veritas Table Bench · 0.3.0</b><a href="#main">{tr("Back to top", "Zpět nahoru")} ↑</a></div></footer>
</body></html>
""".encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", type=Path, required=True)
    parser.add_argument("--lang", choices=("cs", "en"), default="cs")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.suffix.lower() != ".html":
        parser.error("use an HTML output file")
    data = render(args.replay, args.lang)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("xb") as target:
        target.write(data)
