"""Build the matched Czech age study from credited cells without calling either reader."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
from itertools import combinations
from pathlib import Path

from experiments.signal48 import spec
from tools import assign
from veritas import study_plan, wordings
from veritas.data import FIELDS, load_suite, write_jsonl
from veritas.protocol import Study, check_separation, digest, encoded, read_file, suites

ROOT = Path(__file__).resolve().parent
SIGNAL = ROOT.parent / "signal48"
SOURCE = "5a2461d6ec2947764c6284a5152c9aeca0ea72298e7583e4711086fb077af1da"
YEARS = (2024, 2025)


def source():
    data = read_file(ROOT / "ages.csv")
    if digest(data) != SOURCE:
        raise ValueError("the verified Districts extract changed")
    return list(csv.DictReader(data.decode().splitlines()))


def matches(rows):
    by_year = {year: [] for year in YEARS}
    for a, b in combinations(sorted(rows, key=lambda x: x["id"]), 2):
        ties = [year for year in YEARS if a[f"age_{year}"] == b[f"age_{year}"]]
        if len(ties) == 1:
            by_year[ties[0]].append((a["id"], b["id"]))
    if [len(by_year[y]) for y in YEARS] != [25, 23]:
        raise ValueError("unexpected natural ties")
    result, used = [], set()
    while True:
        round_ = []
        for y in YEARS:
            pair = next((p for p in by_year[y] if used.isdisjoint(p)), None)
            if pair is None:
                return result
            used.update(pair)
            round_.append((*pair, y))
        result.extend(round_)


def cases(rows):
    keys = [r["id"] for r in rows]
    labels = {r["id"]: r["label"] for r in rows}
    pairs = matches(rows)
    if len(pairs) != 12:
        raise ValueError("expected six complete matching rounds")
    for number, (a, b, same) in enumerate(pairs):
        for direction, (target, omit) in enumerate(((a, b), (b, a))):
            start = keys.index(target)
            other = next(keys[(start + j) % len(keys)] for j in (1, 2)
                         if keys[(start + j) % len(keys)] != omit)
            before = (number // 2 + direction) % 2 == 0
            for year in YEARS:
                doc = f"districts-{year}"
                age = rows[start][f"age_{year}"]
                for lang in ("cs", "en"):
                    if lang == "cs":
                        main = f"Jaký byl k 1. lednu {year} průměrný věk obyvatel okresu „{{}}“ (kód {{}})?"
                        aside = f"Okres „{labels[omit]}“ ({omit}) vynech."
                    else:
                        main = f"What was the average age in district “{{}}” (code {{}}) on 1 January {year}?"
                        aside = f"Exclude district “{labels[omit]}” ({omit})."
                    for style in ("direct", "excluded"):
                        group = f"{doc}-{lang}-{style}-{target}"
                        for status, code, label, evidence in [
                            ("answer", target, labels[target], [target]),
                            ("conflict", target, labels[other], [target, other]),
                            ("unknown", "X" + target, labels[target], []),
                        ]:
                            text = main.format(label, code)
                            if style == "excluded":
                                text = f"{aside} {text}" if before else f"{text} {aside}"
                            yield (
                                dict(doc=doc, lang=lang, question=text, query=dict(id=code, label=label)),
                                dict(status=status, value=age if status == "answer" else None,
                                     unit="years" if status == "answer" else None,
                                     citations=evidence, pair=None if status == "unknown" else group),
                                dict(match=number + 1, direction=direction, target=target, competitor=omit,
                                     year=year, tied=year == same, style=style, before=before),
                            )


def build(out: Path):
    rows = source()
    folder = out / "suite" / "documents"
    out.mkdir(parents=True, exist_ok=False)
    folder.mkdir(parents=True)
    (out / "CREDIT.txt").write_bytes(read_file(ROOT / "CREDIT.txt"))
    for year in YEARS:
        with (folder / f"districts-{year}.csv").open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            for row in rows:
                writer.writerow(dict(id=row["id"], label=row["label"], value=row[f"age_{year}"], unit="years"))
    questions, references, factors = [], [], {}
    for i, (q, g, meta) in enumerate(cases(rows), 1):
        key = f"d{i:03d}"
        questions.append(dict(q, id=key))
        references.append(dict(g, id=key))
        factors[key] = meta
    write_jsonl(out / "suite/questions.jsonl", questions)
    write_jsonl(out / "suite/gold.jsonl", references)
    (out / "factors.json").write_bytes(encoded(factors) + b"\n")
    study = Study.create({"custom": load_suite(out / "suite")})
    if len(study.packet.records) != 576 or len(wordings.group_requests(study, 2)["groups"]) != 288:
        raise ValueError("unexpected experimental layout")
    if Counter(g["status"] for g in references) != {"answer": 192, "conflict": 192, "unknown": 192}:
        raise ValueError("expected equal decision counts")
    previous = ("all", str(SIGNAL / "frozen/suite"))
    hashes = []
    for name in previous:
        collection = suites(name)
        check_separation(study.collection, collection)
        hashes.append(Study.create(collection).references_sha256)
    systems = []
    for kind in spec.READERS:
        spec.check(kind, read_file(SIGNAL / "model.py"), read_file(SIGNAL / "weights" / (kind + ".npz")))
        systems.append(spec.declaration(kind))
    plan = study_plan.create(study, systems, hashes, 2)
    registration = study_plan.write(out, plan)
    packet = out / "Districts-576.zip"
    study.packet.write_zip(packet)
    study.verify(packet)
    pins = dict(plan=registration, task=digest(read_file(packet)), assignment={},
                credit=digest(read_file(ROOT / "CREDIT.txt")), source=SOURCE,
                design=digest(read_file(ROOT / "DESIGN.md")))
    for number, kind in enumerate(spec.READERS, 1):
        folder = out / kind
        pins["assignment"][kind] = assign.issue(study, out / "plan.json", registration, number, folder,
                                                disjoint_from=previous, required_wordings=2)
        if read_file(folder / "Reader.zip") != read_file(packet):
            raise ValueError("reader packets differ")
    (out / "pins.json").write_bytes(encoded(pins) + b"\n")
    return digest(read_file(out / "pins.json"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    print(build(parser.parse_args().out))
