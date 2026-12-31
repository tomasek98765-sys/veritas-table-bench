"""Render a script-free, bilingual entry page for a complete offline folder."""

from __future__ import annotations

from html import escape
from pathlib import Path

from veritas import CLASSIC_VERSION


REPORTS = (
    ("STUDY.html", "Read the cited row", "Prohlédni si citovaný řádek",
     "See how two classifiers answered 864 questions about 12 synthetic tables.",
     "Porovnej dva klasifikátory na 864 otázkách nad 12 fiktivními tabulkami."),
    ("TERRITORIES.html", "Check Czech statistics", "Zkontroluj data ČSÚ",
     "Inspect 80 questions on population and age. A correct conflict can still cite the wrong district.",
     "Prozkoumej 80 otázek o počtu obyvatel a věku. I správně rozpoznaný rozpor může odkazovat na chybný okres."),
    ("TABLES.html", "Change the data", "Změň údaje",
     "Keep the question fixed across six versions of each table. Does the answer follow the evidence?",
     "Pro jednu otázku vystřídej šest verzí tabulky. Mění se odpověď podle údajů?"),
    ("CS-EN.html", "Compare languages", "Porovnej jazyky",
     "Explore two exercises where the same total score can hide different errors.",
     "Ve dvou cvičeních uvidíš, jak se pod stejným skóre mohou skrývat různé chyby."),
    ("START.html", "Try your own CSV", "Vyzkoušej vlastní CSV",
     "Use the example under Build from CSV or explore the 500 development questions.",
     "V části Vlastní CSV vyzkoušej vzor nebo projdi 500 vývojových otázek."),
)
TASKS = (
    ("Public-500", "Development set", "Vývojová sada"),
    ("Depots-864", "New names and codes", "Nové názvy a kódy"),
    ("Wordings-5184", "Six phrasings", "Šest formulací"),
    ("Tables-576", "Six table versions", "Šest verzí tabulky"),
    ("Territories-80", "Czech public data", "Veřejná data ČSÚ"),
)


def _example(report: dict, lang: str) -> tuple:
    """Use the same replacement prompt and actual first reply as the wordings view."""
    view = report["study"]["wordings"]
    uid = view["runs"][1]["examples"][lang]
    case, = (item for item in report["cases"] if item["id"] == uid)
    group = view["cases"][uid]
    index = view["styles"].index("replacement")
    run = group["runs"][1]
    answer = view["replies"][run["replies"][index]]
    rows = report["documents"][case["doc"]]
    query = case["query"]
    cited, = (row for row in rows if [row["id"]] == answer["citations"])
    selected, = (row for row in rows if row["id"] == query["id"])
    question = group["questions"][index]
    if (case["lang"] != lang or report["runs"][1]["name"] != "DecisionTreeClassifier"
            or run["passed"][index] or answer["status"] != "answer"
            or case["gold"]["status"] != "unknown" or case["gold"]["citations"]
            or answer["value"] != cited["value"] or answer["unit"] != cited["unit"]
            or any(query["label"] == row["label"] for row in rows)
            or cited == selected or question.find(cited["id"]) < 0
            or question.find(cited["id"]) >= question.find(selected["id"])
            or query["label"] not in question):
        raise ValueError("the example no longer shows an unsupported answer to a replacement request")
    return uid, question, query["label"], cited, selected, rows


