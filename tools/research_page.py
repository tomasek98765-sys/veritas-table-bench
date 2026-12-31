"""Static, bilingual entry point for the verified research collection."""

from __future__ import annotations

from html import escape
import json

from veritas import CLASSIC_VERSION
from veritas.world.catalog import CATALOG
from . import collection_page as base
from .audit_citations import require

TASKS = (
    ("Districts-576", "Published ages, two years", "Průměrný věk za dva roky"),
    ("Signal-48", "Instrument readings with identical values", "Měřidla se shodnými hodnotami"),
    ("Filters-756", "One real municipality is missing", "Chybí jedna skutečná obec"),
    ("Order-1512", "Two word orders for every Filters case", "Dvě pořadí slov u každé úlohy Filters"),
    ("Beroun-576", "Two years and two columns per municipality", "Dva roky a dva sloupce pro každou obec"),
    ("Placement-768", "Four forms of each direct Beroun query", "Čtyři znění každé přímé otázky ze sady Beroun"),
    ("Names-240", "Five places called Olešná", "Pět obcí jménem Olešná"),
    ("Public-500", "Public development questions", "Veřejné vývojové otázky"),
    ("Depots-864", "Original depot questions", "Původní otázky o skladech"),
    ("Wordings-5184", "Six versions, includes Depots-864", "Šest formulací včetně Depots-864"),
    ("Tables-576", "Six versions of each table", "Šest verzí tabulky"),
    ("Territories-80", "District, region and national statistics", "Okresy, kraje a celá republika"),
)


def example(data, tr):
    case, = [c for c in data["cards"] if c["id"] == data["first"]]
    require(case["year"] == 2024 and case["lang"] == "cs" and case["target"] == "CZ0413"
            and case["competitor"] == "CZ0411" and case["expected"]["citations"] == [case["target"]],
            "worked example changed")
    rows = {r["id"]: r for r in data["tables"][case["year"]]}
    needed, other = (rows[case[key]] for key in ("target", "competitor"))
    require(needed["label"] == "Sokolov" and other["label"] == "Cheb"
            and needed["value"] == other["value"] == case["expected"]["value"]
            and needed["unit"] == other["unit"] == "years", "worked example is no longer a tie")
    expected = dict(id=case["id"], status="answer", value=needed["value"], unit="years", citations=[other["id"]])
    require(len(case["raw"]) == 2 and all(json.loads(raw) == expected for raw in case["raw"]),
            "headline is unsupported by the original replies")
    age = tr(needed["value"], needed["value"].replace(".", ","))
    selected = []
    for row, token, desc in ((needed, "both", tr("Requested", "Hledaný")),
                              (other, "extra", tr("Cited by both", "Oba citovaly"))):
        selected.append(f'<tr class="{token}"><th scope="row">{escape(row["label"])}'
                        f'<span>{row["id"]}</span></th><td>{age}</td><td>{desc}</td></tr>')
    return f"""<figure class="proof">
    <div class="labelrow"><span>{tr("Original question · Czech", "Původní otázka · česky")}</span><span>Districts-576</span></div>
    <blockquote lang="cs">{escape(case["question"])}</blockquote>
    <table>
      <caption>{tr("Mean age in years on 1 January 2024 · 2 of 50 rows", "Průměrný věk v letech k 1. 1. 2024 · 2 z 50 řádků")}</caption>
      <thead><tr><th scope="col">{tr("District", "Okres")}</th><th scope="col">{tr("Age", "Věk")}</th>
      <th scope="col">{tr("Evidence", "Citace")}</th></tr></thead>
      <tbody>{''.join(selected)}</tbody>
    </table>
    <figcaption class="result"><p><b>{tr("Wrong row.", "Chybný řádek.")}</b>
    {tr("The number and unit match even in the cited row. Only the district code exposes the mistake.",
        "I v citovaném řádku sedí číslo a jednotka. Chybu odhalí až kód okresu.")}</p></figcaption>
  </figure>"""


