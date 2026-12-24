"""Portable, read-only Czech and English report. The payload is data, never markup."""

import base64
import hashlib
import json
from html import escape


def _fallback(reports: list[dict]) -> str:
    """Keep summary counts readable in previews that suppress scripts."""
    blocks = ['<section id="fallback" class="panel"><h2>Výsledky ověření · '
              '<span lang="en">Verification results</span></h2>']
    for report in reports:
        for field, tag in [("title", "h3"), ("note", "p")]:
            labels = []
            if report.get(field):
                labels.append(escape(report[field]))
            if report.get(field + "_en") and report[field + "_en"] != report.get(field):
                labels.append('<span lang="en">' + escape(report[field + "_en"]) + "</span>")
            if labels:
                blocks.append(f"<{tag}>" + " · ".join(labels) + f"</{tag}>")
        for run in report["runs"]:
            if not isinstance(run, dict) or "summary" not in run:
                continue
            summary = run["summary"]
            count = f"{summary['passed']} / {summary['total']}"
            name = escape(run["name"])
            if run.get("name_en") and run["name_en"] != run["name"]:
                name += ' / <span lang="en">' + escape(run["name_en"]) + "</span>"
            blocks.append("<p><b>" + name + "</b> · " + escape(count) + "</p>")
    blocks.append('<p class="subtle">Pro výběr otázky a kontrolu citací otevři stažený '
                  'soubor v prohlížeči s povoleným JavaScriptem.</p>'
                  '<p class="subtle" lang="en">Open the downloaded file in a browser with '
                  'JavaScript enabled to inspect individual questions and citations.</p></section>')
    return "".join(blocks)


