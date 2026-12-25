"""Offline start pages for the complete collection. Read each displayed fact from the checked review."""

from __future__ import annotations

from html import escape
import json
from pathlib import Path

from .audit_citations import SOURCE, require
from .package_operator import OPERATOR, DEMO

UID = "q-209906dd6dd1c2562befe457"
STUDIES = (
    ("Territories-80", "TERRITORIES.html", "Czech districts", "České okresy",
     "Population and age in 2024 and 2025", "Počet obyvatel a věk v letech 2024 a 2025"),
    ("Depots-864", "STUDY.html", "New tables", "Nové tabulky",
     "12 synthetic tables created after training", "12 syntetických tabulek vytvořených po tréninku"),
    ("Wordings-5184", "WORDINGS.html", "Six phrasings", "Šest formulací",
     "Same intent, different ways to ask", "Stejný záměr, jiné znění otázky"),
    ("Tables-576", "TABLES.html", "Changing rows", "Změny řádků",
     "96 questions across six table variants", "96 dotazů nad šesti variantami tabulky"),
)


def review_content(page):
    start = b'<script type="application/json" id="records">'
    require(page.count(start) == 1, "missing review data")
    data = json.loads(page.split(start)[1].split(b"</script>", 1)[0])
    require(data["source"] == SOURCE and data["readers"] == ["BernoulliNB", "DecisionTreeClassifier"],
            "unexpected review source or reader order")
    q = data["questions"][UID]
    a = q["attempts"][0]
    reply = json.loads(a["text"])
    require(UID in data["tasks"]["Territories-80"]
            and q["doc"] == "czso-2024-years" and q["lang"] == "en"
            and q["code"] == "CZ0324" and q["label"] == "Plzeň-sever"
            and q["required"] == ["CZ0324", "CZ0325"]
            and q["expected"] == reply["status"] == "conflict" and reply["id"] == UID
            and a["stage"] == 2 and reply["citations"] == ["CZ0323", "CZ0325"],
            "the example no longer supports the explanation")
    rows = {row["id"]: row for row in data["tables"][q["doc"]]}
    selected = [rows[k] for k in ("CZ0323", "CZ0324", "CZ0325")]
    require([row["label"] for row in selected] == ["Plzeň-město", "Plzeň-jih", "Plzeň-sever"]
            and all(row["unit"] == "years" for row in selected), "changed example rows")
    scores = {(r["task"], r["reader"]): r["counts"] for r in data["counts"]}
    require(len(scores) == len(data["counts"]) == 8, "expected four pairs of results")
    for task, *rest in STUDIES:
        for reader in ("bayes", "tree"):
            counts = scores[task, reader]
            require(counts["attempts"] == len(data["tasks"][task]) == int(task.split("-")[-1])
                    and 0 <= counts["exact"] <= counts["attempts"], "unexpected study denominator")
    return q["question"], selected, scores


def localize(lang):
    require(lang in ("en", "cs"), "unknown language")
    return lambda en, cs: cs if lang == "cs" else en


def shell(lang, title, main, *, guide=None, research=False):
    tr = localize(lang)
    home = tr("index.html", "index.cs.html")
    language = tr("cs", "en")
    switch = tr("index.cs.html", "index.html") if not guide else guide + tr(".cs.html", ".html")
    root = "../" if guide else ""
    style = Path(__file__).with_name("collection.css").read_text(encoding="utf-8")
    if research:
        style += "\n" + Path(__file__).with_name("research.css").read_text(encoding="utf-8")
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{escape(title)} · Veritas Table Bench</title>
<style>{style}</style>
</head>
<body>
<a class="skip" href="#main">{tr("Skip to content", "Přejít na obsah")}</a>
<header>
  <a class="brand" href="{root}{home}"><span class="mark" aria-hidden="true"><i></i></span><b>Veritas <span>Table Bench</span></b></a>
  <nav aria-label="{tr("Main", "Hlavní nabídka")}">
    <a href="{root}{home}#studies">{tr("Studies", "Studie")}</a>
    <a href="{root}{home}#develop">{tr("For developers", "Pro vývojáře")}</a>
    <a class="lang" href="{switch}" lang="{language}" hreflang="{language}">{tr("Česky", "English")}</a>
  </nav>
