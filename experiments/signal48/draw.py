"""Generate a paired and bilingual test from one recorded 128-bit draw. No model calls."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
from pathlib import Path
from random import Random
import re

from veritas import languages, study_plan, wordings
from veritas.data import FIELDS, load_suite, write_jsonl
from veritas.protocol import Study, check_separation, digest, encoded, suites
from tools import assign
from . import spec

ROOT = Path(__file__).resolve().parent
TABLES = (
    ("temperature", "°C", -1200, 3500,
     "Jakou teplotu uvádí stanice „{label}“ s kódem {id}?",
     "What temperature is reported by station “{label}” with code {id}?",
     "Vynech stanici „{label}“ ({id}).",
     "Exclude station “{label}” ({id})."),
    ("pressure", "kPa", 8800, 10500,
     "U měřidla {id} s označením „{label}“ potřebuji tlak i jednotku.",
     "I need the pressure and unit for gauge {id} named “{label}”.",
     "Staré měřidlo {id} s názvem „{label}“ ignoruj.",
     "Ignore the old gauge {id} named “{label}”."),
    ("level", "cm", -1750, -10,
     "Kterou změnu hladiny mám zapsat pro záznam {id} („{label}“)?",
     "Which change in water level should I enter for record {id} (“{label}”)?",
     "Záznam {id} („{label}“) jsem uvedl omylem, ignoruj ho.",
     "Ignore record {id} (“{label}”), which I mentioned by mistake."),
    ("illuminance", "lx", 1500, 95000,
     "Zjisti osvětlenost podle čidla „{label}“ ({id}).",
     "Find the illuminance recorded by sensor “{label}” ({id}).",
     "Nesouvisející čidlo „{label}“ ({id}) vynech.",
     "Leave out the unrelated sensor “{label}” ({id})."),
)
STEMS = ("Anera", "Bemra", "Cetro", "Delza", "Enori", "Felta",
         "Girel", "Hivor", "Iltan", "Jorsa", "Kivel", "Lurim")


def _value(cents):
    return f"{'-' if cents < 0 else ''}{abs(cents) // 100}.{abs(cents) % 100:02d}"


def _cases(rng, number, documents):
    topic, unit, lo, hi, *texts = TABLES[number]
    slug = "signal-" + topic
    prefix = "SV" + "TPLI"[number]
    codes = [f"{prefix}-{n}" for n in rng.sample(range(101, 999), 11)]
    stems = rng.sample(STEMS, 10)
    suffix = rng.randrange(100, 1000)
    names = [f"{stem} {suffix}" for stem in stems]
    # Competing labels include a shorter and a longer spelling.
    names.insert(1, names[0] + " B")
    if number in (1, 2):
        names[0], names[1] = names[1], names[0]
    values = rng.sample([i for i in range(lo, hi + 1) if i], 10)
    values[2] = values[0]
    rows = [dict(id=codes[i], label=names[i], value=_value(values[i]), unit=unit) for i in range(10)]
    anchor, other, excluded = rows[:3]
    rng.shuffle(rows)
    with (documents / (slug + ".csv")).open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    direct = dict(id=anchor["id"], label=anchor["label"])
    conflict = dict(direct, label=other["label"]) if number in (0, 3) else dict(direct, id=other["id"])
    missing = dict(direct, id=codes[-1]) if number in (0, 2) else dict(direct, label=names[-1])
    for j, lang in enumerate(("cs", "en")):
        aside = texts[2 + j].format(**excluded)
        for style in ("direct", "excluded"):
            pair = f"{slug}-{style}-{lang}"
            for status, query, citations in (
                    ("answer", direct, [anchor["id"]]),
                    ("conflict", conflict, [anchor["id"], other["id"]]),
                    ("unknown", missing, [])):
                prompt = texts[j].format(**query)
                if style == "excluded":
                    prompt = aside + " " + prompt if number % 2 == 0 else prompt + " " + aside
                q = dict(doc=slug, lang=lang, question=prompt, query=query)
                g = dict(status=status, value=anchor["value"] if status == "answer" else None,
                         unit=unit if status == "answer" else None, citations=citations,
                         pair=pair if status != "unknown" else None)
                yield q, g, dict(style=style, distractor=excluded["id"], extra=aside)


def check_design(study: Study, details: dict):
    data = study.collection["custom"]
    questions = data.questions
    if len(questions) != 48 or len(data.documents) != 4 or any(len(r) != 10 for r in data.documents.values()):
        raise ValueError("unexpected size")
    index = {}
    for q, g in zip(questions, data.gold, strict=True):
        detail = details[q["id"]]
        tag = q["doc"], q["lang"], g["status"], detail["style"]
        if tag in index:
            raise ValueError("unbalanced draw")
        index[tag] = (q, g, detail)
    if len(wordings.group_requests(study, 2)["groups"]) != 24:
        raise ValueError("expected two wordings per query")
    for style in ("direct", "excluded"):
        subset = [q for q in questions if details[q["id"]]["style"] == style]
        aligned = languages.alignment(subset)
        languages.require_full_pairing(len(aligned["pairs"]), aligned["unmatched_cases"], aligned["ambiguous_cases"])
        if len(aligned["pairs"]) != 12:
            raise ValueError("unexpected translation count")
    missing_types = Counter()
    for doc, rows in data.documents.items():
        by_id = {r["id"]: r for r in rows}
        labels = {r["label"] for r in rows}
        for lang in ("cs", "en"):
            for status in ("answer", "conflict", "unknown"):
                a, ga, ma = index[doc, lang, status, "direct"]
                b, gb, mb = index[doc, lang, status, "excluded"]
                x, y = a["question"], ma["extra"]
                if b["question"] not in (x + " " + y, y + " " + x):
                    raise ValueError("wording changed outside the distractor")
                if (a["query"] != b["query"] or ma["distractor"] != mb["distractor"]
                        or any(ga[k] != gb[k] for k in ("value", "unit", "citations"))):
                    raise ValueError("semantic drift")
                distractor = by_id[ma["distractor"]]
                if (distractor["id"] not in y or distractor["label"] not in y
                        or distractor["id"] in ga["citations"] or distractor["id"] in x
                        or distractor["label"] in x):
                    raise ValueError("bad distractor")
                if status == "answer" and any(ga[k] != distractor[k] for k in ("value", "unit")):
                    raise ValueError("missing equal-value contrast")
                if status == "unknown":
                    missing_types["id"] += a["query"]["id"] not in by_id
                    missing_types["label"] += a["query"]["label"] not in labels
    if missing_types != {"id": 4, "label": 4}:
        raise ValueError("missing IDs and labels should balance")


def build(seed: str, out: Path):
    if re.fullmatch("[0-9a-f]{32}", seed) is None:
        raise ValueError("expected 32 lowercase hex digits")
    rng = Random(int(seed, 16))
    out.mkdir(parents=True, exist_ok=False)
    (out / "seed.txt").write_bytes((seed + "\n").encode())
    documents = out / "suite" / "documents"
    documents.mkdir(parents=True)
    items = [item for index in range(4) for item in _cases(rng, index, documents)]
    rng.shuffle(items)
    questions, answers, details = [], [], {}
    for i, (q, g, d) in enumerate(items, 1):
        key = f"s{i:02d}"
        questions.append(dict(q, id=key))
        answers.append(dict(g, id=key))
        details[key] = d
    write_jsonl(out / "suite/questions.jsonl", questions)
    write_jsonl(out / "suite/gold.jsonl", answers)
    (out / "design.json").write_bytes(encoded(details) + b"\n")
    study = Study.create({"custom": load_suite(out / "suite")})
    dev = suites("all")
    check_design(study, details)
    check_separation(study.collection, dev)
    systems = []
    for kind in spec.READERS:
        spec.check(kind, (ROOT / "model.py").read_bytes(), (ROOT / "weights" / (kind + ".npz")).read_bytes())
        systems.append(spec.declaration(kind))
    plan = study_plan.create(study, systems, [Study.create(dev).references_sha256], 2)
    fingerprint = study_plan.write(out, plan)
    task = out / "Signal-48.zip"
    study.packet.write_zip(task)
    study.verify(task)
    pins = {"plan": fingerprint, "task": digest(task.read_bytes()), "assignment": {}}
    for i, kind in enumerate(spec.READERS, 1):
        folder = out / kind
        pins["assignment"][kind] = assign.issue(study, out / "plan.json", fingerprint, i, folder,
                                                disjoint_from=("all",), required_wordings=2)
        if (folder / "Reader.zip").read_bytes() != task.read_bytes():
            raise ValueError("different prompt packet for a reader")
    (out / "pins.json").write_bytes(encoded(pins) + b"\n")
    return pins


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(encoded(build(args.seed.read_text(encoding="ascii").strip(), args.out)).decode())
