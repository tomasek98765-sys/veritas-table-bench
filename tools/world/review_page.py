"""Printable, script-free comparison copy for independent translation review."""
from __future__ import annotations

from html import escape

from veritas.world import LANGUAGES
from veritas.world.robust import ALTERNATE
from veritas.world.catalog import CATALOG, instructions, question
from .review_fields import inventory, revision
from .page import _isolate, _policy, tutorial

CSS = """
*{box-sizing:border-box;min-width:0}
body{max-width:76rem;margin:auto;background:#f4f7f5;color:#102f36;font:1rem/1.6 system-ui,sans-serif;
padding:clamp(.83rem,3vw,2rem);overflow-wrap:anywhere}
h1,h2,h3,p{margin:0 0 .75rem}h1{font-size:clamp(1.7rem,4vw,2.7rem);line-height:1.16;letter-spacing:-.03em}
h2{font-size:1.45rem}h3{font-size:1.05rem}
a{color:#006451;text-underline-offset:.2rem;font-weight:660}
nav{display:flex;flex-wrap:wrap;gap:.45rem;margin:1.1rem 0}
nav a,.label{background:#e0f2e9;border-radius:.6rem;padding:.38rem .74rem}
.label{display:inline-block;font-size:.88rem;color:#005547;font-weight:660}
header{margin-bottom:2rem}section{margin:1rem 0 2rem;border:1px solid #d5e0dc;border-radius:1rem;
padding:clamp(.78rem,2.6vw,1.5rem);background:white;scroll-margin-block-start:1rem}
section:target{border-color:#006451}
code{font:500 .84rem/1.4 ui-monospace,monospace;color:#415c64;direction:ltr}
details{border-top:1px solid #d5e0dc;margin-top:.85rem}
summary{cursor:pointer;padding:.64rem 0;font-weight:660;color:#006451}
.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.3rem}
.text{white-space:pre-wrap;unicode-bidi:isolate}
.text[dir=rtl]{line-height:1.95}
.text bdi{display:inline-block}
.entry{border-top:1px solid #e3ebe8;padding:.5rem 0;break-inside:avoid}
.entry code{display:block;margin-bottom:.3rem}
.intro{color:#496269;max-width:68ch}
a:focus-visible,summary:focus-visible{outline:3px solid #a34a00;outline-offset:3px}
@media(max-width:42rem){.pair{grid-template-columns:1fr;gap:.4rem}.pair>:last-child{border-inline-start:3px solid #b6dacf;padding-inline-start:.6rem}}
@media print{body{background:white;padding:0}section{page-break-before:always;border:none;padding:0}nav,.top{display:none}}
"""


def entry(name: str, a: str, code: str, b: str, base: str) -> str:
    def cell(lang, text):
        meta = CATALOG[lang]
        return (f'<div class="text" lang="{meta["tag"]}" dir="{meta["dir"]}">'
                + _isolate(text) + "</div>")
    return (f'<div class="entry"><code>{escape(name)}</code><div class="pair">'
            + cell(base, a) + cell(code, b) + '</div></div>')


def review() -> bytes:
    fields = inventory()
    exercise = tutorial()
    policy = "; ".join(("default-src 'none'", "base-uri 'none'", "form-action 'none'",
                        "connect-src 'none'", _policy("style", CSS)))
    top = f"""<!doctype html>
<html lang="cs">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{policy}">
<title>Veritas · Kontrola překladů / Translation review</title>
<style>{CSS}</style>
</head>
<body>
<header id="top">
<p class="label">Veritas Table Bench · 14 jazyků / 14 languages</p>
<h1>Kontrola překladů</h1>
<p class="intro">Porovnej význam každé otázky s předlohou. Názvy a ID musí označovat stejné řádky.
Zkontroluj, zda pokyny rozlišují rozpor, chybějící údaj a zdržení se odpovědi.
Nejprve posuď otázky bez řešení. Vysvětlení a popisky otevři až poté.</p>
<details lang="en" open><summary>Independent language review</summary>
<p>Check the meaning of each question before opening the explanations. Pay attention to
negation, case sensitivity, full labels, missing information and the difference between conflict
and abstention. Confirm that the four status codes, the five answer fields and the row IDs are unchanged.
Check word order, punctuation and text direction in context. Record each issue with the language code,
revision hash, field name, proposed wording and reason. A matching checksum does not certify a translation.</p>
<p>The review is pending. No ratings are collected or transmitted. The first column is the reference.
On narrow screens the translation follows each reference. Expand the sections you want to print.</p></details>
<nav>"""
    parts = [top]
    for code in LANGUAGES:
        lang = CATALOG[code]
        parts.append(f'<a href="#{code}" lang="{lang["tag"]}" dir="{lang["dir"]}">{escape(lang["name"])}</a>')
    parts.append("</nav></header><main>")
    for code, lang in CATALOG.items():
        base = "cs" if code == "en" else "en"
        ref = CATALOG[base]
        titles = [f'<bdi lang="{m["tag"]}" dir="{m["dir"]}">{escape(m["name"])}</bdi>' for m in (ref, lang)]
        parts.append(f'<section id="{code}"><h2>' + " → ".join(titles) + "</h2>")
        note = fields[code]["interface"]["note"]
        parts.append(f'<p class="label" lang="{lang["tag"]}" dir="{lang["dir"]}">{escape(note)}</p>')
        fingerprint = revision(code, fields[code])
        parts.append(f'<p><code>{code} · SHA-256 · {fingerprint}</code></p>')
        for i, lesson in enumerate(exercise["lessons"], 1):
            q = lesson["query"]
            parts.append(entry(f"question.{i}", question(base, q), code, question(code, q), base))
            parts.append(entry(f"alternate.{i}", ALTERNATE[base].format(**q), code, ALTERNATE[code].format(**q), base))
        for track in ("text", "structured"):
            parts.append(f'<details><summary>Pokyny / Instructions · {track}</summary>')
            parts.append(entry(track, instructions(base, track), code, instructions(code, track), base))
            parts.append("</details>")
        parts.append('<details><summary>Vysvětlení / Explanations</summary>')
        for i, explanation in enumerate(lang["explain"]):
            parts.append(entry(f"explain.{i + 1}", ref["explain"][i], code, explanation, base))
        parts.append("</details>")
        for key, label in (("interface", "Rozhraní / Interface"), ("replay", "Záznamy / Recorded replies"),
                           ("guide", "Test vlastní AI / Test your AI"), ("web", "Webové demo / Hosted demo")):
            group = fields[code][key]
            parts.append(f'<details><summary>{label} · {len(group)}</summary>')
            for k, s in group.items():
                parts.append(entry(key + "." + k, fields[base][key][k], code, s, base))
            parts.append("</details>")
        parts.append('<p class="top"><a href="#top">Nahoru / Back to top</a></p></section>')
    parts.append("</main></body></html>\n")
    return "\n".join(parts).encode()
