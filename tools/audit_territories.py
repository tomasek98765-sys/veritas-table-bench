"""Rebuild the Czech pilot from selected cells, question annotations and original replies.

This standalone check uses only the standard library. It never reads the generated
gold, evaluator results or model weights. The source pages require separate visual review.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

HOME = Path(__file__).resolve().parents[1] / "examples/study/territories"
REQUESTS = "025cb59dfc76f0caae141b4012ec802f8e56e170ff2f631e96e3293546abfdc4"
REFERENCES = "3141f007fbbe559a85c630428bc28776b3dbb20f02f5af533fc0369009ffb032"
CELLS = "b61bc85ad58a74889b416b9657558bd3beabad00f86bcfb069be2f74e5deb548"
QUESTIONS = "c626475ff9ca6da63c1ad93638dd98d61c8596ea483704463e7253481306c1be"
GROUPS = {
    ("CZ010", "Hlavní město Praha"): "prague",
    ("CZ01", "Hlavní město Praha"): "prague",
    ("CZ020", "Středočeský kraj"): "central",
    ("CZ020", "Střední Čechy"): "central",
    ("CZ0323", "Plzeň-město"): "city",
    ("CZ0324", "Plzeň-město"): "city",
    ("CZ0324", "Plzeň-jih"): "south",
    ("CZ0324", "Plzeň-sever"): "south",
    ("CZ0322", "Plzeň-jih"): "absent-code",
    ("CZ0323", "Klatovy"): "absent-name",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def raw(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def fingerprint(data):
    return sha256(data).hexdigest()


def rebuild(home=HOME):
    csv_data = (home / "cells.csv").read_bytes()
    questions = (home / "questions.jsonl").read_bytes()
    require(fingerprint(csv_data) == CELLS and fingerprint(questions) == QUESTIONS, "changed source or annotations")
    rows = list(csv.DictReader(csv_data.decode().splitlines()))
    require(len(rows) == 16, "expected eight rows per date")
    for r in rows:
        require(int(r["men"]) + int(r["women"]) == int(r["people"]), "population components do not add up")
        require(r["level"] == {4: "NUTS2", 5: "NUTS3", 6: "district"}[len(r["id"])], "wrong row level")
    instructions = {lang: (home.parent / "tables/evidence" / f"instructions-{lang}.txt").read_text(encoding="utf-8")
                    for lang in ("cs", "en")}
    cases, requests, keys = {}, {}, []
    seen = set()
    for index, line in enumerate(questions.split(b"\n")[:-1], 1):
        q = json.loads(line)
        doc, lang, text = q["doc"], q["lang"], q["question"]
        prefix, year, unit = doc.split("-")
        require(prefix == "czso" and year in ("2024", "2025") and year in text and unit in ("people", "years"),
                "unexpected question scope")
        require(q["id"] == f"cz{index:03d}" and lang in instructions, "wrong case position or language")
        table = [dict(id=r["id"], label=r["label"], value=r[unit], unit=unit)
                 for r in rows if r["year"] == year]
        by_id = {r["id"]: r for r in table}
        by_label = {r["label"]: r for r in table}
        require(len(by_id) == len(by_label) == len(table) == 8, "incomplete table")
        code, label = q["query"]["id"], q["query"]["label"]
        require(code in text and label in text and (code, label) in GROUPS, "wrong active terms")
        key = (doc, lang, code, label)
        require(key not in seen, "duplicate language, extract and query")
        seen.add(key)
        first, second = by_id.get(code), by_label.get(label)
        same_value = False
        if first is None or second is None:
            require((first is None) != (second is None), "expected exactly one absent term")
            status, value, evidence = "unknown", None, []
        elif first == second:
            status, value, evidence = "answer", first["value"], [code]
        else:
            status, value, evidence = "conflict", None, sorted([code, second["id"]])
            same_value = Decimal(first["value"]) == Decimal(second["value"])
        pair = None if status == "unknown" else f"{doc}-{GROUPS[code, label]}-{lang}"
        public = dict(doc=doc, lang=lang, question=text)
        uid = "q-" + fingerprint(raw([public, table]))[:24]
        body = dict(document=doc, questions=[dict(public, id=uid)], rows=table)
        prompt = instructions[lang] + "\n" + raw(body).decode() + "\n"
        request = dict(id=uid, prompt=prompt, prompt_sha256=fingerprint(prompt.encode()))
        requests[uid] = raw(request) + b"\n"
        expected = dict(id=q["id"], status=status, value=value, unit=unit if status == "answer" else None,
                        citations=evidence, pair=pair)
        keys.append(raw(["custom", uid, q, expected]) + b"\n")
        cases[uid] = dict(request=uid, prompt_sha256=request["prompt_sha256"], year=year, measure=unit,
                          equal=same_value, question=q, expected=expected, rows=table)
    packet = b"".join(requests[uid] for uid in sorted(requests))
    require(len(cases) == 80 and fingerprint(packet) == REQUESTS, "different reconstructed requests")
    require(fingerprint(b"".join(keys)) == REFERENCES, "different reconstructed references")
    require(Counter(c["expected"]["status"] for c in cases.values()) ==
            {"answer": 32, "conflict": 32, "unknown": 16}, "unexpected decision counts")
    require(sum(c["equal"] for c in cases.values()) == 16, "expected 16 equal-value conflicts")
    return packet, cases


def _decimal(text):
    return Decimal(text.strip().replace("−", "-").replace(",", "."))


def _read(path, cases):
    lines = (path / "responses.jsonl").read_bytes()
    meta = (path / "run.json").read_bytes()
    info = json.loads(meta)
    require(raw(info) + b"\n" == meta and info["requests_sha256"] == REQUESTS and info["count"] == 80
            and info["responses_sha256"] == fingerprint(lines), "wrong input, count or response hash")
    payloads = lines.split(b"\n")
    require(payloads.pop() == b"" and len(payloads) == 80, "incomplete first attempts")
    predictions = {}
    for uid, line in zip(sorted(cases), payloads, strict=True):
        row = json.loads(line)
        require(raw(row) == line and set(row) == {"id", "prompt_sha256", "outcome", "output"}
                and row["id"] == uid and row["prompt_sha256"] == cases[uid]["prompt_sha256"],
                "unexpected prompt for " + uid)
        # The fixed local classifiers emit exactly one canonical JSON object per
        # request. Fail the archive check if that assumption ever stops holding.
        require(row["outcome"] == "response" and type(row["output"]) is str, "unexpected local failure " + uid)
        pred = json.loads(row["output"])
        require(raw(pred).decode() == row["output"] and pred["id"] == uid and
                set(pred) == {"id", "status", "value", "unit", "citations"}, "wrong reply for " + uid)
        status, refs = pred["status"], pred["citations"]
        require(type(refs) is list and all(isinstance(item, str) and item for item in refs)
                and len(refs) == len(set(refs)) == {"answer": 1, "unknown": 0, "conflict": 2, "abstain": 0}.get(status),
                "unexpected citations for " + uid)
        if status == "answer":
            require(isinstance(pred["value"], str) and isinstance(pred["unit"], str)
                    and _decimal(pred["value"]).is_finite(), "wrong value for " + uid)
        else:
            require(pred["value"] is None and pred["unit"] is None, "unexpected value for " + uid)
        predictions[uid] = pred
    return info, predictions


def recount(cases, predictions):
    paired, translated, repeated = defaultdict(list), defaultdict(list), defaultdict(list)
    confirmed, unsupported, wrong_row, equal = set(), set(), set(), set()
    for uid, item in cases.items():
        q = item["question"]
        expected, actual = item["expected"], predictions[uid]
        intent = (q["query"]["id"], q["query"]["label"])
        if expected["pair"]:
            paired[expected["pair"]].append(uid)
        translated[q["doc"], intent].append(uid)
        repeated[q["lang"], intent].append(uid)
        if item["equal"]:
            equal.add(uid)
        if expected["status"] != actual["status"]:
            if actual["status"] == "answer":
                unsupported.add(uid)
            continue
        if actual["status"] == "answer":
            if (_decimal(actual["value"]) != _decimal(expected["value"])
                    or actual["unit"].strip() != expected["unit"]):
                continue
            if set(actual["citations"]) != set(expected["citations"]):
                wrong_row.add(uid)
        if set(actual["citations"]) == set(expected["citations"]):
            confirmed.add(uid)

    def complete(groups, count, size):
        require(len(groups) == count and all(len(ids) == size for ids in groups.values()), "wrong grouping")
        return sum(set(ids) <= confirmed for ids in groups.values())

    def slice_counts(field):
        all_items = Counter(item[field] for item in cases.values())
        correct = Counter(cases[uid][field] for uid in confirmed)
        return {k: [correct[k], v] for k, v in sorted(all_items.items())}

    counts = dict(passed=len(confirmed), pairs=complete(paired, 32, 2), translations=complete(translated, 40, 2),
                  all_four=complete(repeated, 20, 4), equal_conflicts=len(confirmed & equal),
                  unsupported=len(unsupported), right_value_wrong_row=len(wrong_row))
    slices = {"language": {lang: [sum(cases[u]["question"]["lang"] == lang for u in confirmed), 40]
                           for lang in ("cs", "en")}, "year": slice_counts("year"), "measure": slice_counts("measure")}
    events = {"failed": set(cases) - confirmed, "unsupported": unsupported, "right_value_wrong_row": wrong_row}
    examples = {name: min(ids) if ids else None for name, ids in events.items()}
    return dict(counts=counts, slices=slices, first=examples), confirmed


def audit(home=HOME):
    _, cases = rebuild(home)
    readers = {}
    for name in ("bayes", "tree"):
        meta, attempts = _read(home / name, cases)
        require(meta["system"]["kind"] == "classifier" and meta["system"]["exposure"] == "public",
                "expecting public classifier records")
        result, _ = recount(cases, attempts)
        result["examples"] = {event: dict(cases[uid], reply=attempts[uid])
                              for event, uid in result["first"].items() if uid}
        readers[name] = result
    return readers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-inputs", action="store_true", help="check only the selected cells and task")
    parser.add_argument("--json", action="store_true", help="print a structured report with first examples")
    args = parser.parse_args()
    try:
        _, cases = rebuild()
        results = {} if args.check_inputs else audit()
    except (OSError, KeyError, ValueError, ArithmeticError) as exc:
        parser.error(str(exc))
    if args.json:
        print(raw(dict(requests_sha256=REQUESTS, references_sha256=REFERENCES, readers=results)).decode())
    else:
        print(f"Rebuilt {len(cases)} Czech pilot requests and references. SHA-256 {REQUESTS}")
        for name, reader in results.items():
            count = reader["counts"]
            print(f"{name} | {count['passed']}/80 exact | {count['equal_conflicts']}/16 equal-value conflicts | "
                  f"{count['unsupported']}/48 unsupported | {count['all_four']}/20 complete across dates and measures")


if __name__ == "__main__":
    main()
