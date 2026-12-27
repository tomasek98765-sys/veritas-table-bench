"""Build the two static example pages from both sets of public, saved inputs."""
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import sys


REPO = "https://github.com/tomasek98765-sys/veritas-table-bench"
SITE = "https://tomasek98765-sys.github.io/veritas-table-bench/"
SCRIPT = Path(__file__).parent
VERSION = "1.4.0"
RELEASE = REPO + "/releases/tag/v" + VERSION
PRIMARY = "b6ea8dae3305d925419b0cb875c57396a3dc058c"
FOLLOW = "studies/guided-meters-qwen-1.4.0"
DATA = REPO + "/blob/" + PRIMARY + "/experiments/meters/"
ASSETS = ("reports/cs.html", "reports/en.html", "results/cs.json", "results/en.json")


def need(cond):
    if not cond:
        raise ValueError("the public records or distribution files do not match")


def link(path, label, attrs=""):
    return '<a href="' + escape(path, quote=True) + '"' + attrs + '>' + escape(label) + '</a>'


def stats(t, pair, source, index, slots):
    counts = json.loads(source["results/summary.json"])["counts"]["AB"[index]]
    p = counts["passed"]
    n = counts["invalid"]
    bad = counts["unsafe_answers"]
    ok = counts["decision_correct"]
    cited = counts["grounded"]
    need(counts["total"] == 24 and counts["citation_cases"] == 16)
    need(slots.count("ok") == p and slots.count("invalid") == n)
    name = [("SmolLM2 135M", "SmolLM2 360M"), ("Qwen3 0.6B", "Qwen3 1.7B")][pair][index]
    bar = ""
    for i, lang in enumerate(("CS", "EN")):
        text = []
        icons = []
        for j, status in enumerate(slots[i * 12:(i + 1) * 12]):
            symbol, caption = t["codes"][status]
            title = lang + " " + str(j + 1) + " · " + caption
            text.append(title)
            icons.append(f'<i aria-hidden="true" class="{status}" title="{title}">{symbol}</i>')
        bar += f'<div class="trace"><span class="sub">{lang}</span><div class="slots" role="img" aria-label="{", ".join(text)}">{"".join(icons)}</div></div>'
    dl = "".join(f"<div><dt>{label}</dt><dd>{value} / {denom}</dd></div>"
                 for label, value, denom in zip(t["metrics"], (ok, cited, bad), (24, 16, 16), strict=True))
    return f"""<section class="model"><div class="line"><h3>{name}</h3>
<strong>{p} / 24</strong></div><p class="small">{t['valid']} {24 - n} / 24</p>
{bar}<dl>{dl}</dl></section>"""


def trial(code, pair, source, t):
    parts = []
    folder = ("smol", "qwen")[pair]
    base = REPO + "/blob/" + (PRIMARY, FOLLOW)[pair] + "/experiments/meters/"
    records = [json.loads(source[f"results/{lang}-details.json"]) for lang in ("cs", "en")]
    for index in (0, 1):
        slots = []
        for report in records:
            cases = report["cases"]
            need(len(cases) == 12)
            run = report["runs"][index]
            for case in cases:
                row = run["items"][case["id"]]
                slots.append("ok" if row["passed"] else "invalid" if row["failure"] else "miss")
        parts.append(stats(t, pair, source, index, slots))
    links = []
    for lang in ("cs", "en") if code == "cs" else ("en", "cs"):
        suffix = " · " + lang.upper()
        links.append(link(folder + "/" + lang + ".html", t["html"] + suffix))
        filename = f"Meter-24-{folder}-{lang}.json"
        links.append(link(folder + "/" + lang + ".json", t["session"] + suffix,
                          f' download="{filename}"'))
    method = link(base + "RESULTS.md" + ("#česky" if code == "cs" else ""), t["method"])
    return f"""<article class="trial"><div class="line"><h3>{t['titles'][pair]}</h3>
<span class="sub">Q8_0 · CPU</span></div>
<div class="models">{"".join(parts)}</div>
<div class="foot"><div class="actions">{"".join(links)}</div>{method}</div></article>"""


def contrast(source, code, t):
    """Choose one documented pass and failure after collection and verify against the ledger."""
    base = REPO + "/blob/" + FOLLOW + "/experiments/meters/"
    answer = json.loads(source["results/en.json"])["runs"]
    rows = json.loads(source["results/en-details.json"])["cases"]
    texts, cells = [], []
    for i, label in ((6, "Vela North"), (7, "Vela South")):
        record = answer[1]["replies"][i]
        value = json.loads(record["output"])
        need(value == dict(id=rows[i]["id"], status="answer", value="8.25", unit="kWh", citations=["VX-14"]))
        need(rows[i]["query"] == dict(id="VX-14", label=label))
        need(rows[i]["gold"]["status"] == ("answer" if i == 6 else "conflict"))
        n = i + 13
        reply = link(base + "B/journal.jsonl#L" + str(n*2), t["response"] + " " + str(n))
        texts.append(f'<p>{reply}</p><pre>{escape(record["output"])}</pre>')
        classes = "hit" if i == 6 else "fail"
        score = t["traceGood" if i == 6 else "traceBad"]
        display = "8,25 kWh" if code == "cs" else "8.25 kWh"
        cells.append(f'<article class="trace-card {classes}"><h3>{n} · VX-14 + {label}</h3>'
                     f'<p class="reply">{display} · VX-14</p><p>{score}</p></article>')
    small = json.loads(answer[0]["replies"][7]["output"])
    need(small["status"] == "answer" and small["value"] == "8.25"
         and set(small["citations"]) == {"VX-14", "VX-41"})
    link_both = link(base + "A/journal.jsonl#L40", t["traceLink"])
    return f"""<section class="panel witness"><h2>{t['traceTitle']}</h2><p>{t['traceText']}</p>
<div class="example">{''.join(cells)}</div>
<details><summary>{t['traceLabel']}</summary>{''.join(texts)}
<p>{t['traceSuffix']} {link_both}</p></details></section>"""


