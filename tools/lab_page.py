"""Static, private overview. Keep prompts, submitted text and table values in the detailed audit."""

from html import escape

CSS = """
*{box-sizing:border-box}html{font:100%/1.53 system-ui,sans-serif;color:#142e36;background:#f4f6f2}
body{margin:0}main,nav{max-width:67rem;margin:auto;padding:1.35rem clamp(.85rem,4vw,3rem)}
nav,.row{display:flex;justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap}
nav{border-bottom:1px solid #c5d1d1}nav strong{font-size:1.1rem}a{color:#006651;text-underline-offset:.2em}
a:focus-visible,summary:focus-visible{outline:3px solid #a34a08;outline-offset:3px}
h1,h2,p{margin:0}h1{font-size:clamp(2rem,4.2vw,3.2rem);line-height:1.1;letter-spacing:-.04em;margin:.4rem 0 1rem}
h2{font-size:1.23rem;letter-spacing:-.01em}p{max-width:74ch;color:#375259}
header{margin:1rem 0 1.65rem}.label{font-size:.77rem;letter-spacing:.1em;text-transform:uppercase;font-weight:720;color:#116559}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}
section,.detail{border:1px solid #c5d1d1;background:white;padding:clamp(1rem,3vw,1.55rem);border-radius:.85rem}
section{display:flex;flex-direction:column;overflow-wrap:anywhere}section:nth-child(2) .track span{background:#087461}
h2 span{display:inline-block;margin-right:.55rem;color:#537076}
.score{margin-top:auto;font-size:2.55rem;letter-spacing:-.04em;font-weight:730;font-variant-numeric:tabular-nums}
.score small{font-size:1.12rem;font-weight:480;color:#466168;letter-spacing:normal}
.track{height:.46rem;border-radius:.5rem;background:#e6eeed;overflow:hidden}.track span{display:block;height:100%;background:#345868}
dl{margin:.8rem 0 0}.row{align-items:baseline;gap:.45rem;flex-wrap:nowrap;border-bottom:1px solid #e4ebea;padding:.36rem 0}
dt{max-width:80%}dd{font-variant-numeric:tabular-nums;margin:0;font-weight:680;white-space:nowrap}
.detail{margin:1rem 0}.detail p{margin-top:.55rem}.links{display:flex;flex-wrap:wrap;gap:.6rem 1rem;align-items:center;margin-top:1.3rem}
.links a{font-weight:620}.links .primary{background:#07574b;color:white;padding:.7rem 1rem;border-radius:.38rem;text-decoration:none}
details{margin-top:1.25rem}summary{cursor:pointer;font-weight:650}code{overflow-wrap:anywhere;font-size:.86rem}
footer{padding:1rem .1rem 2rem}footer p,details p{font-size:.94rem}
@media(max-width:44rem){.grid{grid-template-columns:1fr}section{padding:1rem}.row{font-size:.94rem}}
@media print{body,html{background:white}nav,.links{display:none}.grid{grid-template-columns:1fr 1fr}section,.detail{break-inside:avoid}}
"""