def bar(name, stats, tr):
    c = stats["counts"]
    total, exact = c["answer_total"], c["answer_passed"]
    value = stats["details"]["answer_value_unit"]
    wrong, other = value - exact, total - value
    require(0 <= exact <= value <= total == 192 and wrong == stats["details"]["right_number_unit_wrong_citations"],
            "incorrect chart totals")
    return f"""<div class="measure">
      <div class="labelrow"><strong>{name}</strong>
      <span>{tr("Right value and unit", "Správná hodnota a jednotka")} · {value}/{total}</span></div>
      <div class="bar" aria-hidden="true"><div class="match" style="width:{100 * exact / total:.7f}%"></div>
        <div class="wrong" style="width:{100 * wrong / total:.7f}%"></div></div>
      <div class="key"><span><b>{exact}</b> {tr("exact", "zcela správně")}</span>
        <span><b>{wrong}</b> {tr("wrong citation", "chybná citace")}</span>
        <span><b>{other}</b> {tr("other misses", "jiné chyby")}</span></div>
    </div>"""


def packets(tr):
    items = []
    credits = {"Districts-576": "explore/reader-tasks/CREDIT.txt", "Territories-80": "audit/DATA.txt",
               "Beroun-576": "explore/reader-tasks/CREDIT-BEROUN.txt",
               "Placement-768": "explore/reader-tasks/CREDIT-BEROUN.txt",
               "Names-240": "explore/reader-tasks/CREDIT-NAMES.txt",
               "Filters-756": "explore/reader-tasks/CREDIT-MUNICIPALITIES.txt",
               "Order-1512": "explore/reader-tasks/CREDIT-MUNICIPALITIES.txt"}
    for name, en, cs in TASKS:
        credit = ""
        if name in credits:
            credit = f'<a class="credit" href="{credits[name]}" download>+ {tr("Data credit", "Zdroj dat")} · TXT</a>'
        items.append(f'<li><a href="explore/reader-tasks/{name}.zip" download>{name} ↓ ZIP</a>'
                     f'<span>{tr(en, cs)}</span>{credit}</li>')
    return f"""<details id="packets">
    <summary>{tr("Download a task without its answer key", "Stáhnout zadání bez řešení")} · {len(TASKS)}</summary>
    <p>{tr("Choose one packet. Keep the linked credit file with its ZIP. Give the reader only the exact prompts. These are replication tasks. Some reuse the same data and questions.",
           "Vyber jednu sadu. K ZIPu přilož případný soubor se zdrojem dat. Modelu předej pouze přesná zadání. Sady slouží k opakování měření. Některé sdílejí data a otázky.")}</p>
    <ul class="tasks">{''.join(items)}</ul>
    <a href="explore/reader-tasks/REQUESTS.txt">{tr("Request digests and case counts", "Kontrolní součty otázek a počty případů")}</a>
  </details>"""


def order_example(tr, suffix, order):
    results = order["results"]
    def subset(reader, language):
        x = results[reader]["by_language"][language]["by_condition"]["name_missing"]
        a, b = x["name"], x["code"]
        require(a["total"] == b["total"] == 54 and a["passed"] == x["both"] + x["name_only"]
                and b["passed"] == x["both"] + x["code_only"]
                and x["both"] + x["name_only"] + x["code_only"] + x["neither"] == 54,
                "inconsistent order study totals")
        return f"{a['passed']}/54 → {b['passed']}/54"
    window, gru = (subset(reader, "en") for reader in ("window", "gru"))
    cs = subset("window", "cs")
    require(cs == subset("gru", "cs"), "Czech results differ")
    return f"""<article class="order-note">
      <div>
        <p class="kicker">Filters-756 · Order-1512</p>
        <h3>{tr("Does it matter which word comes first?", "Záleží na pořadí slov?")}</h3>
        <p>{tr("The table omits Benešov. Window says it cannot tell in both cases. When the code comes first, it also cites the code for Bílkovice twice.",
               "V tabulce chybí Benešov. Window v obou případech odpoví, že údaj nelze určit. Když je první kód, přidá k odpovědi dvakrát kód Bílkovic.")}</p>
        <div class="links">
          <a href="explore/Filters{suffix}">{tr("Inspect the original replies", "Prohlédnout původní odpovědi")} →</a>
          <a href="guides/filters{suffix}">{tr("Try a CSV", "Vyzkoušet na CSV")}</a>
        </div>
      </div>
      <div class="order-fig">
        <strong>{tr("Missing name · exact passes", "Chybějící název · správně")}</strong>
        <p>{tr("Name first → Code first", "Nejdřív název → Nejdřív kód")}</p>
        <div>EN · Window <b>{window}</b></div>
        <div>EN · GRU <b>{gru}</b></div>
        <div>CS · {tr("Both models", "Oba modely")} <b>{cs}</b></div>
      </div>
    </article>"""