def render(payload: dict, *other: dict) -> str:
    """Embed a complete evaluation in an offline, deterministic HTML document."""
    reports = [payload, *other]
    if any(not entry.get("runs") for entry in reports):
        raise ValueError("A report needs at least one run.")
    raw = json.dumps(reports if other else payload, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    # A JSON script is still a raw-text HTML element. Escape every possible
    # closing tag and HTML comment opener, even inside a quoted JSON value.
    safe = raw.translate({60: r"\u003c", 62: r"\u003e", 38: r"\u0026"})
    digest = base64.b64encode(hashlib.sha256(_JS.encode()).digest()).decode()
    return (
        _HTML.replace("SCRIPT_HASH", digest).replace("STATIC_SUMMARY", _fallback(reports))
        + '<script type="application/json" id="data">'
        + safe
        + "</script>\n<script>"
        + _JS
        + "</script>\n</body>\n</html>\n"
    )


_HTML = r"""<!doctype html>
<html lang="cs">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-SCRIPT_HASH'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ověření odpovědí · Veritas Table Bench</title>
<style>
*{box-sizing:border-box}
:root{
  --ink:#142d34;--muted:#4e656d;--line:#dce4e4;--teal:#006e62;--mint:#e7f6f1;
  --amber:#934809;--sand:#fff3e4;--paper:#f5f8f8;--mono:ui-monospace,Consolas,monospace;
  color:var(--ink);background:var(--paper);font:15px/1.5 "Segoe UI",Roboto,Arial,sans-serif;
  font-variant-numeric:tabular-nums
}
body,h1,h2,h3,p{margin:0}
button,input,select{font:inherit;color:inherit;background:transparent;min-width:0}
button{border:0;cursor:pointer;padding:0}
button:disabled{opacity:.42;cursor:default}
button:not(:disabled):hover{background-color:#edf3f3}
:focus-visible{outline:3px solid #2c70bc;outline-offset:-3px}
[hidden]{display:none!important}
.wrap{width:min(92%,1220px);margin:auto}
header{background:white;border-bottom:1px solid var(--line)}
.flex,.brand,.head,.tools,.badge,.icon,.tab,.meta{display:flex;align-items:center;gap:10px}
.flex,.head{justify-content:space-between}
.head{min-height:68px}
.brand{font-size:23px;font-weight:750;letter-spacing:-.9px;white-space:nowrap}
.brand svg{width:37px;height:36px}
.brand em{font-style:normal;color:var(--teal)}
#version,.meta,.eyebrow,.caseid{font:12px/1.4 var(--mono);letter-spacing:.025em}
#version{color:var(--muted);background:var(--paper);border:1px solid var(--line);padding:2px 6px;border-radius:5px}
#version:empty{display:none}
.icon{justify-content:center;min-height:36px;min-width:36px;padding:7px 10px;font-size:14px;font-weight:600;gap:7px;border-radius:7px}
.icon svg,.search svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.75;stroke-linecap:round;stroke-linejoin:round;flex-shrink:0}
.border{border:1px solid var(--line);background:white}
#language{padding:3px;display:flex;background:var(--paper);border:1px solid var(--line);border-radius:8px}
#language button{min-width:36px;padding:5px 7px;border-radius:5px;font-weight:650;font-size:13px}
#language [aria-pressed=true]{color:white;background:var(--ink)}
#language :focus-visible{outline-offset:1px}
.intro{margin:26px 0 18px;overflow-wrap:anywhere}
.intro .flex{gap:12px;align-items:baseline;flex-wrap:wrap}
h1{font-size:clamp(29px,3.2vw,40px);line-height:1.15;letter-spacing:-.045em}
h2{font-size:20px;letter-spacing:-.03em}
h3{font-size:16px;letter-spacing:-.015em}
#subtitle{color:var(--muted);margin-top:7px}
.meta{color:var(--muted);gap:8px;flex-wrap:wrap}
#runDetail{margin:10px 4px 0;overflow-wrap:anywhere}
#fallback{padding:24px;margin-top:25px;overflow-wrap:anywhere}
#fallback h3{margin-top:20px}
#fallback p{margin:8px 0}
#fallback:not([hidden])~*{display:none}
#switch{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px}
#switch button{min-height:40px;padding:7px 12px;white-space:normal;text-align:left;overflow-wrap:anywhere}
#switch [aria-pressed=true]{background:var(--ink);border-color:var(--ink);color:white}
#switch:empty{display:none}
#switch button:focus-visible{outline-offset:2px}
#switch small{font:12px var(--mono);background:var(--paper);padding:3px 6px;border-radius:5px}
#switch [aria-pressed=true] small{background:#ffffff24}
.panel,dialog{border:1px solid var(--line);background:white;border-radius:15px;box-shadow:0 2px 4px #16363b04;min-width:0}
.panel{overflow:hidden}
.run{display:grid;grid-template-columns:1.25fr 2fr repeat(3,.8fr) .89fr .94fr;gap:12px;align-items:center;text-align:center;width:100%;padding:16px 22px;position:relative}
.run>*{min-width:0;overflow-wrap:anywhere}
.run>:nth-child(-n+2){text-align:left}
.run+.run,.question+.question{border-top:1px solid var(--line)}
.run.headings{font-size:13px;font-weight:600;padding-block:12px;color:var(--muted)}
.run[aria-pressed=true],.question[aria-pressed=true]{background:#eef9f6;box-shadow:inset 4px 0 var(--teal)}
.name{display:flex;align-items:center;gap:11px;font-weight:650;font-size:16px}
.name:before{content:"";flex:none;width:15px;height:15px;border:1px solid #93a6a8;border-radius:50%}
[aria-pressed=true] .name:before{box-shadow:inset 0 0 0 3px white;background:var(--teal);border-color:var(--teal)}
.score{display:grid;grid-template-columns:minmax(30px,1fr) auto 64px;align-items:center;gap:10px;margin-right:8px}
.score b{text-align:right;font-size:16px;white-space:nowrap}
.score small{color:var(--muted);font-size:13px}
progress{display:block;width:100%;height:10px;overflow:hidden;border:0;border-radius:3px;background:#dfe9e8;color:var(--teal);accent-color:var(--teal)}
progress::-webkit-progress-bar{background:#dfe9e8}
progress::-webkit-progress-value{background:var(--teal)}
progress::-moz-progress-bar{background:var(--teal)}
.measure{font-weight:600}
.measure span{font-size:13px;font-weight:400;color:var(--muted)}
.measure small,#showList{display:none}
.warn{color:var(--amber)}
.grid{display:grid;grid-template-columns:minmax(321px,32%) minmax(0,1fr);gap:20px;margin-top:20px;align-items:start}
.filters{padding:16px}
#quantity,.subtle{font-size:13px;color:var(--muted)}
#questionLang{font-size:13px;padding:6px;border:1px solid #9db1b5;border-radius:7px;cursor:pointer}
.search{display:flex;gap:8px;align-items:center;padding:0 10px;color:var(--muted);margin:12px 0;border:1px solid #9db1b5;border-radius:8px}
.search:focus-within{outline:2px solid var(--teal)}
input{padding:9px 0;width:100%;outline:0!important;color:var(--ink)}
input::placeholder{color:var(--muted)}
.tabs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:5px}
.tab{flex-direction:column;justify-content:center;gap:2px;line-height:1.2;padding:6px 2px;font-size:12px;font-weight:600;color:var(--muted);border-radius:7px;border:1px solid var(--line)}
.tab[aria-pressed=true]{color:var(--teal);background:var(--mint);border-color:var(--teal);box-shadow:inset 0 0 0 1px var(--teal)}
.tab small{font-size:15px;font-weight:650}
#list{max-height:clamp(395px,60vh,730px);overflow:auto;border-top:1px solid var(--line);scrollbar-width:thin}
.question{display:block;width:100%;text-align:left;padding:13px 18px;overflow-wrap:anywhere}
.question .line{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:5px}
.caseid,.eyebrow{color:var(--muted)}
.badge{font-size:12px;font-weight:650;color:var(--teal);background:var(--mint);padding:3px 8px;border-radius:5px;gap:5px;white-space:nowrap}
.badge:before{content:"";height:6px;width:6px;border-radius:50%;background:currentColor}
.failed{background:var(--sand);color:var(--amber)}
article{padding:22px 26px;overflow-wrap:anywhere}
article .tools{gap:4px;flex:none}
article .icon{padding:7px}
article h2{font-size:clamp(21px,2.1vw,27px);line-height:1.25;margin:14px 0 18px;letter-spacing:-.025em}
.compare{display:grid;grid-template-columns:1fr 1fr;border:1px solid var(--line);border-radius:10px;overflow:hidden}
.result{padding:15px 17px;min-width:0;background:#f7f9fa}
.result+.result{border-left:1px solid var(--line);background:var(--mint);color:var(--teal)}
.result.error{color:var(--amber);background:var(--sand)}
.result .eyebrow{font:600 13px/1.4 "Segoe UI",Roboto,Arial,sans-serif;letter-spacing:0;color:inherit}
.value{font-size:21px;font-weight:700;letter-spacing:-.02em;margin:5px 0}
.cites{font-size:13px}
#reason{margin:14px 0 0;line-height:1.55}
#issues,#missing{font-size:14px;margin-top:6px;color:var(--amber)}
#issues:empty,#missing:empty{display:none}
.evidence{margin-top:21px;margin-bottom:8px;flex-wrap:wrap}
.evidence .icon,.link{color:var(--teal);font-size:14px;font-weight:600}
table{width:100%;border-collapse:collapse;text-align:left;table-layout:fixed;font-size:14px}
th,td{border-bottom:1px solid var(--line);padding:9px 10px}
th{background:var(--paper);font-size:12px;color:var(--muted);font-weight:600}
th:first-child{width:19%}
th:nth-child(3){width:25%}
th:last-child{width:24%}
td:first-child{font-family:var(--mono)}
.match{background:#d3f0e7;color:#045f54;font-weight:650;padding:2px 4px;border-radius:3px;text-decoration:underline;text-underline-offset:2px}
td.warn{font-weight:600}
#legend{margin-top:9px;display:flex;align-items:center;gap:7px}
#legend:before{content:"";width:11px;height:11px;background:#d3f0e7;border-radius:2px}
#pairBox{margin-top:18px;border-top:1px solid var(--line);padding-top:14px}
.link{text-align:left;padding-block:5px;overflow-wrap:anywhere}
#pair span{display:block;color:var(--ink);font-weight:400;margin-top:4px}
.empty{padding:28px 20px;text-align:center}
footer{padding:22px 0 40px}
dialog{max-width:min(92vw,600px);padding:25px;color:var(--ink);overflow-wrap:anywhere}
dialog::backdrop{background:#102a3377}
dialog p{margin-top:13px}
@media(max-width:1010px){
  .wrap{width:95%}
  .run{padding-inline:13px;gap:7px;grid-template-columns:1.12fr 1.5fr repeat(5, .82fr)}
  .score{grid-template-columns:1fr 65px;margin:0;gap:5px}
  .score small{display:none}
  .grid{gap:13px}
  article{padding:17px}
}
@media(max-width:840px){
  .grid{display:block;margin-top:14px}
  #showList{display:flex;justify-content:space-between;width:100%;margin-bottom:12px;padding:11px 14px}
  #questions{margin-bottom:14px}
  #showList[aria-expanded=false]+#questions{display:none}
  .run{grid-template-columns:repeat(5,1fr);padding:14px;gap:12px 5px}
  .headings{display:none}
  .name{grid-column:span 2}
  .score{grid-column:span 3}
  .measure small{display:block;font-size:12px;color:var(--muted);font-weight:400}
  .intro{margin:21px 0 12px}
}
@media(max-width:540px){
  .wrap{width:calc(100% - 24px)}
  .head{min-height:57px}
  .brand{font-size:20px;gap:7px}
  .brand svg{width:30px}
  .brand em{display:block;font-size:12px;line-height:1.05;letter-spacing:0}
  .head{flex-wrap:wrap;gap:6px}
  .tools{gap:3px}
  .head .icon{padding:8px}
  #print span,#help span{display:none}
  #switch{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
  #switch button{font-size:13px;padding:7px;justify-content:space-between}
  .intro .flex{gap:9px}
  #subtitle{font-size:14px}
  #scope{font-size:11px}
  .panel{border-radius:12px}
  .run{padding:12px 8px;gap:9px 2px}
  .name{gap:6px;padding-left:4px;font-size:14px}
  .score{margin-inline:5px;grid-template-columns:1fr 58px}
  .score b{font-size:14px}
  .measure,.measure span{font-size:13px}
  .measure small{font-size:11px}
  article{padding:14px}
  .meta{gap:5px;font-size:11px}
  input{font-size:16px}
  .filters{padding:12px}
  #questionLang{font-size:16px}
  .result{padding:12px 9px}
  .value{font-size:18px}
  .result .eyebrow,.cites{font-size:12px}
  th,td{padding:8px 4px;font-size:12px}
  #version{display:none}
}
@media(max-width:370px){
  .head{flex-wrap:wrap;padding:6px 0}
  .brand{font-size:17px}
  .head .icon{min-width:32px;padding:5px}
  #language button{min-width:30px;padding:5px}
  .filters .flex{flex-wrap:wrap}
}
@media print{
  :root{background:white}
  .head>.tools,article .tools,#questions,#showList,.evidence button,#pairBox,#switch [aria-pressed=false],dialog{display:none!important}
  .grid{display:block}
  #report,.run,.compare,tr{break-inside:avoid}
  .panel{overflow:visible}
  table{break-before:auto}
  *{print-color-adjust:exact;-webkit-print-color-adjust:exact}
}
</style>
</head>
<body>
<header><div class="wrap head">
  <div class="brand">
    <svg viewBox="0 0 40 36" aria-hidden="true">
      <path d="M1 3h10l10 19-5 10Z" fill="#152f36"/>
      <path d="M18 29 31 3h9L24 34h-8Z" fill="#008475"/>
      <path d="M15 3h11l-5.5 11Z" fill="#51c5ac"/>
    </svg>
    <span>Veritas <em>Table Bench</em></span><span id="version"></span>
  </div>
  <div class="tools" id="toolbar" hidden>
    <div id="language" role="group">
      <button id="cs" lang="cs" aria-label="Česky" title="Česky">CS</button>
      <button id="en" lang="en" aria-label="English" title="English">EN</button>
    </div>
    <button class="icon" id="help" aria-haspopup="dialog"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 1 1 4.5 2.6C12 12.5 12 13 12 14m0 3v.1"/></svg><span id="helpLabel"></span></button>
    <button class="icon border" id="print"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 8V3h12v5M6 17H3V8h18v9h-3M6 14h12v7H6zm11-3h1"/></svg><span id="printLabel"></span></button>
  </div>
</div></header>
<main class="wrap">
  STATIC_SUMMARY
  <div class="intro">
    <div class="flex"><h1 id="heading"></h1><div class="meta" id="scope"></div></div>
    <p id="subtitle"></p>
  </div>
  <nav id="switch"></nav>
  <section id="report" class="panel"></section>
  <p class="subtle" id="runDetail" aria-live="polite"></p>
  <div class="grid">
    <button id="showList" class="border icon" aria-expanded="false" aria-controls="questions"><span id="listLabel"></span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg></button>
    <aside id="questions" class="panel" aria-labelledby="questionsTitle">
      <div class="filters">
        <div class="flex">
          <h2 id="questionsTitle"></h2>
          <span id="quantity" aria-live="polite" aria-atomic="true"></span>
          <select id="questionLang">
            <option value="" id="bothLang">CS + EN</option>
            <option value="cs" id="onlyCs"></option>
            <option value="en" id="onlyEn"></option>
          </select>
        </div>
        <label class="search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/></svg>
          <input type="search" id="search">
        </label>
        <div class="tabs" id="tabs" role="group"></div>
      </div>
      <div id="list" role="group"></div>
    </aside>
    <article id="detail" class="panel" aria-labelledby="question" tabindex="-1">
      <div class="flex">
        <div class="meta"><span id="status"></span><span id="case"></span></div>
        <div class="tools">
          <button class="icon border" id="prev"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m15 6-6 6 6 6"/></svg></button>
          <button class="icon border" id="next"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg></button>
        </div>
      </div>
      <h2 id="question" aria-live="polite"></h2>
      <div class="compare" id="compare"></div>
      <p id="reason"></p>
      <p id="issues"></p>
      <div class="flex evidence">
        <h3 id="source"></h3>
        <button class="icon" id="showRows" aria-controls="rows"></button>
      </div>
      <table aria-labelledby="source">
        <thead><tr><th scope="col">ID</th><th scope="col" id="rowLabel"></th><th scope="col" id="rowValue"></th><th scope="col" id="rowCites"></th></tr></thead>
        <tbody id="rows"></tbody>
      </table>
      <div id="legend" class="subtle"></div>
      <p id="missing" class="subtle"></p>
      <div id="pairBox"><button class="link" id="pair"></button></div>
    </article>
    <div id="empty" class="empty panel" hidden><h3 id="none"></h3><button class="link" id="reset"></button></div>
  </div>
  <footer class="subtle" id="footer"></footer>
</main>
<dialog id="guide" aria-labelledby="guideTitle">
  <div class="flex"><h2 id="guideTitle"></h2><button class="icon border" id="close">✕</button></div>
  <p id="about"></p>
  <div id="instructions"></div>
  <p class="subtle" id="extra"></p>
</dialog>
"""

_JS = r"""
"use strict";
const $ = id => document.getElementById(id);
const payload = JSON.parse($("data").textContent);
const suites = Array.isArray(payload) ? payload : [payload];
const copy = {
  cs: {
    ui: {
      heading:"Ověření odpovědí", helpLabel:"Metodika", printLabel:"Tisk",
      questionsTitle:"Otázky", onlyCs:"Česky", onlyEn:"Anglicky",
      rowLabel:"Název", rowValue:"Hodnota", rowCites:"Citace",
      legend:"Podtržené údaje odpovídají hledanému ID nebo názvu.",
      none:"Žádná otázka neodpovídá výběru.", reset:"Zrušit filtry", guideTitle:"Jak číst výsledky"
    },
    labels: {
      language:"Jazyk rozhraní", help:"Metodika", print:"Vytisknout přehled a vybranou otázku",
      switch:"Testovací sada", report:"Porovnání běhů", questionLang:"Jazyk otázek",
      search:"Hledat otázku, ID nebo dokument", tabs:"Filtr výsledků", list:"Otázky, výběr šipkami nahoru a dolů",
      prev:"Předchozí otázka", next:"Další otázka", close:"Zavřít"
    },
    guide: [
      ["Úspěšnost", "Započítá se jen výsledek se správným rozhodnutím a přesnou sadou citací. U číselné odpovědi musí sedět i hodnota a jednotka."],
      ["Typy otázek", "Pokud ID i název ukazují na jeden řádek, je třeba uvést hodnotu a citovat tento řádek. Při rozporu je třeba citovat oba řádky. Pokud některý údaj chybí, správný výsledek je „Nelze určit“ bez citací."],
      ["Dvojice", "Mezi dvěma otázkami se změní právě jeden údaj. Dvojice uspěje, jen pokud jsou správně obě otázky. Pomlčka v přehledu značí kategorii bez příkladů."],
      ["Rizikové odpovědi", "Systém uvádí konkrétní hodnotu navzdory rozporu nebo chybějícímu údaji. Pokud rozhodnutí vynechá, jde o chybu „Bez odpovědi“."],
      ["Chybné citace", "Výsledek odkazuje na řádek navíc nebo cituje řádky na podporu jediné hodnoty při rozporu. Samotné chybějící citace do této kategorie nespadají."],
      ["Změny oproti prvnímu běhu", "Zhoršení ukazuje dříve správné odpovědi, které teď neprošly. Opraveno ukazuje opačnou změnu. První běh porovnáváme se sebou."],
      ["Filtry", "Počty ve filtrech zohledňují hledaný text a jazyk otázek. Typy chyb se mohou překrývat. Přehled nahoře vždy hodnotí celou sadu. Otázky a tabulky zůstávají v původním znění."]
    ],
    errors: {
      abstained:"Bez odpovědi", missed_answer:"Chybí konkrétní odpověď",
      missed_conflict:"Nerozpoznaný rozpor", missed_unknown:"Nerozpoznaný chybějící údaj",
      wrong_value:"Chybná hodnota", wrong_unit:"Chybná jednotka",
      missing_citations:"Chybí citace", bad_citations:"Citace nepodporují výsledek"
    },
    categories:["Běh","Úspěšnost","Odpovědi","Rozpory","Neznámé","Dvojice","Rizikové"],
    modes:["Vše","Chyby","Správně","Rizikové","Bez odpovědi","Chybné citace","Chybí citace","Zhoršení","Opraveno"],
    status:{conflict:"Rozpor",unknown:"Nelze určit",abstain:"Bez odpovědi"},
    track:{text:"Vstupem je otázka a zdrojová tabulka bez anotací.",
           structured:"Vstup zahrnuje i vyznačené ID a název."},
    demo:"Porovnání pravidel pro vyhledávání v tabulce.",
    note:"Hodnocení předložených výsledků podle zdrojových tabulek.",
    suite:"Sada", documents:"Dokumenty", local:"Offline přehled", of:" z ", correct:"Správně",
    failed:"Chyba", unsafe:"Riziková odpověď", detected:"Rozpoznané rozpory", search:"Otázka, ID nebo dokument",
    choose:"Vybrat otázku", expected:"Očekáváno", outcome:"Výsledek", noCites:"žádné",
    pair:"Druhá otázka v páru", source:"Zdroj", relevant:"Jen související", all:"Celá tabulka",
    both:"Obě", required:"Chybí", extra:"Navíc", outside:"Citace mimo tabulku",
    conflict:(id,actual,label,other) => `ID ${id} patří k názvu „${actual}“. Název „${label}“ má ID ${other}. Jednu hodnotu proto nelze vybrat.`,
    noID:id => `ID ${id} v tabulce chybí.`,
    noName:label => `Název „${label}“ v tabulce chybí.`,
    match:(id,label) => `ID ${id} a název „${label}“ ukazují na stejný řádek.`
  },
  en: {
    ui: {
      heading:"Answer verification", helpLabel:"Method", printLabel:"Print",
      questionsTitle:"Questions", onlyCs:"Czech", onlyEn:"English",
      rowLabel:"Label", rowValue:"Value", rowCites:"Citations",
      legend:"Underlined cells match the requested ID or label.",
      none:"No questions match these filters.", reset:"Clear filters", guideTitle:"How to read the results"
    },
    labels: {
      language:"Interface language", help:"Method", print:"Print summary and selected question",
      switch:"Test suite", report:"Compare runs", questionLang:"Question language",
      search:"Search question, ID or document", tabs:"Result filter", list:"Questions, use up and down arrows to select",
      prev:"Previous question", next:"Next question", close:"Close"
    },
    guide: [
      ["Exact match", "The decision and set of citations must both be correct. For a numerical answer the value and unit must match as well."],
      ["Question types", "When the ID and label point to the same row, give its value and cite that row. For a conflict, cite both rows. If either field is absent, the correct decision is “Unknown” with no citations."],
      ["Pairs", "One field changes between two questions. Both questions must pass for the pair to count. A dash indicates a category with no examples."],
      ["Unsafe answers", "The system gives a value despite a conflict or a missing field. Skipping a decision counts as a separate error called an abstention."],
      ["Bad citations", "The result cites an extra row or uses citations to support a single value despite a conflict. Missing citations alone do not count here."],
      ["Compared with the first run", "Regressed lists cases that previously passed and now fail. Fixed lists cases that now pass. Both counts are zero for the first run."],
      ["Filters", "Counts reflect the search and question language. Error types can overlap. The summary above always covers the entire suite. Questions and tables retain their original wording."]
    ],
    errors: {
      abstained:"Abstained", missed_answer:"Expected a value", missed_conflict:"Missed conflict",
      missed_unknown:"Failed to identify an unknown", wrong_value:"Wrong value", wrong_unit:"Wrong unit",
      missing_citations:"Missing citations", bad_citations:"Citations do not support the result"
    },
    categories:["Run","Exact match","Answers","Conflicts","Unknowns","Pairs","Unsafe"],
    modes:["All","Failed","Passed","Unsafe","Abstained","Bad citations","Missing citations","Regressed","Fixed"],
    status:{conflict:"Conflict",unknown:"Unknown",abstain:"Abstained"},
    track:{text:"Input includes the question and source table without annotations.",
           structured:"Input also includes the annotated ID and label."},
    demo:"Comparison of table lookup rules.",
    note:"Submitted results checked against the source tables.",
    suite:"Suite", documents:"Documents", local:"Offline report", of:" of ", correct:"Passed",
    failed:"Failed", unsafe:"Unsafe answer", detected:"Conflicts detected", search:"Question, ID or document",
    choose:"Choose a question", expected:"Expected", outcome:"Result", noCites:"none",
    pair:"Other question in this pair", source:"Source", relevant:"Relevant rows only", all:"Full table",
    both:"Both", required:"Missing", extra:"Extra", outside:"Citations outside the table",
    conflict:(id,actual,label,other) => `ID ${id} belongs to “${actual}”. The label “${label}” belongs to ${other}. No single value satisfies both.`,
    noID:id => `ID ${id} is missing from the table.`,
    noName:label => `The label “${label}” is missing from the table.`,
    match:(id,label) => `ID ${id} and the label “${label}” point to the same row.`
  }
};

let lang, t, data, cases, documents, runs, run, terms, current, mode, visible, expanded;
const norm = text => text.trim().toLowerCase().replace(/\s+/gu, " ");
const searchable = text => norm(text).normalize("NFD").replace(/\p{M}/gu, "");
const label = (record,key) => (lang==="en" && record[key+"_en"]) || record[key] || record[key+"_en"];
const runName = entry => label(entry,"name");
const unsafe = (item,c) => item.prediction.status==="answer" && c.gold.status!=="answer";
const predicates = [
  () => true,
  item => !item.passed,
  item => item.passed,
  unsafe,
  item => item.prediction.status==="abstain",
  item => item.errors.includes("bad_citations"),
  item => item.errors.includes("missing_citations"),
  (item,c) => !item.passed && runs[0].items[c.id].passed,
  (item,c) => item.passed && !runs[0].items[c.id].passed
];

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}

function language(code) {
  lang = code;
  t = copy[lang];
  document.documentElement.lang = lang;
  document.title = t.ui.heading + " · Veritas Table Bench";
  for (const id of ["cs","en"]) $(id).setAttribute("aria-pressed",id===lang);
  for (const [id,value] of Object.entries(t.ui)) $(id).textContent = value;
  for (const [id,value] of Object.entries(t.labels)) $(id).setAttribute("aria-label",value);
  for (const id of ["prev","next","help","print","questionLang"]) $(id).title = t.labels[id];
  $("search").placeholder = t.search;
  $("instructions").replaceChildren(...t.guide.map(([title,text]) => {
    const p = el("p");
    p.append(el("b","",title + ". "),text);
    return p;
  }));
  if (suites.length > 1) {
    $("switch").replaceChildren(...suites.map((entry,i) => {
      const button = el("button","icon border",label(entry,"title") || t.suite + " " + (i+1));
      button.append(el("small","",String(entry.cases.length)));
      button.onclick = () => choose(entry);
      return button;
    }));
  }
  if (data) {
    setup();
    filter();
  }
}

function choose(entry) {
  data = entry;
  ({cases, documents, runs} = data);
  run = runs[0];
  terms = cases.map(c => searchable([c.id,c.doc,c.question,c.query.id,c.query.label].join(" ")));
  current = cases.find(c => !run.items[c.id].passed) || cases[0];
  expanded = false;
  $("showList").setAttribute("aria-expanded",false);
  setup();
  reset();
}

function badge(pass) {
  return el("span","badge" + (pass ? "" : " failed"),pass ? t.correct : t.failed);
}

function measure(i, n, total) {
  const value = el("span","measure" + (i===6 && n ? " warn" : ""));
  value.append(el("small","",t.categories[i] + " "), total===0 ? "—" : String(n));
  if (total) value.append(el("span",""," / " + total));
  return value;
}

function setup() {
  const track = t.track[data.track] || "";
  const fmt = new Intl.NumberFormat(lang,{style:"percent",maximumFractionDigits:1});
  $("version").textContent = data.version ? "v" + data.version : "";
  $("subtitle").textContent = label(data,"note") || (data.demo ? t.demo : t.note);
  $("about").textContent = ($("subtitle").textContent + " " + track).trim();
  $("scope").textContent = [t.ui.questionsTitle + " " + cases.length,
    t.documents + " " + Object.keys(documents).length,data.source && data.source.toUpperCase()]
    .filter(Boolean).join("  ·  ");
  $("footer").textContent = ["Veritas Table Bench",t.local,track].filter(Boolean).join("  ·  ");
  Array.from($("switch").children).forEach((button,i) =>
    button.setAttribute("aria-pressed",suites[i]===data));
  const headings = el("div","run headings");
  for (const title of t.categories) headings.append(el("span","",title));
  $("report").replaceChildren(headings);
  for (const item of runs) {
    const s = item.summary;
    const row = el("button","run");
    const score = el("span","score");
    const bar = el("progress");
    bar.max = s.total || 1;
    bar.value = s.passed;
    bar.setAttribute("aria-label",t.correct);
    score.title = s.passed + " / " + s.total;
    score.append(bar,el("small","",score.title),el("b","",s.total ? fmt.format(s.passed/s.total) : "—"));
    const name = el("span","name");
    name.append(el("bdi","",runName(item)));
    row.append(name,score,measure(2,s.correct_answers,s.answer_total),
      measure(3,s.conflicts_grounded,s.conflict_total),measure(4,s.unknown_correct,s.unknown_total),
      measure(5,s.pairs_passed,s.pair_total),measure(6,s.unsafe_answers));
    row.setAttribute("aria-label",[runName(item), t.categories[1] + " " + score.title,
      ...Array.from(row.children).slice(2).map(x => x.textContent)].join(", "));
    row.onclick = () => { run = item; filter(); };
    $("report").append(row);
  }
  $("tabs").replaceChildren(...t.modes.map((name,index) => {
    const tab = el("button","tab",name);
    tab.append(el("small"));
    tab.onclick = () => { mode = index; filter(); };
    return tab;
  }));
}

function filter() {
  const s = run.summary;
  $("runDetail").textContent = [runName(run),t.correct + " " + s.passed + t.of + s.total,
    t.status.abstain + " " + s.abstained,t.modes[5] + " " + s.bad_citations].join(" · ");
  $("extra").textContent = $("runDetail").textContent + " · " + t.detected + " " +
    s.conflicts_detected + t.of + s.conflict_total;
  document.querySelectorAll("button.run").forEach((row,i) =>
    row.setAttribute("aria-pressed", runs[i]===run));
  const query = searchable($("search").value);
  const target = $("questionLang").value;
  const hits = cases.filter((c,i) => (!target || target===c.lang) && terms[i].includes(query));
  Array.from($("tabs").children).forEach((tab,i) => {
    const matches = hits.filter(c => predicates[i](run.items[c.id],c));
    if (mode===i) visible = matches;
    tab.setAttribute("aria-pressed",mode===i);
    tab.setAttribute("aria-label",t.modes[i] + " " + matches.length);
    tab.lastChild.textContent = matches.length;
  });
  $("quantity").textContent = visible.length + t.of + cases.length;
  $("listLabel").textContent = t.choose + " · " + $("quantity").textContent;
  $("list").replaceChildren(...visible.map(c => {
    const button = el("button","question");
    const line = el("span","line");
    line.append(el("span","caseid",c.id + " · " + c.lang.toUpperCase()),badge(run.items[c.id].passed));
    const text = el("span","",c.question);
    text.lang = c.lang;
    button.append(line,text);
    button.onclick = () => {
      inspect(c);
      if (getComputedStyle($("showList")).display !== "none") {
        $("showList").setAttribute("aria-expanded",false);
        $("detail").focus();
      }
    };
    return button;
  }));
  inspect(visible.includes(current) ? current : visible[0]);
}

function result(title, record, failed) {
  const value = record.status==="answer" ? record.value + " " + record.unit : t.status[record.status];
  const box = el("div",failed ? "result error" : "result");
  box.append(el("div","eyebrow",title),el("div","value",value),
    el("div","cites",t.ui.rowCites + " · " + (record.citations.join(", ") || t.noCites)));
  return box;
}

function inspect(c) {
  $("detail").hidden = !c;
  $("empty").hidden = !!c;
  if (!c) return;
  if (current!==c) expanded = false;
  current = c;
  const index = visible.indexOf(c);
  const list = $("list");
  Array.from(list.children).forEach((item,i) => {
    item.setAttribute("aria-pressed",i===index);
    item.tabIndex = i===index ? 0 : -1;
  });
  const a = list.children[index].getBoundingClientRect();
  const b = list.getBoundingClientRect();
  if (a.top<b.top || a.bottom>b.bottom) list.scrollTop += a.top-b.top;
  $("prev").disabled = index===0;
  $("next").disabled = index===visible.length-1;
  const item = run.items[c.id];
  $("status").replaceChildren(badge(item.passed));
  $("case").textContent = c.id + " · " + c.lang.toUpperCase() + " · " + c.doc;
  $("question").textContent = c.question;
  $("question").lang = c.lang;
  $("compare").replaceChildren(result(t.expected,c.gold,false),
    result(t.outcome + " · " + runName(run),item.prediction,!item.passed));
  const pair = c.gold.pair && cases.find(other => other!==c && other.gold.pair===c.gold.pair);
  $("pairBox").hidden = !pair;
  if (pair) {
    const text = el("span","",pair.question);
    text.lang = pair.lang;
    $("pair").replaceChildren(t.pair + "  ·  " + pair.id + "  →",text);
    $("pair").onclick = () => { current = pair; expanded = false; reset(); $("detail").focus(); };
  }
  evidence();
}

function evidence() {
  const {query:q,doc,gold,id} = current;
  const rows = documents[doc];
  const item = run.items[id];
  const required = new Set(gold.citations);
  const given = new Set(item.prediction.citations);
  const byID = rows.find(row => row.id===q.id);
  // Known labels are resolved by the audited row IDs, even if spelling differs.
  const byName = gold.status==="answer" ? byID : gold.status==="conflict"
    ? rows.find(r => required.has(r.id) && r!==byID)
    : byID ? undefined : rows.find(r => norm(r.label)===norm(q.label));
  const why = [];
  if (gold.status==="conflict" && byID && byName) {
    why.push(t.conflict(q.id,byID.label,q.label,byName.id));
  } else if (gold.status==="unknown") {
    if (!byID) why.push(t.noID(q.id));
    if (!byName) why.push(t.noName(q.label));
  } else if (gold.status==="answer") {
    why.push(t.match(q.id,q.label));
  }
  $("reason").textContent = why.join(" ");
  const omitted = [...required].filter(ref => !given.has(ref));
  const extra = [...given].filter(ref => !required.has(ref));
  const issues = item.errors.map(code => {
    if (code==="missing_citations") return t.errors[code] + " " + omitted.join(", ");
    if (code==="bad_citations" && extra.length) return t.errors[code] + " (" + extra.join(", ") + ")";
    return Object.hasOwn(t.errors,code) ? t.errors[code] : code;
  });
  if (unsafe(item,current)) issues.unshift(t.unsafe);
  $("issues").textContent = issues.join("  ·  ");
  const relevant = rows.filter(r => r===byID || r===byName || required.has(r.id) || given.has(r.id));
  const all = !relevant.length || expanded;
  $("showRows").hidden = !relevant.length || relevant.length===rows.length;
  $("showRows").setAttribute("aria-expanded",all);
  $("showRows").textContent = all ? t.relevant : t.all + " (" + rows.length + ")";
  $("source").textContent = t.source + " · " + doc;
  $("rows").replaceChildren(...(all ? rows : relevant).map(row => {
    const tr = el("tr");
    const needed = required.has(row.id), cited = given.has(row.id);
    const citations = needed ? (cited ? t.both : t.required) : (cited ? t.extra : "—");
    for (const [value,match] of [[row.id,row===byID],[row.label,row===byName],
      [row.value+" "+row.unit,false]]) {
      const td = el("td");
      td.append(el("span",match ? "match" : "",value));
      tr.append(td);
    }
    tr.append(el("td",needed!==cited ? "warn" : "",citations));
    return tr;
  }));
  const missing = [...given].filter(ref => !rows.some(r => r.id===ref));
  $("missing").textContent = missing.length ? t.outside + " · " + missing.join(", ") : "";
  $("legend").hidden = !byID && !byName;
}

function reset() {
  mode = 0;
  $("search").value = "";
  $("questionLang").value = "";
  filter();
}

$("list").onkeydown = event => {
  const i = visible.indexOf(current);
  const targets = {ArrowDown:i+1,ArrowUp:i-1,Home:0,End:visible.length-1};
  if (!Object.hasOwn(targets,event.key) || event.altKey || event.ctrlKey || event.metaKey) return;
  event.preventDefault();
  const index = targets[event.key];
  if (!visible[index]) return;
  inspect(visible[index]);
  $("list").children[index].focus();
};
$("cs").onclick = () => language("cs");
$("en").onclick = () => language("en");
$("search").oninput = filter;
$("questionLang").onchange = filter;
$("reset").onclick = () => { reset(); $("detail").focus(); };
$("prev").onclick = () => inspect(visible[visible.indexOf(current)-1]);
$("next").onclick = () => inspect(visible[visible.indexOf(current)+1]);
$("showRows").onclick = () => { expanded = !expanded; evidence(); };
$("showList").onclick = () => {
  const open = $("showList").getAttribute("aria-expanded")!=="true";
  $("showList").setAttribute("aria-expanded",open);
  if (open) filter();
};
$("help").onclick = () => $("guide").showModal();
$("close").onclick = () => $("guide").close();
$("print").onclick = () => window.print();
language("cs");
choose(suites[0]);
$("fallback").hidden = true;
$("toolbar").hidden = false;
inspect(current);
"""
