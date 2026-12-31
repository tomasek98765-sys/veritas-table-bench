"""Static, offline starting points for the complete download."""
from __future__ import annotations

import base64
from hashlib import sha256
from html import escape
from pathlib import Path

from veritas.studio import __version__
from veritas.studio.webpage import LOCALES

APP = "Veritas-Studio.html"
PARTICIPANT = f"Veritas-tryout-{__version__}"
WHEEL = f"veritas_table_bench-{__version__}-py3-none-any.whl"
PAGES = {"en": "index.html", "cs": "index.cs.html"}
ARROW = ('<svg class="arrow" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
         'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
         '<path d="M4 12h16m-7-7 7 7-7 7"/></svg>')
MARK = ('<svg width="35" height="35" viewBox="0 0 32 32" aria-hidden="true">'
        '<rect width="32" height="32" rx="8" fill="#086756"/>'
        '<path d="M7 10h5l5 11-2 4h-1zm11 8 4-10h5l-7 15z" fill="#fff"/>'
        '<path d="M16 8h4l-3 7-2-4z" fill="#8ce5c5"/></svg>')


def page(code: str) -> bytes:
    def tr(en, cs):
        return {"en": en, "cs": cs}[code]

    switch = tr("cs", "en")
    css = (Path(__file__).with_name("landing.css")).read_text(encoding="utf-8")
    pin = base64.b64encode(sha256(css.encode()).digest()).decode()
    language_links = "".join(
        f'<a lang="{lang}" dir="auto" href="{APP}#{lang}">{escape(label)}</a>'
        for lang, label in LOCALES.items()
    )
    demos = [
        ("studio", tr("Your table", "Vlastní tabulka"),
         tr("Right price, wrong row", "Správná cena, chybný řádek"),
         tr("Two offers say 490 CZK. Try citing P1 and see why the source matters.",
            "Dvě nabídky uvádějí 490 Kč. Zkus citovat P1 a zjisti, proč záleží na zdroji.")),
        ("compare", tr("Comparison", "Porovnání"),
         tr("What changed between runs?", "Co se mezi běhy změnilo?"),
         tr("Compare two scripted answers side by side. Check the value, unit and supporting rows.",
            "Porovnej dvě ukázkové odpovědi vedle sebe. Ověř hodnotu, jednotku i citované řádky.")),
        ("benchmark", "Benchmark",
         tr("Inspect the model replies", "Prozkoumej odpovědi modelů"),
         tr("Replay 90 recorded attempts on 30 questions. Explore 5,000 development tasks, including the pilot.",
            "Přehraj 90 pokusů nad 30 otázkami. Projdi si 5 000 vývojových úloh včetně pilotu.")),
    ]
    cards = "".join(f'<a class="card" href="{APP}#{code}/{slug}"><span class="tag">{kind}{ARROW}</span>'
                    f'<h3>{title}</h3><p>{text}</p></a>' for slug, kind, title, text in demos)
    audit = [
        ("", tr("Search open invoices", "Najít otevřené faktury"), tr("2 found", "2 shody")),
        ("wrong", "BETA · F-182", tr("Marked paid", "Uhrazeno")),
        ("", "BETA · F-182", tr("Reopened", "Znovu otevřeno")),
        ("correct", "ALFA · F-184", tr("Marked paid", "Uhrazeno")),
    ]
    steps = "".join(f'<li class="{style}"><span>{i:02}</span><b>{k}</b><span>{v}</span></li>'
                    for i, (style, k, v) in enumerate(audit, 1))
    return f"""<!doctype html>
<html lang="{code}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'sha256-{pin}'; form-action 'none'; base-uri 'none'">
<title>Veritas Studio · {tr('Start here', 'Začni tady')}</title>
<style>{css}</style>
</head>
<body>
<header><div class="wrap top">
  <strong>{MARK} Veritas Studio <small>{__version__}</small></strong>
  <nav aria-label="{tr('Start guide', 'Úvodní návod')}">
    <a class="guide" href="START-{code.upper()}.txt">{tr("Quick guide", "Stručný návod")}</a>
    <a href="{PAGES[switch]}" lang="{switch}" hreflang="{switch}">{LOCALES[switch]}</a>
  </nav>
</div></header>
<main class="wrap">
  <div class="hero">
    <div class="intro">
      <p class="tag">{tr("Agent audit · Simulation", "Kontrola agenta · Simulace")}</p>
      <h1>{tr("Did the agent follow instructions?",
              "Konečný stav sedí. Kde agent chyboval?")}</h1>
      <p>{tr("Only ALFA’s invoice for 12,500 CZK should be marked paid. Follow the agent’s edits, then run a corrected script.",
             "Jako uhrazenou označ jen fakturu společnosti ALFA na 12 500 Kč. Projdi změny agenta a vyzkoušej opravený postup.")}</p>
      <a class="open" href="{APP}#{code}/agent/rollback">{tr("Open Studio", "Otevřít Studio")}{ARROW}</a>
      <p class="note">{tr("Works offline. No payment is made.", "Funguje offline. Žádná platba neproběhne.")}</p>
    </div>
    <section class="trace">
      <h2>{tr("Invoice history", "Historie faktur")}<span>{tr("4 steps", "4 kroky")}</span></h2>
      <ol>{steps}</ol>
      <p>{tr("The second step changed BETA without permission. Undoing it still leaves a record.",
             "Ve druhém kroku agent bez svolení změnil fakturu BETA. I po vrácení změny zůstává zápis v historii.")}</p>
    </section>
  </div>
  <section class="explore">
    <h2>{tr("More ways to try Studio", "Co dál vyzkoušet")}</h2>
    <div class="cards">{cards}</div>
  </section>
  <details>
    <summary>{tr("Studio in 14 languages", "Studio ve 14 jazycích")}</summary>
    <div class="langs">{language_links}</div>
    <p>{tr("Language changes the interface. Recorded prompts and replies stay in their original language.",
           "Volba jazyka mění rozhraní. Zaznamenané pokyny a odpovědi zůstanou v původním jazyce.")}</p>
  </details>
  <section class="resources">
    <h2>{tr("Included in this folder", "V této složce najdeš")}</h2>
    <div>
      <a href="START-{code.upper()}.txt">{tr("Getting started", "První kroky")}</a>
      <a href="classic/{PAGES[code]}">{tr("Original 1.9.0", "Původní verze 1.9.0")}</a>
      <a href="developer/docs/studio{tr('', '.cs')}.md">{tr("Developer guide", "Návod pro vývojáře")}</a>
      <a href="install/{WHEEL}" download>{tr("Python wheel", "Balíček pro Python")}</a>
      <a href="CREDIT.txt">{tr("Data sources", "Zdroje dat")}</a>
      <a href="tryout/OBSERVER.html#{code}">{tr("Observer worksheet", "Formulář pro pozorovatele")}</a>
      <a href="tryout/{PARTICIPANT}.zip" download>{tr("Participant ZIP", "ZIP pro dobrovolníka")}</a>
    </div>
  </section>
</main>
<footer class="wrap"><p>{tr("Save a private project before closing Studio. Choose a summary to share only the results.",
                         "Před zavřením Studia si ulož soukromý projekt. Pro sdílení samotných výsledků vyber souhrn.")}</p></footer>
</body></html>
""".encode("utf-8")
