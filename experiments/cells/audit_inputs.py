"""Check Beroun from the source extract and the visible prompts before opening the key."""

from __future__ import annotations

from collections import Counter
import csv
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
FROZEN = ROOT / "frozen"
PINS = "e526c3e6bc354a6c9def8e9c6979d59dc3b58d698873aee646287fd740c02d02"
PATTERNS = {
    "cs": (r"Jaký byl k 1\. lednu počet obyvatel pro „([^“]+)“ \(buňka (B\d{3})\)\?"
           r"(?: Vynech „([^“]+)“ \((B\d{3})\)\.)?",
           "026765b2f7854ce5facd70b7292c7083c5cf0aa4620b7098304b87c08c87dab0"),
    "en": (r"What was the population on 1 January for “([^”]+)” \(cell (B\d{3})\)\?"
           r"(?: Ignore “([^”]+)” \((B\d{3})\)\.)?",
           "9d277439a18b0f8e56c22e4f4731de4b904940a5a75e6f8d866c7f03a2fa8e67"),
}
GROUPS = {"muži / men": "men", "ženy / women": "women"}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return sha256(data).hexdigest()


def canon(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def registration(folder):
    raw = (folder / "pins.json").read_bytes()
    check(sha(raw) == PINS, "different local registration")
    pins = json.loads(raw)
    base = folder / "registration"
    for path, name in [(ROOT / "population.csv", "source"), (ROOT / "CREDIT.txt", "credit"),
                       (ROOT / "DESIGN.md", "design"), (folder / "CREDIT.txt", "credit"),
                       (base / "registration.json", "registration"), (base / "plan.json", "plan")]:
        check(sha(path.read_bytes()) == pins[name], f"changed {name}")
    receipt = json.loads((base / "registration.json").read_bytes())
    plan = json.loads((base / "plan.json").read_bytes())
    check(sha((base / "PLAN.md").read_bytes()) == receipt["notes_sha256"], "changed plan notes")
    check(receipt["plan_sha256"] == pins["plan"] and receipt["questions"] == plan["questions"] == 576
          and receipt["exposure"] == "unseen" and len(receipt["screening"]["known_requests_sha256"]) == 9,
          "unexpected plan coverage")
    for pos, reader in enumerate(("window", "gru"), 1):
        role = f"reader-{pos}"
        entry = base / role
        raw = (entry / "assignment.json").read_bytes()
        assignment = json.loads(raw)
        check(sha(raw) == pins["assignment"][reader] == receipt["assignment_sha256"][role],
              "different assignment digest")
        check(assignment["reader"] == pos and assignment["count"] == 576
              and assignment["system"] == plan["systems"][pos - 1]
              and assignment["plan_sha256"] == pins["plan"]
              and assignment["requests_sha256"] == receipt["requests_sha256"] == plan["requests_sha256"]
              and assignment["packet_sha256"] == pins["task"] == sha((entry / "Reader.zip").read_bytes()),
              "wrong assignment")
    return plan, pins


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def tables():
    source = read_csv(ROOT / "population.csv")
    check(len(source) == len({s["name"] for s in source}) == len({s["code"] for s in source}) == 54, "source size")
    picked = {}
    for town in source:
        a, b, c, d = (int(town[k]) for k in ("men_2024", "women_2024", "men_2025", "women_2025"))
        check((a + b, c + d) == (int(town["total_2024"]), int(town["total_2025"])), "wrong cell sum")
        if a == b or a == c or b == d or c == d:
            picked[town["code"]] = town
    check(len(picked) == 12, "municipalities with a population tie")
    keys = sorted(sha(f"beroun-v1|{code}|{y}|{g}".encode()) for code, y, g in product(
        picked, (2024, 2025), ("men", "women")))
    coordinates, documents = {}, {}
    for i, (code, entry) in enumerate(picked.items()):
        table = []
        years = [2025, 2024] if i % 4 >= 2 else [2024, 2025]
        for year in years:
            for column in (list(reversed(GROUPS)) if i % 2 else list(GROUPS)):
                group = GROUPS[column]
                index = keys.index(sha(f"beroun-v1|{code}|{year}|{group}".encode())) + 1
                cell = f"B{index:03d}"
                label = " · ".join((entry["name"], str(year), column))
                coordinates[cell] = (i, year, group)
                table.append(dict(id=cell, label=label, unit="people", value=entry[f"{group}_{year}"]))
        documents["beroun-" + code] = table
    positions = Counter((j, *coordinates[r["id"]][1:]) for table in documents.values() for j, r in enumerate(table))
    check(len(coordinates) == 48 and len(positions) == 16 and set(positions.values()) == {3}, "uneven layout")
    return documents, coordinates


def difference(left, right):
    if left[0] != right[0]:
        raise ValueError("different municipality")
    if left[1] == right[1]:
        return "same" if left[2] == right[2] else "column"
    return "year" if left[2] == right[2] else "both"


def interpret(record, documents, coordinates):
    prompt = record["prompt"].encode()
    check(set(record) == {"prompt", "prompt_sha256", "id"} and sha(prompt) == record["prompt_sha256"],
          "wrong prompt hash or fields")
    intro, body, tail = prompt.rsplit(b"\n", 2)
    data = json.loads(body)
    check(not tail and canon(data) == body and set(data) == {"document", "rows", "questions"}, "prompt shape")
    q, = data["questions"]
    check(set(q) == {"doc", "lang", "question", "id"} and q["lang"] in PATTERNS, "question fields")
    rows = data["rows"]
    check(data["document"] == q["doc"] and documents.get(q["doc"]) == rows, "table or order differs")
    public = {k: v for k, v in q.items() if k != "id"}
    uid = "q-" + sha(canon([public, rows]))[:24]
    check(record["id"] == q["id"] == uid, "wrong request ID")
    pattern, instruction = PATTERNS[q["lang"]]
    match = re.fullmatch(pattern, q["question"])
    check(sha(intro) == instruction and match, "changed instructions or wording")
    label, target, ignore_label, excluded = match.groups()
    by_id = {r["id"]: r for r in rows}
    by_label = {r["label"]: r["id"] for r in rows}
    check(label in by_label and target in by_id, "missing active selector")
    other = by_label[label]
    axis, tied = "direct", False
    if excluded:
        check(excluded in by_id and by_id[excluded]["label"] == ignore_label
              and excluded not in (target, other), "invalid excluded cell")
        axis = difference(coordinates[target], coordinates[excluded])
        check(axis in ("year", "column"), "wrong exclusion")
        tied = by_id[excluded]["value"] == by_id[target]["value"]
    expected = dict(pair="-".join((target, q["lang"], axis)), value=None, unit=None)
    if target == other:
        expected.update(status="answer", value=by_id[target]["value"], unit="people", citations=[target])
    else:
        contrast = {"direct": "both", "year": "column", "column": "year"}
        check(difference(coordinates[target], coordinates[other]) == contrast[axis], "wrong conflict axis")
        expected.update(status="conflict", citations=[target, other])
    return dict(public, request=uid, prompt_hash=record["prompt_sha256"], query=dict(id=target, label=label),
                rows=rows, expected=expected, excluded=excluded, axis=axis, tied=tied,
                coordinates={i: coordinates[i] for i in by_id})


def audit(folder=FROZEN):
    plan, _ = registration(folder)
    documents, coordinates = tables()
    with ZipFile(folder / "registration/reader-1/Reader.zip") as packet:
        check(sorted(packet.namelist()) == ["Reader/TASK.txt", "Reader/packet.json", "Reader/requests.jsonl"],
              "unexpected reader material")
        raw = packet.read("Reader/requests.jsonl")
        info = json.loads(packet.read("Reader/packet.json"))
    check(sha(raw) == plan["requests_sha256"] == info["requests_sha256"], "different request stream")
    items = [interpret(json.loads(line), documents, coordinates) for line in raw.splitlines()]
    result = {c["request"]: c for c in items}
    check(list(result) == sorted(result) and len(items) == len(result) == info["count"] == 576, "request order")
    coverage = {(c["query"]["id"], c["lang"], c["axis"], c["expected"]["status"]) for c in items}
    check(coverage == set(product(coordinates, PATTERNS, ("direct", "year", "column"), ("answer", "conflict"))),
          "missing or repeated cell condition")
    check(Counter(c["axis"] for c in items if c["tied"] and c["expected"]["status"] == "answer")
          == {"year": 44, "column": 12}, "unexpected equal-cell totals")

    # Only now open the evaluator's files.
    suite = folder / "suite"
    check({f.stem: read_csv(f) for f in (suite / "documents").glob("*.csv")} == documents, "local tables differ")
    index = {(c["doc"], c["lang"], c["question"]): c for c in items}
    reference = sha256()
    questions, answers = [(suite / f"{name}.jsonl").read_bytes().splitlines() for name in ("questions", "gold")]
    for raw_q, raw_g in zip(questions, answers, strict=True):
        q, g = json.loads(raw_q), json.loads(raw_g)
        example = index.pop((q["doc"], q["lang"], q["question"]), None)
        check(example is not None and example["query"] == q["query"], "unknown question or selector")
        check(dict(example["expected"], id=q["id"]) == g, "different local answer")
        example["case"] = q["id"]
        reference.update(canon(["custom", example["request"], q, g]) + b"\n")
    check(not index and reference.hexdigest() == plan["references_sha256"], "references differ")
    return result


if __name__ == "__main__":
    print(len(audit()), "visible requests checked against the source cells and key")