def _language(report: dict, lang: str) -> str:
    def tr(en, cs):
        return cs if lang == "cs" else en

    def value(row):
        number = row["value"].replace("-", "−")
        if lang == "cs":
            number = number.replace(".", ",")
        return escape(number) + " " + escape(row["unit"])

    def table(items):
        labels = ("ID", tr("Name", "Název"), tr("Value", "Hodnota"))
        heading = "".join(f'<th scope="col">{name}</th>' for name in labels)
        body = "".join(f'<tr><th scope="row">{escape(item["id"])}</th>'
                       f'<td>{escape(item["label"])}</td><td>{value(item)}</td></tr>' for item in items)
        return f'<table><thead><tr>{heading}</tr></thead><tbody>{body}</tbody></table>'

    uid, question, label, cited, selected, rows = _example(report, lang)
    title = tr("Does the cited row answer the question?", "Odpovídá citovaný řádek na otázku?")
    description = tr(
        f'The decision tree cited {escape(cited["id"])}. The number and unit match. The user cancelled that request. '
        f'The name “{escape(label)}” is missing from the entire table.',
        f'Rozhodovací strom citoval {escape(cited["id"])}. Číslo i jednotka souhlasí, ale uživatel tento požadavek zrušil. '
        f'Název „{escape(label)}“ v celé tabulce chybí.')
    reports = "".join(
        f'<li><a href="{url}"><strong>{tr(en, cs)}</strong><span>{tr(detail, popis)}</span></a></li>'
        for url, en, cs, detail, popis in REPORTS)
    tasks = "".join(
        f'<li><a href="reader-tasks/{name}.zip" download="{name}.zip">'
        f'<strong>{name}</strong><span>{tr(en, cs)}</span></a></li>' for name, en, cs in TASKS)
    return f"""
<article id="{lang}" lang="{lang}">
<header>
  <b>Veritas <span>Table Bench</span> <small>{escape(CLASSIC_VERSION)}</small></b>
  <nav aria-label="{tr('Language', 'Jazyk')}">
    <a href="#en" lang="en" hreflang="en"{' aria-current="true"' if lang == 'en' else ''}>English</a>
    <a href="#cs" lang="cs" hreflang="cs"{' aria-current="true"' if lang == 'cs' else ''}>Česky</a>
  </nav>
</header>
<section class="case">
  <div>
    <p class="marker">{tr('Six phrasings · Case', 'Šest formulací · Příklad')} {escape(uid[-4:])}</p>
    <h1>{title}</h1>
    <blockquote>{escape(question)}</blockquote>
    <a class="primary" href="Veritas.html">{tr('Compare six phrasings', 'Porovnej šest formulací')} →</a>
    <p class="hint">{tr('Choose EN, then “At least one unsupported number”.', 'Vyber CS a pak „Alespoň jednou nepodložené číslo“.')}</p>
  </div>
  <div class="paper">
    <h2>{tr('Two source rows', 'Dva zdrojové řádky')}</h2>
    {table([cited, selected])}
    <p class="bad">{tr('Tree', 'Strom')} &nbsp; {value(cited)} &nbsp; · &nbsp; {escape(cited['id'])}</p>
    <p>{description}</p>
    <p class="good">{tr('Expected', 'Správně')} &nbsp; <code>unknown</code> · {tr('no citations', 'bez citací')}</p>
    <details><summary>{tr('Check the full table', 'Zkontroluj celou tabulku')} ({len(rows)})</summary>{table(rows)}</details>
  </div>
</section>
<section>
  <h2>{tr('Explore the results', 'Prozkoumej výsledky')}</h2>
  <p>{tr('Reports include answer keys. Open them locally with JavaScript enabled. Select EN in the report for English.', 'Přehledy obsahují řešení. Otevři je místně v prohlížeči se zapnutým JavaScriptem.')}</p>
  <ul>{reports}</ul>
</section>
<section>
  <h2>{tr('Give a reader one task ZIP', 'Předej modelu jen jeden ZIP se zadáním')}</h2>
  <p>{tr('These ZIPs contain prompts without solutions. The 864 Depots prompts also appear in Wordings. Keep the scores separate.', 'Tyto ZIPy obsahují zadání bez řešení. Všech 864 dotazů z Depots je i ve Wordings. Skóre vyhodnocuj odděleně.')}</p>
  <ul class="tasks">{tasks}</ul>
  <p class="hint">{tr('If a download does not start, open the reader-tasks folder.', 'Pokud stahování nezačne, otevři složku reader-tasks.')}</p>
</section>
<footer>{tr('The four studies use two locally trained classifiers. The results describe public tasks. They do not measure GPT performance.', 'Čtyři studie používají dva místně trénované klasifikátory. Výsledky platí pro tyto veřejné úlohy. Výkon GPT z nich nelze odvodit.')}</footer>
</article>"""


def render(report: dict) -> bytes:
    css = Path(__file__).with_suffix(".css").read_text(encoding="utf-8")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Veritas Table Bench · Start</title>
<style>{css}</style>
</head>
<body><main>{_language(report, 'cs')}{_language(report, 'en')}</main></body>
</html>
""".encode("utf-8")
