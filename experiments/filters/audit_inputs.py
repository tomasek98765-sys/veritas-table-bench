"""Reconstruct the 756 questions from the displayed data. No model or evaluator imports."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
PINS = "a95ca693ebe086e70cb0ba8ab862d4addc2dc90e3b593f2ec3ea42966731a490"
LANGUAGES = {
    "cs": (r"Jakou hodnotu uvádí tato tabulka pro položku „([^“]+)“ s kódem (\d{6})\?",
           "026765b2f7854ce5facd70b7292c7083c5cf0aa4620b7098304b87c08c87dab0"),
    "en": (r"What value does this table give for “([^”]+)” with code (\d{6})\?",
           "9d277439a18b0f8e56c22e4f4731de4b904940a5a75e6f8d866c7f03a2fa8e67"),
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return sha256(data).hexdigest()


def canon(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def registration(folder):
    blob = (folder / "pins.json").read_bytes()
    check(sha(blob) == PINS, "registration differs")
    pins = json.loads(blob)
    for path, key in [(ROOT / "municipalities.csv", "source"), (ROOT / "CREDIT.txt", "credit"),
                      (ROOT / "DESIGN.md", "design"), (folder / "factors.json", "factors"),
                      (folder / "CREDIT.txt", "credit"), (folder / "plan.json", "plan"),
                      (folder / "Filters-756.zip", "task")]:
        check(sha(path.read_bytes()) == pins[key], "changed " + key)
    plan = json.loads((folder / "plan.json").read_bytes())
    for i, reader in enumerate(("window", "gru"), 1):
        assignment = (folder / reader / "assignment.json").read_bytes()
        check(sha(assignment) == pins["assignment"][reader], "different assignment")
        data = json.loads(assignment)
        check(data["count"] == plan["questions"] == 756 and data["reader"] == i
              and data["system"] == plan["systems"][i - 1] and data["plan_sha256"] == pins["plan"]
              and data["requests_sha256"] == plan["requests_sha256"]
              and data["packet_sha256"] == pins["task"] == sha((folder / reader / "Reader.zip").read_bytes()),
              "assignment mismatch")
    return plan, pins


def interpret(record, population):
    prompt = record["prompt"].encode()
    check(set(record) == {"prompt", "prompt_sha256", "id"} and sha(prompt) == record["prompt_sha256"],
          "wrong prompt hash or fields")
    intro, body, tail = prompt.rsplit(b"\n", 2)
    data = json.loads(body)
    check(not tail and canon(data) == body and set(data) == {"document", "rows", "questions"}, "prompt shape")
    q, = data["questions"]
    check(set(q) == {"doc", "lang", "question", "id"} and q["lang"] in LANGUAGES, "question fields")
    rows, lang = data["rows"], q["lang"]
    public = {key: value for key, value in q.items() if key != "id"}
    uid = "q-" + sha(canon([public, rows]))[:24]
    check(record["id"] == q["id"] == uid and data["document"] == q["doc"] == "view-" + sha(canon(rows))[:16],
          "request or document hash mismatch")
    pattern, instruction = LANGUAGES[lang]
    match = re.fullmatch(pattern, q["question"])
    check(sha(intro) == instruction and match, "changed instructions or wording")
    label, code = match.groups()
    absent = [i for i, r in enumerate(population) if r not in rows]
    check(len(absent) == 1 and absent[0] < 54, "expected one withheld municipality")
    i = absent[0]
    check(rows == population[:i] + population[i + 1:], "row contents or order changed")
    first = i - i % 2
    anchor = population[first + 2]["id"]
    members = {population[first]["id"], population[first + 1]["id"]}
    names = {r["label"]: r["id"] for r in population}
    check(label in names and {code, names[label]} <= members | {anchor}, "unexpected municipality")
    targets = {code, names[label]} - {anchor}
    check(len(targets) <= 1, "both targets used in one question")
    target = next(iter(targets), None)
    if target is None:
        contrast, second = "control", i == first
    else:
        contrast = "both" if code == names[label] else "code" if code == target else "name"
        second = target == population[i]["id"]
    active_ids = {row["id"]: row for row in rows}
    spoken = [code, names[label]]
    expected = dict(status="unknown", value=None, unit=None, citations=[], pair=None)
    if set(spoken).issubset(active_ids):
        expected["pair"] = "-".join((q["doc"], lang, "anchor" if code == anchor else "target"))
        if code == names[label]:
            expected.update(status="answer", value=active_ids[code]["value"], unit="people", citations=[code])
        else:
            expected.update(status="conflict", citations=spoken)
    return dict(public, request=uid, prompt_hash=record["prompt_sha256"], query={"id": code, "label": label},
                factors=dict(group=first // 2 + 1, anchor=anchor, target=target, contrast=contrast, second=second),
                expected=expected, rows=rows)


def audit(folder=ROOT / "frozen"):
    plan, _ = registration(folder)
    population = read_csv(ROOT / "municipalities.csv")
    check(len(population) == len({row["id"] for row in population}) == len({r["label"] for r in population})
          == 55 and all(r["unit"] == "people" for r in population), "source coverage")
    with ZipFile(folder / "Filters-756.zip") as packet:
        check(sorted(packet.namelist()) == ["Reader/TASK.txt", "Reader/packet.json", "Reader/requests.jsonl"],
              "unexpected reader material")
        raw = packet.read("Reader/requests.jsonl")
        info = json.loads(packet.read("Reader/packet.json"))
    check(sha(raw) == plan["requests_sha256"] == info["requests_sha256"], "different request stream")
    items = [interpret(json.loads(line), population) for line in raw.splitlines()]
    result = {c["request"]: c for c in items}
    check(list(result) == sorted(result) and len(items) == len(result) == info["count"] == 756, "request order")
    pairs, seen, documents = defaultdict(list), set(), {}
    for c in items:
        f = c["factors"]
        key = (f["group"], c["lang"], f["target"], f["contrast"])
        check((*key, f["second"]) not in seen, "duplicate condition")
        seen.add((*key, f["second"]))
        pairs[key].append(c)
        documents[c["doc"]] = c["rows"]
    check(Counter(k[-1] for k in pairs) == {"both": 108, "name": 108, "code": 108, "control": 54},
          "unbalanced pairs")
    for a, b in pairs.values():
        check(a["question"] == b["question"] and sum(x != y for x, y in zip(a["rows"], b["rows"], strict=True)) == 1,
              "question changed or more than one row changed")
    # Consult the evaluator's annotations only after deriving both the factors and the key.
    suite = folder / "suite"
    check(len(documents) == 54 and {p.stem: read_csv(p) for p in (suite / "documents").glob("*.csv")} == documents,
          "local tables differ")
    index = {(c["doc"], c["lang"], c["question"]): c for c in items}
    factors = json.loads((folder / "factors.json").read_bytes())
    reference = sha256()
    questions, gold = [(suite / f"{name}.jsonl").read_bytes().splitlines() for name in ("questions", "gold")]
    for raw_q, raw_g in zip(questions, gold, strict=True):
        q, g = json.loads(raw_q), json.loads(raw_g)
        example = index.pop((q["doc"], q["lang"], q["question"]), None)
        check(example is not None, "unknown or repeated local question")
        key = q["id"]
        check(example["query"] == q["query"] and example["factors"] == factors.pop(key, None), "annotation error")
        check(dict(example["expected"], id=key) == g, "different local answer")
        example["case"] = key
        reference.update(canon(["custom", example["request"], q, g]) + b"\n")
    check(not factors and not index and reference.hexdigest() == plan["references_sha256"], "references differ")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=ROOT / "frozen")
    print(len(audit(parser.parse_args().folder)), "requests reconstructed and verified.")
