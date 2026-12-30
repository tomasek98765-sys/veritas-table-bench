"""Reproduce the selected place estimates from an already downloaded SUB-EST2025 CSV."""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path

HOME = Path(__file__).parent
AGENCY = "U.S. Census Bureau, Population Division"
BASE = "https://www2.census.gov/programs-surveys/popest/"
DATA = BASE + "datasets/2020-2025/cities/totals/sub-est2025.csv"
LAYOUT = BASE + "technical-documentation/file-layouts/2020-2025/SUB-EST2025.pdf"
DATA_PIN = "e3508f5201465913476d4ddf91740f191f7977c9f2614a2a7e30b5fd22027934"
LAYOUT_PIN = "f1d57a5742df4b8c48acba69458c46ff72340c6504f8ba519ec3d0f50cdebbf9"
FIELDS = ["record", "SUMLEV", "STATE", "PLACE", "NAME", "STNAME", "POPESTIMATE2025"]
# Rotations along each two-name, two-state square. Each conflict changes just
# the state or just the place name, including the equal-value pair in every table.
ORDER = {"aurora": (0, 1, 2, 3), "clayton": (2, 1, 0, 3), "ward": (3, 2, 1, 0)}


def csv_bytes(rows):
    out = StringIO(newline="")
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue().encode()


def selected(data):
    """Take every equal-name, equal-estimate pair and a preselected comparison rule."""
    if sha256(data).hexdigest() != DATA_PIN:
        raise ValueError("use the original pinned national file, including its line endings")
    rows, collisions = {}, defaultdict(list)
    states = defaultdict(lambda: defaultdict(list))
    for n, r in enumerate(csv.DictReader(StringIO(data.decode("cp1252"), newline="")), 2):
        if r["SUMLEV"] != "162":
            continue
        state, place, name = r["STATE"], r["PLACE"], r["NAME"]
        fips = state + place
        if fips in rows or len(fips) != 7:
            raise ValueError("ambiguous census key")
        rows[fips] = [str(n), *(r[k] for k in FIELDS[1:])]
        collisions[name, r["POPESTIMATE2025"]].append(fips)
        states[state][name].append(fips)
    if len(rows) != 19483:
        raise ValueError("unexpected number of incorporated places")
    chosen = {}
    for (name, value), ids in collisions.items():
        if len(ids) == 1:
            continue
        left, right = sorted(ids)
        a, b = states[left[:2]], states[right[:2]]
        if a[name] != [left] or b[name] != [right]:
            raise ValueError("collision needs a finer qualifier")
        suffix = name.rsplit(" ", 1)[-1]
        comparison = min(
            n for n in a.keys() & b.keys()
            if n.endswith(" " + suffix) and len(a[n]) == len(b[n]) == 1
            and len({value, rows[a[n][0]][-1], rows[b[n][0]][-1]}) == 3
        )
        key = name.split()[0].lower()
        if key in chosen:
            raise ValueError("duplicate collision key")
        square = left, right, b[comparison][0], a[comparison][0]
        chosen[key] = [rows[square[j]] for j in ORDER[key]]
    if chosen.keys() != ORDER.keys():
        raise ValueError("unexpected set of collisions")
    return csv_bytes([FIELDS] + [r for k in ORDER for r in chosen[k]])


def tables(data):
    """Strictly project an offline extract. Keep leading zeros and a visible state."""
    reader = csv.reader(StringIO(data.decode(), newline=""), strict=True)
    records = list(reader)
    if (len(records) != 13 or records[0] != FIELDS or data != csv_bytes(records)
            or any(len(r) != len(FIELDS) for r in records)
            or len({r[2] + r[3] for r in records[1:]}) != 12):
        raise ValueError("wrong extract shape or encoding")
    for pos, key in enumerate(ORDER):
        quartet = records[1 + pos * 4:5 + pos * 4]
        table = [["id", "label", "value", "unit"]]
        for n, level, state, place, name, stname, value in quartet:
            if (level != "162" or len(state) != 2 or len(place) != 5
                    or any(not x.isascii() or not x.isdecimal() for x in (n, state, place, value))):
                raise ValueError("invalid census observation")
            table.append([state + place, f"{name} ({stname})", value, "people"])
        yield key + ".csv", csv_bytes(table)


def verify(csv_path, pdf_path):
    if sha256(pdf_path.read_bytes()).hexdigest() != LAYOUT_PIN:
        raise ValueError("different layout document")
    data = selected(csv_path.read_bytes())
    for name, blob in [("places.csv", data), *tables(data)]:
        if (HOME / name).read_bytes() != blob:
            raise ValueError("different projection in " + name)
    print("Verified both original files, 19,483 places, three collisions and all 12 table rows.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("csv", type=Path)
    cli.add_argument("layout", type=Path)
    args = cli.parse_args()
    verify(args.csv, args.layout)