</header>
<main id="main"{' class="guide"' if guide else ''}>
{main}
</main>
<footer>
  <p>{tr("Czech pilot adapted from the Czech Statistical Office, Population of Municipalities, 2024 and corrected 2025 editions.", "Podkladem českého pilotu jsou upravená data ČSÚ z publikace Počet obyvatel v obcích za rok 2024 a z opraveného vydání pro rok 2025.")}</p>
  <p><a href="{root}audit/DATA.txt">{tr("Sources and CC BY 4.0 credit", "Prameny a licence CC BY 4.0")}</a> · <a href="{root}developer/LICENSE">{tr("MIT license", "Licence MIT")}</a> · <a href="{root}BUILD.txt">{tr("Build details", "Údaje o sestavení")}</a> · <a href="{root}SHA256SUMS">SHA-256</a></p>
</footer>
</body>
</html>
""".encode()


def render(lang, content, wheel):
    question, selected, scores = content
    tr = localize(lang)
    suffix = tr(".html", ".cs.html")
    roles = (
        ("extra", tr("Cited despite exclusion", "Citován navzdory vyloučení")),
        ("need", tr("Missing citation", "Chybí citace")),
        ("both", tr("Correctly cited", "Správná citace")),
    )
    evidence = []
    for row, (kind, role) in zip(selected, roles, strict=True):
        value = row["value"]
        number = tr(value, value.replace(".", ","))
        evidence.append(f'<tr class="{kind}"><th scope="row">{escape(row["id"])}'
                        f'<span>{escape(row["label"])}</span></th><td>{escape(number)}</td><td>{role}</td></tr>')
    results = []
    for task, filename, title, name, en, cs in STUDIES:
        fractions = []
        for reader in ("bayes", "tree"):
            c = scores[task, reader]
            fractions.append(f'<td>{c["exact"]} / {c["attempts"]}</td>')
        results.append(f'<tr><th scope="row"><a href="explore/{filename}">{tr(title, name)} →</a>'
                       f'<span>{tr(en, cs)}</span></th>{"".join(fractions)}</tr>')
    heading = tr("How did the wrong district pass a citation check?",
                 "Jak mohl chybný okres projít kontrolou citací?")
    main = f"""
<section class="hero">
  <div>
    <p class="kicker">{tr("Table reading · Study engine", "Čtení tabulek · Hodnoticí postup")} 0.3.0</p>
    <h1>{heading}</h1>
    <p class="intro">{tr("BernoulliNB spotted a conflict between a district code and a name. Both cited rows exist. One of them belongs to the district the question explicitly excludes.", "BernoulliNB rozpoznal rozpor mezi kódem a názvem okresu. Oba citované řádky existují. Jeden z nich patří okresu, který otázka výslovně vylučuje.")}</p>
    <div class="actions">
      <a class="primary" href="audit/review.html">{tr("Inspect the first reply", "Prohlédnout první odpověď")} →</a>
      <a href="guides/citations{suffix}">{tr("Check the method", "Ověřit postup")}</a>
    </div>
    <p class="note">{tr("Open offline. The interactive review needs JavaScript and starts on this exact question.", "Přehled funguje místně s povoleným JavaScriptem. Otevře se na této otázce. Pro češtinu vyber Česky.")}</p>
  </div>
  <figure class="proof">
    <div class="labelrow"><span>{tr("Original question", "Původní otázka")} · EN</span><span>{tr("1 Jan 2024", "1. 1. 2024")}</span></div>
    <blockquote lang="en">{escape(question)}</blockquote>
    <table>
      <thead><tr><th scope="col">{tr("District", "Okres")}</th><th scope="col">{tr("Age in years", "Věk v letech")}</th><th scope="col">{tr("First reply", "První odpověď")}</th></tr></thead>
      <tbody>{"".join(evidence)}</tbody>
    </table>
    <figcaption>{tr("The code points to", "Kód označuje")} <strong>Plzeň-jih</strong>. {tr("The name points to", "Název označuje")} <strong>Plzeň-sever</strong>. {tr("A conflict needs both rows, even when no value can be returned.", "Rozpor vyžaduje oba řádky, i když nelze vrátit jednu hodnotu.")}</figcaption>
  </figure>
