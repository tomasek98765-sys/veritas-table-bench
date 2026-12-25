"""Check both word orders against every original Filters question without a reader or scorer."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
from zipfile import ZipFile

from experiments.filters import audit_inputs as base
from experiments.filters.audit_inputs import canon, check, sha

ROOT = Path(__file__).resolve().parent
PINS = "3cb1cb9546b62fee11b718ae6d2e806cabe4dccda75644e694089b8d6bfec71a"
PREFIX = {"cs": "Jakou hodnotu uvádí tato tabulka pro položku (", "en": "What value does this table give for the item ("}
PATTERNS = {"cs": [r"název „([^“]+)“", r"kód (\d{6})"], "en": [r"name “([^”]+)”", r"code (\d{6})"]}


def registration(folder):
    pins = (folder / "pins.json").read_bytes()
    check(sha(pins) == PINS, "different order registration")
    pins = json.loads(pins)
    check(pins["parent"] == base.PINS, "different parent task")
    for path, key in [(ROOT / "DESIGN.md", "design"), (folder / "factors.json", "factors"),
                      (base.ROOT / "CREDIT.txt", "credit"), (folder / "CREDIT.txt", "credit"),
                      (folder / "Order-1512.zip", "task"), (folder / "plan.json", "plan")]:
        check(sha(path.read_bytes()) == pins[key], "changed " + key)
    plan = json.loads((folder / "plan.json").read_bytes())
    original, _ = base.registration(base.ROOT / "frozen")
    check(plan["required_wordings"] == 2 and plan["systems"] == [
        dict(reader, exposure="public") for reader in original["systems"]], "changed reader or exposure")
    for i, reader in enumerate(("window", "gru"), 1):
        assignment = (folder / reader / "assignment.json").read_bytes()
        check(sha(assignment) == pins["assignment"][reader], "different assignment")
        data = json.loads(assignment)
        check(data["count"] == plan["questions"] == 1512 and data["reader"] == i
              and data["system"] == plan["systems"][i - 1] and data["plan_sha256"] == pins["plan"]
              and data["requests_sha256"] == plan["requests_sha256"]
              and data["packet_sha256"] == pins["task"] == sha((folder / reader / "Reader.zip").read_bytes()),
              "assignment mismatch")
    return plan, pins


def parse(text, lang):
    check(text.startswith(PREFIX[lang]) and text.endswith(")?"), "unexpected wording")
    parts = text[len(PREFIX[lang]):-2].split(", ")
    check(len(parts) == 2, "unexpected separator")
    fields, order = {}, []
    for part in parts:
        for key, pattern in zip(("label", "id"), PATTERNS[lang], strict=True):
            match = re.fullmatch(pattern, part)
            if match:
                fields[key] = match[1]
                order.append(key)
    check(len(order) == len(fields) == 2, "expected two distinct selectors")
    return fields, "code" if order[0] == "id" else "name"


def audit(folder=ROOT / "frozen"):
    plan, _ = registration(folder)
    original = base.audit()
    by_text = {(c["doc"], c["lang"], c["query"]["id"], c["query"]["label"]): c for c in original.values()}
    with ZipFile(folder / "Order-1512.zip") as archive:
        check(sorted(archive.namelist()) == ["Reader/TASK.txt", "Reader/packet.json", "Reader/requests.jsonl"],
              "unexpected reader material")
        raw = archive.read("Reader/requests.jsonl")
        info = json.loads(archive.read("Reader/packet.json"))
    check(sha(raw) == plan["requests_sha256"] == info["requests_sha256"], "different request stream")
    result, pairs = {}, {}
    for line in raw.splitlines():
        record = json.loads(line)
        prompt = record["prompt"].encode()
        intro, body, tail = prompt.rsplit(b"\n", 2)
        data = json.loads(body)
        q, = data["questions"]
        check(not tail and set(data) == {"questions", "document", "rows"} and data["document"] == q["doc"]
              and canon(data) == body and set(q) == {"doc", "lang", "question", "id"}, "unexpected message")
        public = {key: value for key, value in q.items() if key != "id"}
        uid = "q-" + sha(canon([public, data["rows"]]))[:24]
        check(uid not in result and uid == q["id"] == record["id"] and sha(prompt) == record["prompt_sha256"]
              and sha(intro) == base.LANGUAGES[q["lang"]][1] and canon(record) == line, "different request")
        query, first = parse(q["question"], q["lang"])
        prior = by_text.get((q["doc"], q["lang"], query["id"], query["label"]))
        check(prior and prior["rows"] == data["rows"], "unexpected table or changed selector")
        parent = prior["request"]
        group = pairs.setdefault(parent, {})
        check(first not in group, "duplicate wording")
        group[first] = q["question"]
        answer = dict(prior["expected"])
        if answer["pair"]:
            answer["pair"] += "-" + first
        result[uid] = dict(prior, request=uid, prompt_hash=sha(prompt), parent=parent, question=q["question"],
                           factors=dict(prior["factors"], first=first), expected=answer)
    check(list(result) == sorted(result) and len(result) == info["count"] == 1512 and pairs.keys() == original.keys(),
          "incomplete order task")
    for pair in pairs.values():
        check(set(pair) == {"name", "code"} and Counter(pair["name"]) == Counter(pair["code"])
              and Counter(re.findall(r"\w+", pair["name"])) == Counter(re.findall(r"\w+", pair["code"])),
              "different character or word content")
    suite = folder / "suite"
    lookup = {(c["doc"], c["lang"], c["question"]): c for c in result.values()}
    factors = json.loads((folder / "factors.json").read_bytes())
    docs = {p.stem: base.read_csv(p) for p in (suite / "documents").glob("*.csv")}
    check(docs == {c["doc"]: c["rows"] for c in original.values()}, "local tables changed")
    references = bytearray()
    inputs, answers = [(suite / f"{stem}.jsonl").read_bytes().splitlines() for stem in ("questions", "gold")]
    for prompt, gold in zip(inputs, answers, strict=True):
        q, g = json.loads(prompt), json.loads(gold)
        c = lookup.pop((q["doc"], q["lang"], q["question"]), None)
        check(c and q["query"] == c["query"] and c["factors"] == factors.pop(q["id"], None), "annotation error")
        check(g == dict(c["expected"], id=q["id"]), "changed answer")
        c["case"] = q["id"]
        references.extend(canon(["custom", c["request"], q, g]) + b"\n")
    check(not lookup and not factors and sha(references) == plan["references_sha256"], "different references")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=ROOT / "frozen")
    print(len(audit(parser.parse_args().folder)), "verified messages in 756 paired questions.")