def beroun_example(tr, suffix, placement):
    counts = placement["overlap"]
    require(counts == {"both": 703, "window_only": 14, "gru_only": 14, "neither": 37}
            and all(placement["results"][name]["all"]["passed"] == 717 for name in ("window", "gru")),
            "incorrect Placement totals")
    return f"""<article class="order-note">
      <div>
        <p class="kicker">Beroun-576 · Placement-768</p>
        <h3>{tr("Same score, different errors", "Stejné skóre, jiné chyby")}</h3>
        <p>{tr("Each model passed 717 of 768 questions. In 28 cases only one passed. Compare both first replies to the exact same input, then move the reminder to see the other version.",
               "Oba modely uspěly v 717 ze 768 otázek. Ve 28 případech uspěl jen jeden. Porovnej první odpovědi na stejné zadání a pak se podívej, co změní přesun pokynu.")}</p>
        <div class="links"><a href="explore/Beroun{suffix}">{tr("Compare the replies", "Porovnat odpovědi")} →</a></div>
      </div>
      <div class="order-fig">
        <strong>{tr("Which model passed?", "Který model uspěl?")}</strong>
        <div>{tr("Both", "Oba modely")} <b>{counts['both']}</b></div>
        <div>{tr("Window only", "Jen Window")} <b>{counts['window_only']}</b></div>
        <div>{tr("GRU only", "Jen GRU")} <b>{counts['gru_only']}</b></div>
        <div>{tr("Neither", "Ani jeden")} <b>{counts['neither']}</b></div>
      </div>
    </article>"""


def names_example(tr, suffix, names):
    results = names["results"]
    require(names["examples"]["primary"]["affected"] == []
            and names["overlap"] == {"n": 240, "both": 159, "window_only": 9, "gru_only": 8, "neither": 64},
            "incorrect Names overlap")
    numbers = []
    for key, initial in (("window", 11), ("gru", 12)):
        study = results[key]
        require(study["primary"] == dict(n=20, local_exact=initial, persisted=0, exact_unknown=20, unsupported=0),
                "incorrect Names primary outcome")
        shift = study["complete_to_resolved"]
        require(shift["n"] == sum(shift[k] for k in ("both", "lost", "gained", "neither")) == 40
                and shift["both"] + shift["lost"] == study["contexts"]["complete"]["passed"]
                and shift["both"] + shift["gained"] == study["contexts"]["resolved"]["passed"],
                "incorrect Names transitions")
        numbers.append(f"{shift['both'] + shift['lost']}/40 → {shift['both'] + shift['gained']}/40")
    return f"""<article class="order-note">
      <div>
        <p class="kicker">Names-240</p>
        <h3>{tr("Five places called Olešná", "Pět obcí jménem Olešná")}</h3>
        <p>{tr("Which row should you cite when a code and a name disagree? Try the question, then compare the four first replies. When we added district codes to the labels alone, both models correctly returned unknown on all 20 matched lookups.",
               "Který řádek citovat, když si kód a název odporují? Zkus odpovědět a porovnej první odpovědi obou modelů a dvou pravidel. Po doplnění okresu jen v tabulce odpověděly oba modely u všech 20 sledovaných dotazů správně „neznámé“.")}</p>
        <div class="links"><a href="explore/Names{suffix}">{tr("Try the question", "Vyzkoušet otázku")} →</a></div>
      </div>
      <div class="order-fig">
        <strong>{tr("Full labels · two rows to ten", "Úplné názvy · ze dvou řádků na deset")}</strong>
        <div>Window <b>{numbers[0]}</b></div>
        <div>GRU <b>{numbers[1]}</b></div>
        <p>{tr("The same questions with more municipalities.", "Stejné otázky s více obcemi v tabulce.")}</p>
      </div>
    </article>"""


def language_links():
    return "\n".join(f'<a href="languages/Veritas-Languages.html#{code}" lang="{item["tag"]}"'
                     f' dir="{item["dir"]}">{escape(item["name"])}</a>'
                     for code, item in CATALOG.items())


