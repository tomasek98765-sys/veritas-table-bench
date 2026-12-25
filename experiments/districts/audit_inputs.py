"""Independent check of Districts prompt content. No evaluator or model imports."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
PINS = "8e9fa660832d6ad38162e133795d8015c4db3cc2c39db481af45f9d9c1900e2a"
# Six complete rounds, in the order of selection. The left pair tied in 2024.
ROUNDS = (
    ("0411 0413", "0425 0641"),
    ("0412 0645", "0426 0511"),
    ("0422 0632", "0513 0532"),
    ("0512 0531", "0514 0715"),
    ("0521 0522", "0523 0714"),
    ("0633 0724", "0525 0722"),
)
LANGS = ("cs", "en")
STATUS = ("answer", "conflict", "unknown")
STYLES = ("direct", "excluded")


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(blob):
    return sha256(blob).hexdigest()


def canon(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def read_pins(folder):
    pins = (folder / "pins.json").read_bytes()
    check(sha(pins) == PINS, "different registration")
    data = json.loads(pins)
    for path, field in [(ROOT / "ages.csv", "source"), (ROOT / "CREDIT.txt", "credit"),
                        (folder / "CREDIT.txt", "credit"), (ROOT / "DESIGN.md", "design"),
                        (folder / "Districts-576.zip", "task"), (folder / "plan.json", "plan")]:
        check(sha(path.read_bytes()) == data[field], "changed registered " + field)
    for name in ("window", "gru"):
        check(sha((folder / name / "assignment.json").read_bytes()) == data["assignment"][name],
              "different assignment")
        check(sha((folder / name / "Reader.zip").read_bytes()) == data["task"], "different reader packet")
    return data


def population():
    with (ROOT / "ages.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    check(len(rows) == len({r["label"] for r in rows}) == len({r["id"] for r in rows}) == 50,
          "districts missing or repeated")
    return {year: [dict(id=r["id"], label=r["label"], value=r["age_" + str(year)], unit="years")
                   for r in rows] for year in (2024, 2025)}


def targets():
    people = {}
    for round_no, pair in enumerate(ROUNDS):
        for j, text in enumerate(pair):
            a, b = ["CZ" + v for v in text.split()]
            for direction, code in enumerate((a, b)):
                people[code] = dict(match=round_no * 2 + j + 1, direction=direction,
                                    competitor=a if direction else b, target=code,
                                    before=direction == round_no % 2, tie_year=2024 + j)
    check(len(people) == 24, "repeated matched district")
    return people


def interpret(record, ages, schedule):
    raw = record["prompt"].encode()
    check(set(record) == {"prompt", "id", "prompt_sha256"} and sha(raw) == record["prompt_sha256"],
          "wrong prompt hash or fields")
    instructions, body, tail = raw.rsplit(b"\n", 2)
    data = json.loads(body)
    q, = data["questions"]
    check(not tail and instructions and body == canon(data), "different message format")
    check(set(q) == {"question", "lang", "doc", "id"} and set(data) == {"rows", "questions", "document"},
          "metadata in prompt")
    public = {k: v for k, v in q.items() if k != "id"}
    uid = "q-" + sha(canon([public, data["rows"]]))[:24]
    check(uid == q["id"] == record["id"], "changed request ID")
    text, lang = q["question"], q["lang"]
    check(lang in LANGS, "unexpected language")
    if lang == "cs":
        aside = r"Okres „([^“]+)“ \((CZ\d{4})\) vynech\."
        main = r"Jaký byl k 1\. lednu (202[45]) průměrný věk obyvatel okresu „([^“]+)“ \(kód (X?CZ\d{4})\)\?"
    else:
        aside = r"Exclude district “([^”]+)” \((CZ\d{4})\)\."
        main = r"What was the average age in district “([^”]+)” \(code (X?CZ\d{4})\) on 1 January (202[45])\?"
    remove = list(re.finditer(aside, text))
    active = re.sub(aside, "", text).strip()
    match = re.fullmatch(main, active)
    check(len(remove) <= 1 and match, "unclear date, selectors or exclusion")
    if lang == "cs":
        year, label, code = match.groups()
    else:
        label, code, year = match.groups()
    year = int(year)
    check(q["doc"] == data["document"] == f"districts-{year}" and ages[year] == data["rows"],
          "date, district order, amounts or units differ from published data")
    by_id = {r["id"]: r for r in ages[year]}
    by_name = {r["label"]: r for r in ages[year]}
    target = code.removeprefix("X")
    meta = schedule[target].copy()
    tied = by_id[target]["value"] == by_id[meta["competitor"]]["value"]
    check(tied == (year == meta.pop("tie_year")), "wrong natural tie")
    if remove:
        fragment, = remove
        name, excluded = fragment.groups()
        check(excluded == meta["competitor"] and by_id[excluded]["label"] == name, "wrong exclusion")
        parts = [fragment.group(), active] if meta["before"] else [active, fragment.group()]
        check(" ".join(parts) == text, "unexpected placement")
    meta.update(tied=tied, year=year, style="excluded" if remove else "direct")
    a, b = by_id.get(code), by_name.get(label)
    check(b and (a or b["id"] == target), "expected an existing target label")
    if not a:
        status, citations = "unknown", []
    elif a == b:
        status, citations = "answer", [code]
    else:
        keys = list(by_id)
        circular = keys[keys.index(code) + 1:] + keys[:keys.index(code)]
        check(b["id"] == next(k for k in circular if k != meta["competitor"]), "wrong conflict partner")
        status, citations = "conflict", [code, b["id"]]
    check(meta["competitor"] not in citations, "excluded row required")
    expected = dict(status=status, value=a["value"] if status == "answer" else None,
                    unit="years" if status == "answer" else None, citations=citations)
    return dict(public, request=uid, prompt_hash=record["prompt_sha256"], query=dict(id=code, label=label),
                expected=expected, factors=meta, rows=ages[year], instruction=sha(instructions))


def audit(folder: Path):
    read_pins(folder)
    plan = json.loads((folder / "plan.json").read_bytes())
    with ZipFile(folder / "Districts-576.zip") as reader:
        check(sorted(reader.namelist()) == ["Reader/TASK.txt", "Reader/packet.json", "Reader/requests.jsonl"],
              "unexpected reader material")
        packet = json.loads(reader.read("Reader/packet.json"))
        raw = reader.read("Reader/requests.jsonl")
    check(sha(raw) == plan["requests_sha256"] == packet["requests_sha256"], "mismatched prompt stream")
    ages, schedule = population(), targets()
    visible = [interpret(json.loads(line), ages, schedule) for line in raw.splitlines()]
    cases = {r["request"]: r for r in visible}
    check(len(visible) == len(cases) == packet["count"] == plan["questions"] == 576, "bad request count")
    check(len({(r["lang"], r["instruction"]) for r in visible}) == 2, "variable instructions")
    actual = Counter((c["factors"]["target"], c["factors"]["year"], c["lang"], c["expected"]["status"],
                      c["factors"]["style"]) for c in visible)
    check(actual == Counter(product(schedule, ages, LANGS, STATUS, STYLES)), "missing experimental cells")

    # Read annotations only after deriving the key from the operator's inputs.
    index = {(c["doc"], c["lang"], c["question"]): c for c in visible}
    factors = json.loads((folder / "factors.json").read_bytes())
    assigned = set()
    for q, key in zip(lines(folder / "suite/questions.jsonl"), lines(folder / "suite/gold.jsonl"), strict=True):
        c = index.pop((q["doc"], q["lang"], q["question"]))
        k = q["id"]
        check(k == key["id"] and q["query"] == c["query"] and c["factors"] == factors[k],
              "annotation or factors differ from the prompt")
        check(c["expected"] == {field: key[field] for field in c["expected"]}, "wrong registered answer")
        pair = None if key["status"] == "unknown" else "-".join(
            [q["doc"], q["lang"], factors[k]["style"], factors[k]["target"]])
        check(key["pair"] == pair, "wrong answer/conflict pair")
        c["case"] = k
        assigned.add(k)
    check(not index and len(assigned) == len(factors) == len(cases), "incomplete local mapping")
    return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=ROOT / "frozen")
    print(len(audit(parser.parse_args().folder)), "requests reconstructed and verified.")