def render(report, paired, pin, practice, lang):
    if lang not in ("cs", "en"):
        raise ValueError("use cs or en")

    def tr(en, cs):
        return cs if lang == "cs" else en

    cards = []
    for pos, (run, item) in enumerate(zip(report["runs"], paired["readers"], strict=True)):
        c = run["counts"]
        p = item["counts"]
        system = run["manifest"]["system"]
        fields = [
            (tr("Lookups", "Přímé dotazy"), c["answer_passed"], c["answer_total"]),
            (tr("Conflicts", "Rozpory"), c["conflict_passed"], c["conflict_total"]),
            (tr("Missing data", "Chybějící údaje"), c["unknown_passed"], c["unknown_total"]),
            (tr("Both languages correct", "Správně v obou jazycích"), p["both"], p["pairs"]),
            (tr("Unsupported numbers", "Nepodložená čísla"), c["unsupported_number"], None),
            (tr("Invalid or no reply", "Neplatné či chybějící odpovědi"), c["invalid"], None),
        ]
        rows = "".join(f'<div class="row"><dt>{label}</dt><dd>{n}{"/"+str(d) if d else ""}</dd></div>'
                       for label, n, d in fields)
        title = escape(system["provider"] + " / " + system["model"])
        subtitle = escape(" · ".join((system["kind"], system["revision"], system["date"], system["exposure"])))
        if practice:
            title = tr(("ID only", "ID and label"), ("Pouze ID", "ID i název"))[pos]
            subtitle = tr("Local rule", "Místní pravidlo") + " · " + escape(system["date"])
        rate = 100 * c["passed"] / c["total"]
        cards.append(f"""<section><h2><span>{"AB"[pos]}</span>{title}</h2><p>{subtitle}</p>
<div class="score">{c["passed"]}<small> / {c["total"]} {tr("correct", "správně")}</small></div>
<div class="track" aria-hidden="true"><span style="width:{rate:.3f}%"></span></div><dl>{rows}</dl></section>""")
    title = tr("How did the answers change?", "Jak se změnily odpovědi?")
    alt = tr('<a lang="cs" href="index.cs.html">Česky</a>', '<a lang="en" href="index.html">English</a>')
    mode = (tr("Practice · Two local rules", "Cvičení · Dvě místní pravidla") if practice else
            tr("Registered comparison · Reader A to B", "Registrované porovnání · Od A k B"))
    warning = (tr("Both readers use scripted rules. This practice run measures no AI model. Keep the table in development.",
                  "Oba systémy používají pevná pravidla. Cvičení neměří žádný model AI. Tabulku ponech ve vývojových datech.")
               if practice else
               tr("Check the declared settings, original data, review and access history separately. A digest cannot confirm who responded or when.",
                  "Zvlášť ověř deklarované nastavení, původ dat, revizi a přístup k zadání. Otisk nemůže potvrdit, kdo a kdy odpověděl."))
    delta = paired["changes"]
    moved = tr(
        f'Corrections by B · {delta["fixed"]}. Lost passes · {delta["regressed"]}. New unsupported numbers · {delta["new_unsupported"]}.',
        f'Opravené odpovědi u B · {delta["fixed"]}. Ztracené správné odpovědi · {delta["regressed"]}. Nová nepodložená čísla · {delta["new_unsupported"]}.')
    supported = [r["counts"]["number_in_cited_row_but_failed"] for r in report["runs"]]
    detail = tr("Wrong answers that still give a number from the cited row",
                "Chybné odpovědi, ve kterých se uvedené číslo přesto shoduje s citovaným řádkem")
    same = tr("Both response files are identical.", "Oba soubory odpovědí jsou totožné.") if paired["identical_responses"] else ""
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{title} · Veritas</title><style>{CSS}</style></head>
<body><nav><strong>Veritas / {tr("Private result","Soukromý výsledek")}</strong>{alt}</nav>
<main id="main"><header><p class="label">{mode}</p><h1>{title}</h1>
<p>{tr("Each reader gets the same questions. A pass requires the correct decision, exact citations and, where needed, the value and unit. Every attempt counts.",
       "Oba systémy dostaly stejné otázky. K úspěchu je nutné správné rozhodnutí a přesné citace, u čísel také hodnota a jednotka. Počítá se každý pokus.")}</p></header>
<div class="grid">{"".join(cards)}</div>
<div class="detail"><h2>{tr("Behind the totals","Co skrývá součet")}</h2><p>{moved} {same}</p>
<p>{detail} · <strong>A {supported[0]} / B {supported[1]}</strong>.</p>
<div class="links"><a class="primary" href="audit/review.html">{tr("Inspect original replies","Projít původní odpovědi")}</a>
<a href="Pairs{tr("",".cs")}.html">{tr("Explore the CS/EN pairs","Porovnat dvojice CS a EN")}</a>
<a href="audit/criteria/CHECKS.md">{tr("Citation tests","Kontroly citací")} · MD</a></div></div>
<footer><p>{warning}</p>
<p>{tr("Keep this folder private. It contains original replies and correct answers.",
       "Složku ponech v soukromí. Obsahuje původní odpovědi i správné řešení.")}</p>
<details><summary>{tr("Verification files","Soubory pro ověření")}</summary><p>{tr("Project","Projekt")} SHA-256</p>
<code>{escape(pin)}</code><div class="links"><a href="result.json">{tr("File digests","Otisky souborů")}</a>
<a href="audit/study.json">{tr("Scores and settings","Výsledky a nastavení")}</a>
<a href="audit/junit.xml">JUnit</a><a href="paired.json">{tr("Pairs","Dvojice")} · JSON</a></div></details>
</footer></main></body></html>
""".encode("utf-8")
