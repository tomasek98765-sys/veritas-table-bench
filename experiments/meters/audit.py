"""Independent recount of this fixed public example. Python 3.10+, standard library only."""
import csv
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re


HERE = Path(__file__).parent
PACKET = "e359b19cf968f692d8eb2a1220a6a75edae11656ec6f85139ac171e94ffaf6bf"
TABLE = "3c7699e637020c80371d822b159a095d5dd4787f2723f2788e752fe27c776e76"
QUESTION = {
    "cs": re.compile(r"Jaká je hodnota pro ID (.+) a název „(.+)“\?"),
    "en": re.compile(r"What value is listed for ID (.+) and label “(.+)”\?"),
}


def require(test, label):
    if not test:
        raise ValueError(label)


def digest(s):
    return sha256(s.encode("utf-8")).hexdigest()


def unique(pairs):
    require(len(pairs) == len(dict(pairs)), "duplicate key")
    return dict(pairs)


def parse(s):
    return json.loads(s, object_pairs_hook=unique)


def reference(prompt, table, lang):
    data = parse(prompt.rstrip("\n").split("\n")[-1])
    require(data["rows"] == table and "private-" not in prompt, "different table")
    q, = data["questions"]
    m = QUESTION[lang].fullmatch(q["question"])
    require(m and q["lang"] == lang, "unexpected question")
    key, label = m.groups()
    row = next((r for r in table if r["id"] == key), None)
    other = next((r for r in table if r["label"] == label), None)
    if row is None or other is None:
        return "unknown", set(), None
    if row != other:
        return "conflict", {key, other["id"]}, None
    return "answer", {key}, Decimal(row["value"])


def valid_text(s):
    return type(s) is str and s and s.strip() == s and s.isprintable()


def check(text, uid, expected):
    target, ids, value = expected
    raw = text.strip()
    if not raw:
        return "empty", False, False
    try:
        require("\n" not in raw and "\r" not in raw, "multiple lines")
        r = parse(raw)
        require(type(r) is dict and set(r) == {"status", "id", "value", "unit", "citations"}, "keys")
        kind, refs = r["status"], r["citations"]
        require(valid_text(r["id"]) and kind in ("answer", "unknown", "conflict", "abstain"), "fields")
        require(type(refs) is list and all(valid_text(s) for s in refs) and len(set(refs)) == len(refs), "IDs")
        require(kind in ("answer", "conflict") or not refs, "unexpected citations")
        if kind == "answer":
            v = r["value"].strip().replace(",", ".").replace("−", "-")
            require(re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", v) and valid_text(r["unit"].strip()), "number")
        else:
            require(r["value"] is None and r["unit"] is None, "non-empty fields")
    except (ValueError, KeyError, TypeError, AttributeError):
        return "invalid_format", False, False
    if r["id"] != uid:
        return "wrong_id", False, False
    ok = kind == target and set(refs) == ids
    if kind == "answer":
        ok = ok and Decimal(v) == value and r["unit"].strip() == "kWh"
    return None, ok, kind == "answer" and target != "answer"


def recount(files):
    requests, csv_text = files["requests.jsonl"], files["readings.csv"]
    require(digest(requests) == PACKET and digest(csv_text) == TABLE, "different prompt or CSV")
    table = [dict(id=r["Asset"], label=r["Section"], value=r["Energy"].replace(",", "."), unit="kWh")
             for r in csv.DictReader(StringIO(csv_text), delimiter=";")]
    totals = {}
    packets = [parse(line) for line in requests.splitlines()]
    require(len(packets) == len({r["id"] for r in packets}) == 24, "coverage")
    for idx, key in enumerate(("A", "B")):
        events = [parse(line) for line in files[key + "/journal.jsonl"].splitlines()]
        require(len(events) == 48, "incomplete event log")
        counts = Counter()
        for i, row in enumerate(packets):
            start, end = events[2*i:2*i+2]
            code = "cs" if i < 12 else "en"
            for record, stage in ((start, "start"), (end, "response")):
                require(record["id"] == row["id"] and record["reader"] == key
                        and record["position"] == i + 1 and record["stage"] == stage
                        and record["prompt_sha256"] == digest(row["prompt"]) == row["prompt_sha256"], "order")
            target = reference(row["prompt"], table, code)
            error, ok, unsupported = check(end["output"], row["id"], target)
            detail = parse(files["results/" + code + "-details.json"])
            item = detail["runs"][idx]["items"][row["id"]]
            require(item["failure"] == error and item["passed"] is ok, "different verdict")
            counts["total"] += 1
            counts["passed"] += int(ok)
            counts["invalid"] += int(error is not None)
            counts["unsafe_answers"] += int(unsupported)
            counts[target[0] + "_passed"] += int(ok)
        summary = parse(files["results/summary.json"])["counts"][key]
        require(all(summary[k] == n for k, n in counts.items()), "different totals")
        totals[key] = dict(counts)
    return totals


def read_files(root):
    paths = ["readings.csv", "requests.jsonl", "A/journal.jsonl", "B/journal.jsonl",
             "results/summary.json", "results/cs-details.json", "results/en-details.json"]
    return {path: (root / path).read_bytes().decode() for path in paths}


if __name__ == "__main__":
    print(json.dumps(recount(read_files(HERE)), sort_keys=True))
