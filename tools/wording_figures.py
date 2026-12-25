"""Draw the two denominators in the public wording study on the same percentage scale."""

import argparse
from html import escape
import json
from pathlib import Path

from veritas.cli import _new_output


def measures(study: dict, styles: dict) -> list[tuple[str, int, int, int, int]]:
    """Independently recover the reply count from the histogram of affected queries."""
    if study["requests_sha256"] != styles["requests_sha256"] or len(styles["styles"]) != 6:
        raise ValueError("expected the same six-wording study")
    values = []
    for run, detail in zip(study["runs"], styles["runs"], strict=True):
        name = run["manifest"]["system"]["model"]
        counts, bins = run["counts"], detail["unsupported_histogram"]
        total = counts["conflict_total"] + counts["unknown_total"]
        errors = sum(n * frequency for n, frequency in enumerate(bins))
        if (name != detail["model"] or len(bins) != 7 or sum(bins) * 6 != total
                or errors != counts["unsupported_number"] or any(freq < 0 for freq in bins)):
            raise ValueError("the histogram differs from the per-request results")
        values.append((name, errors, total, sum(bins[1:]), sum(bins)))
    if [v[0] for v in values] != ["BernoulliNB", "DecisionTreeClassifier"]:
        raise ValueError("expected the two archived readers in order")
    return values


def figure(study: dict, styles: dict, lang: str) -> str:
    values = measures(study, styles)
    cs = lang == "cs"
    title = ("Méně nepodložených čísel ve více dotazech" if cs else
             "Fewer unsupported replies, more queries affected")
    subtitle = ("576 dotazů s rozporem nebo chybějícím údajem  ·  šest formulací na dotaz" if cs else
                "576 queries with conflicting or missing data  ·  six wordings per query")
    groups = (("Odpovědi s nepodloženým číslem" if cs else "Replies with an unsupported number", 1),
              ("Dotazy s alespoň jedním nepodloženým číslem" if cs else
               "Queries with at least one unsupported number", 3))
    note = ("Počítáme každý výskyt v odpovědích, ale každý dotaz nejvýše jednou." if cs else
            "The top chart counts every occurrence. The bottom chart counts each query at most once.")
    description = [subtitle + "."]
    for label, i in groups:
        description.append(label + ". " + ", ".join(f"{row[0]} {row[i]}/{row[i+1]}" for row in values) + ".")
    result = ['<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title desc" '
              'viewBox="0 0 920 462" width="920" height="462">',
              f'<title id="title">{title}</title>',
              f'<desc id="desc">{escape(" ".join(description))}</desc>',
              '<rect x="1" y="1" width="918" height="460" rx="16" fill="#fbfdfc" stroke="#c8dcd9"/>',
              '<g font-family="Arial, Liberation Sans, sans-serif">']
    muted = "#476269"
    colors = ("#00796d", "#3957a2")

    def text(x, y, label, size=18, weight=400, color="#12343a", align="start"):
        result.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                      f'fill="{color}" text-anchor="{align}">{escape(label)}</text>')

    def percent(n, digits=0):
        label = f"{n:.{digits}%}"
        return label.replace(".", ",").replace("%", " %") if cs else label

    text(32, 46, title, 29, 700)
    text(32, 76, subtitle, color=muted)
    text(886, 44, "VERITAS", 16, 700, colors[0], "end")
    for position, (label, key) in enumerate(groups):
        top = 93 + position * 156
        result.append(f'<path d="M32 {top}H888" stroke="#dce7e5"/>')
        text(32, top + 31, label, 21, 700)
        for tick in range(4):
            text(250 + tick * 138, top + 60, percent(tick / 10), 15, 400, muted, "middle")
        for row, data in enumerate(values):
            v, n = data[key:key + 2]
            if n != (3456 if key == 1 else 576) or not 0 <= v / n <= .30:
                raise ValueError("values outside this chart's population or scale")
            y = top + 74 + row * 36
            text(32, y + 16, data[0], 18, 700)
            for width, color in ((414, "#e4eeed"), (414 * v / n / .30, colors[row])):
                result.append(f'<rect x="250" y="{y}" width="{width:.2f}" height="18" rx="3" fill="{color}"/>')
            text(760, y + 16, percent(v / n, 1), 19, 700, colors[row], "end")
            text(886, y + 16, f"{v} / {n}", 17, 400, muted, "end")
    result.append('<path d="M32 405H888" stroke="#dce7e5"/>')
    text(32, 439, note, 17, 400, muted)
    result.extend(["</g>", "</svg>", ""])
    return "\n".join(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="new folder for both SVGs")
    args = parser.parse_args()
    archive = Path(__file__).resolve().parents[1] / "examples/study/wording"
    try:
        study, styles = (json.loads((archive / file).read_bytes()) for file in ("study.json", "styles.json"))
        with _new_output(args.out) as folder:
            for lang in ("cs", "en"):
                (folder / f"wordings-{lang}.svg").write_bytes(figure(study, styles, lang).encode())
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