def render(lang, data, signal, wheel, order, placement, names):
    tr = base.localize(lang)
    suffix = tr(".html", ".cs.html")
    district = "explore/Districts-576" + suffix
    short = "explore/Signal-48" + suffix
    stats = data["summary"]
    title = tr("Correct age. Wrong district.", "Správný věk. Chybný okres.")
    w, g = (stats[name]["counts"] for name in ("window", "gru"))
    sw, sg = (signal[name]["counts"] for name in ("window", "gru"))
    require(w["total"] == g["total"] == 576 and sw["total"] == sg["total"] == 48, "incorrect study size")
    more = base.development(lang, wheel).replace('id="develop"', 'id="work"')
    main = f"""<section class="hero">
  <div>
    <p class="kicker">Veritas {CLASSIC_VERSION} · {tr("Offline table benchmark", "Test odpovědí nad tabulkami")}</p>
    <h1>{tr("Correct age.", "Správný věk.")}<span>{tr("Wrong district.", "Chybný okres.")}</span></h1>
    <p class="intro">{tr("Two small language models both gave the right age for Sokolov. Both cited Cheb. Veritas checks the value, unit and evidence together.",
        "Dva malé jazykové modely uvedly správný věk pro okres Sokolov. Oba citovaly Cheb. Veritas ověřuje hodnotu, jednotku i zdrojový řádek.")}</p>
    <div class="actions">
      <a class="primary" href="languages/Veritas-Languages.html">{tr("Try it in 14 languages", "Vyzkoušet ve 14 jazycích")} →</a>
      <a class="secondary" href="explore/START.html#csv-{lang}">{tr("Use your CSV", "Vlastní CSV")}</a>
    </div>
    <nav class="workspace-langs" aria-label="{tr("Practice language", "Jazyk cvičení")}">{language_links()}</nav>
    <p class="note">{tr("Choose “Replay the AI error” to compare two gauges reading 99.32 kPa. The original questions are in Czech and English.",
                        "Zvol „Přehrát chybu AI“ a porovnej dvě měřidla s údajem 99,32 kPa. Původní otázky jsou česky a anglicky.")}</p>
    <div class="links quick">
      <a href="languages/Veritas-Languages.html?evidence=p02&amp;view=compare#{lang}">{tr("Compare two replies", "Porovnat dvě odpovědi")}</a>
      <a href="languages/Veritas-Languages.html?evidence=p01#{lang}">{tr("Which rows prove the answer?", "Které řádky dokazují odpověď?")}</a>
      <a href="languages/Veritas-Languages.html?guide=trial#{lang}">{tr("Compare prompts A/B", "Porovnat pokyny A/B")}</a>
      <a href="languages/Veritas-Languages.html?guide=places&amp;set={lang}#{lang}">{tr("Replay Places-72", "Přehrát Places-72")}</a>
      <a href="languages/Veritas-Languages.html?guide=anchor&amp;set={lang}#{lang}">{tr("Replay Anchor-72 II", "Přehrát Anchor-72 II")}</a>
      <a href="guides/review{suffix}">{tr("Read the gains and losses", "Jak číst zisky a ztráty")}</a>
      <a href="languages/index{suffix}">{tr("Language guide", "Průvodce jazyky")}</a>
      <a href="explore/FirstSteps{suffix}">{tr("Three questions in English", "Tři otázky česky")}</a>
      <a href="guides/lab{suffix}">{tr("Compare two systems", "Porovnat dva systémy")} · Python</a>
      <a href="explore/START.html#saved-{lang}">{tr("Open a result", "Otevřít výsledek")}</a>
      <a href="guides/compatibility{suffix}">{tr("Check the download", "Ověřit balíček")}</a>
    </div>
  </div>
  <div class="case">{example(data, tr)}
    <div class="links">
      <a href="{district}">{tr("Inspect both replies", "Prohlédnout obě odpovědi")} →</a>
      <a href="#results">{tr("Results for 576 cases", "Výsledky 576 otázek")}</a>
    </div>
  </div>
</section>
<section class="band" id="results">
  <p class="kicker">Districts-576 · {tr("Published data from the Czech Statistical Office", "Veřejná data Českého statistického úřadu")}</p>
  <h2>{tr("What does a number-only check miss?", "Co přehlédne kontrola samotného čísla?")}</h2>
  <p>{tr("Of the 576 questions, 192 have a numeric answer. The striped section shows cases with the right value and unit but the wrong row. Every attempt counts.",
         "U 192 z 576 otázek je správnou odpovědí číslo. Pruhovaná část ukazuje správnou hodnotu s jednotkou, ale chybný řádek. Počítáme všechny pokusy.")}</p>
  <div class="figure">{bar("Window", stats["window"], tr)}{bar("GRU", stats["gru"], tr)}</div>
  <p>{tr(f"Across the entire study, Window passed {w['passed']}/576 and GRU passed {g['passed']}/576. On 384 conflicting or missing requests they gave {w['unsupported_number']} and {g['unsupported_number']} unsupported numbers respectively.",
         f"V celé studii zvládl Window {w['passed']} z 576 otázek a GRU {g['passed']} z 576. U 384 dotazů s rozporem nebo chybějícím údajem uvedl Window nepodložené číslo {w['unsupported_number']}krát a GRU {g['unsupported_number']}krát.")}</p>
  <p class="note">{tr("The study deliberately selects equal rounded ages. The questions share rows and wording. These two specialized models were trained on 500 public examples. Their results cannot predict the performance of a general assistant.",
         "Záměrně jsme vybrali shodné zaokrouhlené hodnoty. Otázky sdílejí řádky i formulace. Oba specializované modely se učily na 500 veřejných příkladech. Výsledky nelze přenášet na obecné asistenty.")}</p>
  <details class="fold"><summary>{tr("Paired changes, errors, original replies and sources", "Změny v obou jazycích, chyby, původní odpovědi a zdroje")}</summary>
  <div class="links">
    <a href="explore/Pairs{suffix}">{tr("Inspect 45 gains and 9 losses across both languages", "Prohlédnout 45 zlepšení a 9 zhoršení v obou jazycích")}</a>
    <a href="guides/paired-review{suffix}">{tr("Compare your runs", "Porovnat vlastní běhy")}</a>
    <a href="explore/Agreement{suffix}">{tr("See where both readers agree and fail", "Kdy se oba modely shodnou a mýlí")}</a>
    <a href="evidence/districts/review.html">{tr("Review all 1,152 attempts", "Zkontrolovat 1 152 pokusů")}</a>
    <a href="developer/experiments/districts/ages.csv" download>{tr("Source values", "Zdrojové hodnoty")} · CSV</a>
    <a href="explore/reader-tasks/CREDIT.txt">{tr("Data sources and CC BY 4.0", "Prameny a CC BY 4.0")}</a>
  </div>
  </details>
</section>
<section class="band" id="values">
  <p class="kicker">{tr("Try your own CSV", "Vyzkoušej vlastní CSV")} · Values-96</p>
  <h2>{tr("What if the requested name is missing?", "Co když hledaný název chybí?")}</h2>
  <p>{tr("Both small readers got all 32 ordinary lookups right. When a name was missing, both gave numbers on all 32 requests. In 60 of those 64 mistakes, the number and unit matched the cited row.",
         "Oba malé modely zvládly všech 32 běžných dotazů. Když název chyběl, oba uvedly číslo u všech 32 dotazů. U 60 z těchto 64 chyb souhlasilo číslo i jednotka s citovaným řádkem.")}</p>
  <details class="fold"><summary>{tr("192 replies, two practice rules and your own CSV", "192 odpovědí, dvě cvičná pravidla a vlastní CSV")}</summary>
  <div class="two">
    <article class="tool">
      <h3>{tr("The first 192 replies", "Prvních 192 odpovědí")}</h3>
      <p>{tr("Compare Window 6 and GRU on four fictional rows. Switch languages or inspect the raw attempt.",
             "Porovnej Window 6 a GRU nad čtyřmi fiktivními řádky. Přepni jazyk nebo si prohlédni původní odpověď.")}</p>
      <div class="links"><a href="explore/Values-96{suffix}">{tr("Inspect model replies", "Prohlédnout odpovědi modelů")} →</a></div>
    </article>
    <article class="tool">
      <h3>{tr("Change one cell", "Změň jedinou buňku")}</h3>
      <p>{tr("Two programmed rules use the same questions. One copies an excluded value. See which tests catch it.",
             "Dvě naprogramovaná pravidla řeší stejné otázky. Jedno kopíruje vynechanou hodnotu. Zjisti, kdy to kontrola odhalí.")}</p>
      <div class="links"><a href="explore/Practice{suffix}">{tr("Try both rules", "Zkusit obě pravidla")} →</a></div>
    </article>
  </div>
  <div class="links"><a href="guides/value-probe{suffix}">{tr("Use your own table", "Použít vlastní tabulku")}</a>
  <a href="developer/examples/value-exercise.csv" download>{tr("Example CSV", "Ukázkové CSV")}</a>
  <a href="values/audit.json">{tr("Audit record", "Protokol kontroly")} · JSON</a></div>
  </details>
  <p class="note">{tr("Four fictional rows in a public development set. The four variants of each question are related.",
                       "Čtyři fiktivní řádky z veřejné vývojové sady. Čtyři varianty téže otázky spolu souvisejí.")}</p>
</section>
<section class="band" id="studies">
  <p class="kicker">{tr("Explore the evidence", "Prohlédnout výsledky")}</p>
  <h2>{tr("Investigate a mistake", "Prozkoumej konkrétní chybu")}</h2>
  <div class="directory">
    <details class="fold"><summary>{tr("Which of five places named Olešná?", "Která z pěti obcí jménem Olešná?")}</summary>
      {names_example(tr, suffix, names)}
    </details>
    <details class="fold"><summary>{tr("Same score, different errors in Beroun", "Beroun · stejné skóre, odlišné chyby")}</summary>
      {beroun_example(tr, suffix, placement)}
    </details>
    <details class="fold"><summary>{tr("Does the order of the name and code matter?", "Záleží na pořadí názvu a kódu?")}</summary>
      {order_example(tr, suffix, order)}
    </details>
    <details class="fold"><summary>{tr("Other studies, case reports and source checks", "Další studie, jednotlivé případy a kontrola zdrojů")}</summary>
  <div class="reports">
    <article class="tool">
      <h3>Signal-48</h3>
      <a href="{short}">{tr("Compare wordings", "Porovnat formulace")} →</a>
      <p>{tr(f"One extra sentence changes the evidence. Window and GRU passed {sw['passed']}/48 and {sg['passed']}/48. Find the questions where only one succeeded.",
             f"Jediná věta navíc změní citaci. Window zvládl {sw['passed']}/48 a GRU {sg['passed']}/48. Najdi případy, kdy uspěl jen jeden.")}</p>
    </article>
    <article class="tool">
      <h3>{tr("Four classifier studies", "Čtyři studie klasifikátorů")}</h3>
      <a href="classifiers{suffix}">{tr("View studies", "Otevřít studie")} →</a>
      <p>{tr("Inspect rewritten questions, changing tables and a Czech statistics pilot. The two classifiers use a different method from the language models.",
             "Prozkoumej různá znění, změny tabulek a pilot s českými statistikami. Klasifikátory pracují jinak než oba jazykové modely.")}</p>
    </article>
    <article class="tool">
      <h3>{tr("Your own CSV", "Vlastní CSV")}</h3>
      <a href="explore/START.html">{tr("Open the dashboard", "Otevřít přehled")} →</a>
      <p>{tr("Load a local table or use the included example. Check decisions, quantities and row citations without an account or installation.",
             "Načti vlastní tabulku nebo vyzkoušej přiloženou. Ověř rozhodnutí, hodnoty a citace bez účtu a bez instalace.")}</p>
    </article>
  </div>
  <div class="links">
    <a href="evidence/signal48/review.html">{tr("Signal-48 case review", "Jednotlivé případy Signal-48")}</a>
    <a href="evidence/filters/models/review.html">{tr("Filters-756 case review", "Jednotlivé případy Filters-756")}</a>
    <a href="evidence/order/models/review.html">{tr("Order-1512 case review", "Jednotlivé případy Order-1512")}</a>
    <a href="evidence/beroun/models/review.html">{tr("Beroun-576 case review", "Jednotlivé případy Beroun-576")}</a>
    <a href="evidence/placement/models/review.html">{tr("Placement-768 case review", "Jednotlivé případy Placement-768")}</a>
    <a href="evidence/names/models/review.html">{tr("Names-240 case review", "Jednotlivé případy Names-240")}</a>
    <a href="explore/CS-EN.html">{tr("Language comparison", "Porovnání jazyků")}</a>
    <a href="guides/citations{suffix}">{tr("Audit a citation", "Ověření citace")}</a>
  </div>
    </details>
    <details class="fold"><summary>{tr("Overlapping questions in the 12 packets", "Překryv otázek ve 12 sadách")}</summary>
    <p>{tr("11,680 requests include 10,816 distinct prompts. All 864 Depots prompts appear again in Wordings. Two other study pairs share tables without repeating exact prompts.",
        "V 11 680 požadavcích je 10 816 různých zadání. Všech 864 zadání z Depots se opakuje ve Wordings. Další dvě dvojice studií sdílejí tabulky bez doslovného opakování zadání.")}</p>
    <div class="links">
      <a href="guides/overlap{suffix}">{tr("Check a packet before collection", "Zkontrolovat sadu před sběrem odpovědí")} →</a>
      <a href="overlap/comparisons.tsv" download>{tr("All 132 comparisons", "Všech 132 porovnání")} · TSV</a>
      <a href="overlap/catalog.json" download>{tr("Counts and fingerprints", "Počty a otisky")} · JSON</a>
      <a href="overlap/Veritas-Overlap.pyz" download>{tr("Offline checker", "Kontrola bez připojení")} · Python</a>
    </div>
    </details>
    {packets(tr)}
  </div>
</section>
<section class="band" id="develop">
  <p class="kicker">{tr("For developers", "Pro vývojáře")}</p>
  <h2>{tr("Run a comparison you can reproduce", "Porovnej dva systémy a ověř výsledek")}</h2>
  <p>{tr("Use Python 3.10+ in a fresh copy from a trusted source. Check the files, then compare two rules on four fictional rows. Both get all eight ordinary lookups right.",
         "Použij Python 3.10 nebo novější v čerstvě rozbalené kopii z důvěryhodného zdroje. Ověř soubory a porovnej dvě pravidla na čtyřech fiktivních řádcích. Obě zvládnou všech osm běžných dotazů.")}</p>
  <pre><code>python -IBS verify.py --strict
python -IBS Lab.py practice --out trial --lang {lang}</code></pre>
  <p>{tr("Open", "Otevři")} <code>trial/result/index{suffix}</code>. {tr("With missing names and conflicts included, the scores separate to 12/24 and 24/24.",
         "Po započtení chybějících názvů a rozporů se výsledky liší. První pravidlo získá 12 z 24 bodů, druhé 24 z 24.")}</p>
  <div class="links">
    <a href="guides/lab{suffix}">{tr("Plan a run with your CSV", "Vlastní měření nad CSV")}</a>
    <a href="guides/returns{suffix}">{tr("Verify returned files", "Ověřit odevzdané odpovědi")}</a>
    <a href="share/Veritas-Return.pyz" download>{tr("Return checker", "Kontrola odevzdání")} · Python</a>
    <a href="guides/queue{suffix}">{tr("Review without the key", "Kontrola bez klíče")}</a>
  </div>
  <details class="fold">
    <summary>{tr("Reproduce studies, review errors and contribute", "Zopakovat studie, ověřit chyby a přispět")}</summary>
    <p>{tr("Rebuild the archived studies and examples from saved replies. Run from the extracted folder.",
           "Z uložených odpovědí znovu sestavíš archivované studie a ukázky. Začni v rozbalené složce.")}</p>
    <pre><code>cd developer
python -BS -m tools.recheck --collection</code></pre>
    <div class="links">
    <a href="explore/Review{suffix}">{tr("Try an independent review", "Zkusit posudek bez řešení")}</a>
    <a href="guides/key-review{suffix}">{tr("Check a reference key", "Kontrola správných odpovědí")}</a>
    <a href="guides/fresh-study{suffix}">{tr("Plan a new comparison", "Připravit nový test")}</a>
    <a href="guides/agreement{suffix}">{tr("Check shared errors", "Ověřit společné chyby")}</a>
    <a href="guides/omission{suffix}">{tr("Remove a row", "Zkouška bez řádku")}</a>
    <a href="guides/batch-responses{suffix}">{tr("Import saved responses", "Načíst uložené odpovědi")}</a>
    <a href="developer/docs/submissions.md">{tr("Check contributions", "Kontrola příspěvků")} · Markdown</a>
    </div>
  </details>
</section>
<details class="fold last"><summary>{tr("Operator tools, assignment walkthrough and original files", "Nástroje pro obsluhu, ukázka zadání a původní soubory")}</summary>
{more}
</details>"""
    return base.shell(lang, title, main, research=True)
