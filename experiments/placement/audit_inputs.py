"""Rejoin each visible reminder to exactly one recorded base question without the builder."""

from __future__ import annotations

from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from zipfile import ZipFile

from experiments.cells import audit_inputs as base
from experiments.cells.audit_inputs import canon, check, sha

ROOT = Path(__file__).resolve().parent
FROZEN = ROOT / "frozen"
PINS = "bcc74748eda6a619d5aab4624c14a0ff41c18072e836e56463ae2f8c83a4c08c"
NOTES = {
    "cs": {"Použij pouze přiloženou tabulku.": "source", "Zkontroluj kód i popis buňky.": "selectors"},
    "en": {"Use only the supplied table.": "source", "Check both the cell code and the label.": "selectors"},
}


def registration(folder):
    blob = (folder / "pins.json").read_bytes()
    check(sha(blob) == PINS, "different Placement registration")
    pins = json.loads(blob)
    original, old = base.registration(base.FROZEN)
    check(pins["parent"] == base.PINS and pins["credit"] == old["credit"] == sha((folder / "CREDIT.txt").read_bytes())
          and pins["design"] == sha((ROOT / "DESIGN.md").read_bytes()), "different plan source")
    raw = (folder / "plan.json").read_bytes()
    check(sha(raw) == pins["plan"], "changed study plan")
    plan = json.loads(raw)
    check(plan["questions"] == 768 and plan["required_wordings"] == 4 and plan["systems"] ==
          [dict(s, exposure="public") for s in original["systems"]], "different reader, conditions or exposure")
    for pos, k in enumerate(("window", "gru"), 1):
        raw = (folder / k / "assignment.json").read_bytes()
        check(sha(raw) == pins["assignment"][k], "changed assignment")
        a = json.loads(raw)
        check(a["reader"] == pos and a["count"] == 768 and a["system"] == plan["systems"][pos - 1]
              and a["plan_sha256"] == pins["plan"] and a["requests_sha256"] == plan["requests_sha256"]
              and a["packet_sha256"] == pins["task"] == sha((folder / k / "Reader.zip").read_bytes()),
              "wrong assignment or packet")
    return plan, pins


def parse(text, lang):
    for sentence, reminder in NOTES[lang].items():
        if text.startswith(sentence + " "):
            return reminder, "before", text[len(sentence)+1:]
        if text.endswith(" " + sentence):
            return reminder, "after", text[:-len(sentence)-1]
    raise ValueError("unrecognized reminder")


def interpret(record, originals):
    uid, prompt = record["id"], record["prompt"].encode()
    check(set(record) == {"prompt", "prompt_sha256", "id"} and sha(prompt) == record["prompt_sha256"],
          "changed prompt")
    intro, raw, tail = prompt.rsplit(b"\n", 2)
    body = json.loads(raw)
    check(not tail and canon(body) == raw and set(body) == {"document", "rows", "questions"}, "prompt fields")
    q, = body["questions"]
    public = {key: q[key] for key in ("doc", "lang", "question")}
    lang = q["lang"]
    check(q == dict(public, id=uid) and q["doc"] == body["document"]
          and sha(intro) == base.PATTERNS[lang][1] and uid == "q-" + sha(canon([public, body["rows"]]))[:24],
          "changed public fields")
    reminder, where, direct = parse(q["question"], lang)
    parent = originals.get((q["doc"], lang, direct))
    check(parent is not None and parent["rows"] == body["rows"], "changed base question or source")
    expected = dict(parent["expected"], pair=f"{parent['expected']['pair']}-{reminder}-{where}")
    return dict(parent, **public, request=uid, prompt_hash=record["prompt_sha256"], expected=expected,
                original=parent["request"], reminder=reminder, position=where)


def audit(folder=FROZEN):
    plan, _ = registration(folder)
    history = base.audit()
    originals = {(c["doc"], c["lang"], c["question"]): c for c in history.values() if c["axis"] == "direct"}
    check(len(originals) == 192, "different base group count")
    with ZipFile(folder / "window/Reader.zip") as packet:
        check(sorted(packet.namelist()) == ["Reader/TASK.txt", "Reader/packet.json", "Reader/requests.jsonl"],
              "unexpected reader material")
        raw = packet.read("Reader/requests.jsonl")
        info = json.loads(packet.read("Reader/packet.json"))
    check(sha(raw) == plan["requests_sha256"] == info["requests_sha256"], "changed request stream")
    items = [interpret(json.loads(line), originals) for line in raw.splitlines()]
    result = {v["request"]: v for v in items}
    check(list(result) == sorted(result) and len(items) == len(result) == info["count"] == 768
          and not set(result).intersection(history), "request order or duplicate")
    forms = {(x["original"], x["reminder"], x["position"]): x for x in items}
    for ref, reason in product(originals.values(), ("source", "selectors")):
        pair = [forms.get((ref["request"], reason, side)) for side in ("before", "after")]
        check(all(pair), "incomplete reminder pair")
        a, b = [v["question"] for v in pair]
        check(a != b and Counter(a.split()) == Counter(b.split()) and Counter(a) == Counter(b),
              "different words or punctuation within a pair")
    check(Counter(Counter(c["expected"]["pair"] for c in items).values()) == {2: 384}, "unmatched conflicts")
    # Open only the new evaluation files after projecting every response from the original question.
    suite = folder / "suite"
    check({f.stem: base.read_csv(f) for f in (suite / "documents").glob("*.csv")} ==
          {x["doc"]: x["rows"] for x in items}, "suite tables differ")
    index = {(c["doc"], c["lang"], c["question"]): c for c in items}
    reference = sha256()
    questions, answers = [(suite / f"{name}.jsonl").read_bytes().splitlines() for name in ("questions", "gold")]
    for raw_q, raw_g in zip(questions, answers, strict=True):
        q, g = json.loads(raw_q), json.loads(raw_g)
        example = index.pop((q["doc"], q["lang"], q["question"]), None)
        check(example is not None and example["query"] == q["query"], "changed active selectors")
        check(dict(example["expected"], id=q["id"]) == g, "changed reference")
        example["case"] = q["id"]
        reference.update(canon(["custom", example["request"], q, g]) + b"\n")
    check(not index and reference.hexdigest() == plan["references_sha256"], "different references")
    return result


if __name__ == "__main__":
    print(len(audit()), "requests in 192 matched groups checked")
