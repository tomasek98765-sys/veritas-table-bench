"""Rebuild one adapted statistical data file using two independent PDF text engines.

Provide the two originals locally. The script does not download or bundle the PDFs.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path
import re
import subprocess

from veritas.studio.contracts import check

ROOT = Path(__file__).resolve().parent
SOURCES = {
    2024: ("1300722403.pdf", "cc85b893ad992c5c2251726e892fcbd6a4818b1388bc94cc985291c2accb0ef4", 10900555),
    2025: ("1300722503.pdf", "115cbbe5fe5d6d144c00063f12e20aefcf823342d2efc84e05db6341889f6cd9", 10909500),
}
HEAD = ("year", "page", "district", "municipality", "name", "total", "men", "women", "age", "age_men", "age_women")
LINE = re.compile(r"(CZ[0-9A-Z]{4})\s+([0-9]{6})\s+(.+?)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+,\d)\s+(\d+,\d)\s+(\d+,\d)")


def poppler(path):
    raw = subprocess.check_output(["pdftotext", "-layout", "-enc", "UTF-8", str(path.resolve()), "-"])
    for page, block in enumerate(raw.decode("utf8").split("\f"), 1):
        for line in block.splitlines():
            if line.strip().startswith("CZ"):
                row = LINE.fullmatch(" ".join(line.split()))
                check(row, f"unparsed population row on page {page}")
                yield page, *row.groups()


def mupdf(path):
    import fitz
    with fitz.open(str(path)) as pdf:
        check(len(pdf) == 112, "unexpected municipality edition")
        for page, sheet in enumerate(pdf, 1):
            lines = defaultdict(list)
            for x0, y0, x1, y1, word, *_ in sheet.get_text("words"):
                lines[round(y0, 1)].append((x0, x1, word))
            for y, parts in sorted(lines.items()):
                cells = [word for x, xx, word in sorted(parts)]
                if not cells[0].startswith("CZ"):
                    continue
                check(len(cells) >= 9, f"unexpected columns at page {page}, y {y}")
                district, code, *names = cells[:-6]
                yield page, district, code, " ".join(names), *cells[-6:]


def rebuild(directory):
    adapted = []
    baseline = None
    for year, (name, pin, population) in SOURCES.items():
        path = directory / name
        check(sha256(path.read_bytes()).hexdigest() == pin, "unexpected source bytes")
        a, b = list(poppler(path)), list(mupdf(path))
        check(len(a) == len(b) == 6258, f"row count mismatch in {year} ({len(a)}, {len(b)})")
        for n, (left, right) in enumerate(zip(a, b), 1):
            check(left == right, f"PDF readers disagree at {year}/{n}: {left} vs {right}")
        identities = {code: (district, name) for page, district, code, name, *_ in a}
        check(len(identities) == 6258 and (baseline is None or identities == baseline),
              "identities changed between editions")
        check({row[0] for row in a} == set(range(1, 113)), "incomplete page coverage")
        baseline = identities
        check(sum(int(row[4]) for row in a) == population, "population sum changed")
        for page, district, code, name, total, men, women, *ages in a:
            check(int(total) == int(men) + int(women), "sex groups do not add up")
            adapted.append((year, page, district, code, name, total, men, women, *(a.replace(",", ".") for a in ages)))
    output = StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(HEAD)
    writer.writerows(adapted)
    return output.getvalue().encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("directory", type=Path, help="directory with the two original PDFs")
    parser.add_argument("--out", type=Path, help="write a new adapted CSV instead of checking the stored file")
    args = parser.parse_args()
    raw = rebuild(args.directory)
    if args.out:
        with args.out.open("xb") as stream:
            stream.write(raw)
    else:
        check(raw == (ROOT / "municipalities.csv").read_bytes(), "adapted data changed")
    print("Both readers matched 12,516 rows across 224 pages.", sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
