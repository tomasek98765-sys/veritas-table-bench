"""A deterministic, self-contained diagram for the Districts sensitivity check."""

from __future__ import annotations

from html import escape
from pathlib import Path

from tools.compare_checks import RULES, require


def render(report, lang):
    require(lang in ("cs", "en") and report["all"]["total"] == 576
            and report["requests_sha256"] == "2c90e7786511d4c7ff10a3f9c084102be0b5e2266798ef3ebb77bef6c013efdf",
            "expected the registered Districts-576 comparison")
    cs = lang == "cs"
    title = "Když se vynechají citace" if cs else "What changes if we ignore citations?"
    labels = (("Přesná shoda", "Jen formát citací", "Bez kontroly citací") if cs
              else ("Exact match", "Citation format only", "Citations ignored"))
    caption = ("Rozdíl v počtu úspěchů na stejných 576 otázkách." if cs
               else "Difference in pass counts on the same 576 questions.")
    side = ("Více úspěchů GRU", "Více úspěchů Window") if cs else ("More GRU passes", "More Window passes")
    footer = ("Skóre určuje první řádek. Další dva ukazují, co by prošlo při mírnější kontrole." if cs
              else "Only the first row is scored. The other rows show what a less strict check would accept.")
    ink, dull, teal, ochre, grid = "#102f31", "#405b62", "#006557", "#94410e", "#c5d6d3"
    rows = [report["all"][k] for k in RULES]
    descriptions = [f"{name} · Window {r['first']} · GRU {r['second']}" for name, r in zip(labels, rows, strict=True)]
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="542" viewBox="0 0 1040 542" '
             f'role="img" aria-labelledby="title description" xml:lang="{lang}">',
             f'<title id="title">{escape(title)}</title>',
             f'<desc id="description">{escape(" ".join([caption, *descriptions, footer]))}</desc>',
             '<rect width="1040" height="542" rx="20" fill="#f3f7f6"/>',
             '<g font-family="Arial, Helvetica, sans-serif">']

    def label(x, y, text, size, color=ink, weight=400, anchor="start"):
        lines.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                     f'font-weight="{weight}" fill="{color}">{escape(str(text))}</text>')

    label(38, 42, "VERITAS  /  DISTRICTS-576", 17, teal, 700)
    label(38, 91, title, 36, ink, 700)
    label(38, 128, caption, 23, dull)
    zero, scale = 687, 7
    label(405, 177, "← " + side[0], 19, teal, 700)
    label(970, 177, side[1] + " →", 19, ochre, 700, "end")
    lines.append('<rect x="22" y="195" width="996" height="87" rx="12" fill="#e1efe9"/>')
    for count in range(-40, 41, 10):
        x = zero + count * scale
        lines.append(f'<path d="M{x} 196V455" stroke="{grid if count else dull}" '
                     f'stroke-width="{1 if count else 2}"/>')
        if count % 20 == 0:
            label(x, 479, str(abs(count)), 18, dull, anchor="middle")
    for pos, (name, row) in enumerate(zip(labels, rows, strict=True)):
        y = 238 + pos * 88
        d = row["first_minus_second"]
        require(d == row["first"] - row["second"] and abs(d) <= 34, "different effect or plotting range")
        color = teal if d < 0 else ochre
        x = zero + scale * d
        label(39, y - 3, name, 25, ink, 700)
        label(39, y + 26, descriptions[pos].split(" · ", 1)[1], 19, dull)
        lines.append(f'<rect x="{min(zero, x)}" y="{y-13}" width="{abs(d)*scale}" height="26" '
                     f'rx="4" fill="{color}"/>')
        label(x + (-10 if d < 0 else 10), y + 9, abs(d), 26, color, 700, "end" if d < 0 else "start")
    label(39, 519, footer, 19, dull)
    lines += ["</g>", "</svg>"]
    return ("\n".join(lines) + "\n").encode()


def check(report, folder: Path):
    for lang, suffix in (("en", ""), ("cs", ".cs")):
        path = folder / ("criteria" + suffix + ".svg")
        require(path.read_bytes() == render(report, lang), "different citation chart " + path.name)
