"""A bilingual, dependency-free figure generated from the archived study counts."""

import argparse
from html import escape
import json
from pathlib import Path

from veritas.cli import _new_output


def figure(report: dict, lang: str) -> str:
    cs = lang == "cs"
    title = "Výsledky dvou klasifikátorů" if cs else "How the two classifiers performed"
    subtitle = ("864 otázek  ·  12 syntetických tabulek  ·  432 dvojic CS / EN" if cs else
                "864 questions  ·  12 synthetic tables  ·  432 Czech / English pairs")
    caption = ("Podíl zcela správných odpovědí. Vyšší je lepší." if cs else
               "Share of fully correct responses. Higher is better.")
    groups = [
        ("Celkem" if cs else "Overall", "passed", "total"),
        ("Hodnota" if cs else "Value", "answer_passed", "answer_total"),
        ("Rozpor" if cs else "Conflict", "conflict_passed", "conflict_total"),
        ("Chybějící údaj" if cs else "Missing data", "unknown_passed", "unknown_total"),
    ]
    description = [subtitle + ".", caption]
    for run in report["runs"]:
        counts = run["counts"]
        stats = ", ".join(f"{label} {counts[field]}/{counts[total]}" for label, field, total in groups)
        description.append(f'{run["manifest"]["system"]["model"]} · {stats}.')
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title desc" '
             'viewBox="0 0 920 490" width="920" height="490">',
             f'<title id="title">{title}</title>', f'<desc id="desc">{escape(" ".join(description))}</desc>',
             '<rect x="1" y="1" width="918" height="488" rx="16" fill="#fbfdfc" stroke="#c8dcd9" />',
             '<g font-family="Arial, Liberation Sans, sans-serif" fill="#12343a">']

    def text(x, y, value, size=18, weight=400, color="#12343a", align="start"):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                     f'fill="{color}" text-anchor="{align}">{escape(value)}</text>')

    colors = ["#00796d", "#3957a2"]
    muted = "#476269"
    text(32, 46, title, 30, 700)
    text(32, 77, subtitle, 18, 400, muted)
    text(884, 43, "VERITAS", 16, 700, "#00796d", "end")
    for i, run in enumerate(report["runs"]):
        x = 33 + 226 * i
        parts.append(f'<rect x="{x}" y="103" width="21" height="13" rx="3" fill="{colors[i]}"/>')
        text(x + 32, 116, run["manifest"]["system"]["model"], 18, 700)
    for i, (label, field, total) in enumerate(groups):
        y = 145 + i * 75
        parts.append(f'<path d="M32 {y-12}H888" stroke="#dce7e5"/>')
        text(32, y + 30, label, 20, 700)
        for j, run in enumerate(report["runs"]):
            counts = run["counts"]
            correct, n = counts[field], counts[total]
            percent = f"{correct / n:.1%}"
            if cs:
                percent = percent.replace(".", ",").replace("%", " %")
            offset = y + j * 27
            for width, fill in ((484, "#e7eeed"), (484 * correct / n, colors[j])):
                parts.append(f'<rect x="200" y="{offset+1}" width="{width:.2f}" '
                             f'height="15" rx="3" fill="{fill}"/>')
            text(773, offset + 15, percent, 18, 700, colors[j], "end")
            text(886, offset + 15, f"{correct} / {n}", 17, 400, muted, "end")
    parts.append('<path d="M32 433H888" stroke="#dce7e5"/>')
    text(32, 466, caption, 17, 400, muted)
    parts.extend(["</g>", "</svg>", ""])
    return "\n".join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new folder for both SVGs")
    args = parser.parse_args()
    record = Path(__file__).resolve().parents[1] / "examples/study/depots/study.json"
    report = json.loads(record.read_bytes())
    try:
        with _new_output(args.out) as folder:
            for lang in ("cs", "en"):
                (folder / f"depots-{lang}.svg").write_bytes(figure(report, lang).encode())
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