def page(code, data, css, t):
    cs = code == "cs"
    other = link("index.html" if cs else "cs.html", "English" if cs else "Česky",
                 ' hreflang="en" lang="en"' if cs else ' hreflang="cs" lang="cs"')
    guide = SITE + "?guide=1#" + code
    digest = b64encode(sha256(css.encode()).digest()).decode()
    badge = '<a class="brand" href="' + SITE + '#' + code + '"><b>V</b> Veritas Table Bench</a>'
    rows = json.loads(data[0]["results/en.json"])["project"]["rows"]
    need([r["id"] for r in rows] == ["VX-14", "VX-41", "KT-62", "KT-26"])
    table = "".join(f'<tr class="{"mark" if n == 0 else ""}"><td>{escape(r["id"])}</td>'
                    f'<td>{escape(r["label"])}</td><td>{escape(r["value"].replace(".", ",") if cs else r["value"])}</td></tr>'
                    for n, r in enumerate(rows))
    examples = json.loads(data[0]["results/en.json"])["runs"][1]["replies"]
    reply = examples[6]["output"]
    parsed = json.loads(reply)
    need(parsed["id"] == "w-9676f58bfb7245f2ba9ab92e272ef92a" and parsed["value"] == "8.25"
         and parsed["unit"] == "kWh" and parsed["citations"] == [] and parsed["status"] == "answer")
    original = link(DATA + "B/journal.jsonl#L38", t["first"])
    second = link(DATA + "B/journal.jsonl#L40", t["second"])
    question = link(DATA + "requests.jsonl#L19", t["prompt"])
    images = "".join(f'<span><i class="{kind}" aria-hidden="true">{icon}</i>{caption}</span>'
                     for kind, (icon, caption) in t["codes"].items())
    slots = "".join(trial(code, i, d, t) for i, d in enumerate(data))
    return f"""<!doctype html>
<html lang="{code}"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; base-uri 'none'; form-action 'none'; style-src 'sha256-{digest}'">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="referrer" content="no-referrer">
<title>Meter-24 · {t['title']} · Veritas</title><style>{css}</style></head>
<body><header>{badge}<nav>{link("#scores", t["score"])}{other}</nav></header>
<main><div class="hero"><section><p class="tag">Meter-24 · Veritas {VERSION}</p>
<h1>{t['title']}</h1><p>{t['lead']}</p><div class="actions">
{link(guide,t["cta"],' class="button"')}{link("#scores",t["see"])}</div></section>
<article class="card"><p class="tag">{t['example']} 19 · EN</p><p><strong>{t['question']}</strong></p>
<table><thead><tr><th>ID</th><th>{t['section']}</th><th>kWh</th></tr></thead><tbody>{table}</tbody></table>
<p class="alert"><b>SmolLM2 360M · {t['answer']}</b>{t['why']}</p>
<details><summary>{t['inspect']}</summary><pre>{escape(reply)}</pre><div class="actions">{question}{original}</div>
<p>{t['change']} {second}</p></details></article></div>
{contrast(data[1],code,t)}
<section id="scores"><h2>{t['score']}</h2><p class="lead">{t['notes']}</p>
<div class="legend">{images}</div>{slots}</section>
<section class="panel"><h2>{t['how']}</h2><p>{t['open']}</p>
<p>{t['reading']}</p><p class="small">{t['limits']}</p><div class="actions">
{link(guide,t["cta"])}{link(DATA+"readings.csv",t["csv"])}{link(DATA+"requests.jsonl",t["all"])}
</div></section></main>
<footer>{link(RELEASE,"Veritas 1.4.0")}{t['footer']}</footer></body></html>
"""


def build(sources, text, css):
    need(len(sources) == 2)
    files = {}
    seen = set()
    for folder, source in zip(("smol", "qwen"), sources, strict=True):
        digests = {name: pin for line in source["SHA256SUMS"].splitlines() for pin, name in [line.split("  ", 1)]}
        seen.add(digests["requests.jsonl"])
        for name in (*ASSETS, "results/cs-details.json", "results/en-details.json", "results/summary.json"):
            content = source[name]
            need(sha256(content.encode()).hexdigest() == digests[name] and "private-" not in content)
            if name in ASSETS:
                if name.endswith(".html"):
                    need(not re.search(r"<(?:script|iframe|img|object|a\s|link|form|base)\b", content, re.I))
                    need("default-src 'none'" in content and content.count('class="gr-item"') == 12)
                files[folder + "/" + name.split("/")[1]] = content
    need(seen == {"e359b19cf968f692d8eb2a1220a6a75edae11656ec6f85139ac171e94ffaf6bf"})
    files["index.html"] = page("en", sources, css, text["en"])
    files["cs.html"] = page("cs", sources, css, text["cs"])
    return files


def main(first, second, dest):
    sources = []
    for root in (Path(first), Path(second)):
        sources.append({p.relative_to(root).as_posix():p.read_bytes().decode() for p in root.rglob("*")
                        if p.is_file() and (p.suffix in (".html", ".json") or p.name == "SHA256SUMS")})
    data = build(sources, json.loads((SCRIPT / "labels.json").read_bytes()),
                 (SCRIPT / "meter.css").read_bytes().decode())
    directory = Path(dest)
    directory.mkdir()
    for name, value in data.items():
        path = directory / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(value.encode())


if __name__ == "__main__":
    main(*sys.argv[1:])