</section>
<section class="band" id="studies">
  <p class="kicker">{tr("Four studies", "Čtyři studie")}</p>
  <h2>{tr("How often did the entire reply hold up?", "Kolik odpovědí obstálo včetně citací?")}</h2>
  <p>{tr("Both local classifiers trained on the same 500 development questions. They used the same lookup procedure. Each score counts replies with the correct decision, value, unit and required rows out of all attempts.", "Oba místní klasifikátory trénovaly na stejných 500 vývojových otázkách a používaly stejný postup čtení. Skóre uvádí počet odpovědí se správným rozhodnutím, hodnotou, jednotkou a požadovanými citacemi ze všech pokusů.")}</p>
  <table class="scores">
    <thead><tr><th scope="col">{tr("Open a study", "Otevřít studii")}</th><th scope="col">Bernoulli<wbr>NB</th><th scope="col">Decision<wbr>Tree<wbr>Classifier</th></tr></thead>
    <tbody>{"".join(results)}</tbody>
  </table>
  <p class="note">{tr("All 864 original prompts recur in the six-phrasing study. Keep the scores separate. These measurements cover the two named classifiers. They do not measure GPT performance.", "Všech 864 původních zadání se opakuje ve studii šesti formulací. Skóre nesčítej. Měření se týká uvedených dvou klasifikátorů. Výkon GPT z něj nelze odvodit.")}</p>
  <div class="links">
    <a href="explore/CS-EN.html">{tr("Compare languages", "Porovnat jazyky")}</a>
    <a href="explore/START.html">{tr("Try your own CSV", "Vyzkoušet vlastní CSV")}</a>
    <a href="explore/index.html#{lang}">{tr("All reader tasks", "Všechna zadání")}</a>
  </div>
</section>
{development(lang, wheel)}
"""
    return shell(lang, heading, main)


def development(lang, wheel):
    tr = localize(lang)
    suffix = tr(".html", ".cs.html")
    return f"""<section class="band" id="develop">
  <p class="kicker">{tr("For developers", "Pro vývojáře")}</p>
  <h2>{tr("Run a local example or collect new replies", "Spusť ukázku nebo připrav vlastní sběr")}</h2>
  <div class="two">
    <article class="tool">
      <h3>{tr("Try the 80-question exercise", "Vyzkoušej 80 otázek")}</h3>
      <p>{tr("From this folder, use Python 3.10+ to save seven attempts, verify progress and resume the rest. This local rule needs no API key, network or extra packages.", "V této složce spusť příkazy v Pythonu 3.10 nebo novějším. Místní pravidlo uloží sedm pokusů, ověří stav a dokončí zbytek. Nepotřebuje klíč, síť ani další balíčky.")}</p>
      <pre><code>cd reader-demo
python -BS -m tools.assignment_demo{tr("", " --cs")}</code></pre>
      <div class="links">
        <a href="guides/assignments{suffix}">{tr("Check the scoring", "Ověřit hodnocení")}</a>
        <a href="share/{DEMO}.zip" download>{tr("Practice ZIP", "ZIP s ukázkou")}</a>
      </div>
    </article>
    <article class="tool">
      <h3>{tr("Prepare an independent reader", "Připrav nezávislou čtečku")}</h3>
      <p>{tr("This complete collection contains answers. For a new run, give the operator only the small code ZIP and their two assignment files. Verify the assignment digest separately.", "Tento úplný balíček obsahuje řešení. Pro nový běh předej obsluze jen malý ZIP s kódem a její dva soubory zadání. Otisk zadání ověř zvlášť.")}</p>
      <div class="links">
        <a href="share/{OPERATOR}.zip" download>{tr("Code only", "Pouze kód")} · ZIP</a>
        <a href="guides/operator{suffix}">{tr("Operator instructions", "Návod pro obsluhu")}</a>
      </div>
      <p class="note">{tr("Return only run.json and responses.jsonl for review after checking them for sensitive data.", "Po kontrole citlivých údajů předej k posouzení jen run.json a responses.jsonl.")}</p>
    </article>
  </div>
  <details>
    <summary>{tr("Original 0.3.0 files and offline checks", "Původní soubory 0.3.0 a místní kontroly")}</summary>
    <p>{tr("The original ZIP and wheel are unchanged. The developer folder includes the companion tools. Run the checks below from the top folder of a trusted extraction.", "Původní ZIP a wheel zůstaly stejné. Složka developer obsahuje i doplňkové nástroje. Kontrolu spusť v hlavní složce důvěryhodné rozbalené kopie.")}</p>
    <div class="links">
      <a href="audit/Veritas-0.3.0.zip" download>{tr("Original ZIP", "Původní ZIP")}</a>
      <a href="share/{wheel}" download>Python wheel</a>
      <a href="developer/CONTRIBUTING.md">{tr("Contribute", "Jak přispět")}</a>
      <a href="audit/results/summary.json">{tr("Audit counts", "Počty z kontroly")} · JSON</a>
    </div>
    <pre><code>python -IBS verify.py
cd audit
python -BS -m tools.package_citations --check</code></pre>
  </details>
</section>"""
