"""Independent standard-library check of every visible request against the source and key."""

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
PINS = "6482b4c8b4069b81fcd2451144bb7dee0d172185b60a3cf506247eb8abdb49fa"
HEADERS = {"cs": "026765b2f7854ce5facd70b7292c7083c5cf0aa4620b7098304b87c08c87dab0",
           "en": "9d277439a18b0f8e56c22e4f4731de4b904940a5a75e6f8d866c7f03a2fa8e67"}
FORMS = {
    "cs": (r"Kolik obyvatel měla k 1\. lednu 2025 obec „(?P<name>[^“]+)“ \(kód (?P<code>\d{6})\)\?",
           r"Kód (?P<code>\d{6}), obec „(?P<name>[^“]+)“\. Kolik měla obyvatel k 1\. lednu 2025\?"),
    "en": (r"What was the population of “(?P<name>[^”]+)” \(code (?P<code>\d{6})\) on 1 January 2025\?",
           r"Code (?P<code>\d{6}), municipality “(?P<name>[^”]+)”\. What was its population on 1 January 2025\?"),
}
CONTEXTS = ("local", "extended", "complete", "pooled", "resolved", "across")


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return sha256(raw).hexdigest()


def canon(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def registration(folder):
    raw = (folder / "pins.json").read_bytes()
    check(sha(raw) == PINS, "changed study pins")
    pins = json.loads(raw)
    base = folder / "registration"
    for path, key in ((ROOT / "municipalities.csv", "source"), (ROOT / "DESIGN.md", "design"),
                      (ROOT / "CREDIT.txt", "credit"), (folder / "CREDIT.txt", "credit"),
                      (base / "plan.json", "plan"), (base / "registration.json", "registration")):
        check(sha(path.read_bytes()) == pins[key], f"changed {key}")
    plan = json.loads((base / "plan.json").read_bytes())
    receipt = json.loads((base / "registration.json").read_bytes())
    check(receipt["plan_sha256"] == pins["plan"] and receipt["questions"] == plan["questions"] == 240
          and receipt["exposure"] == "unseen" and len(receipt["screening"]["known_requests_sha256"]) == 11
          and receipt["notes_sha256"] == sha((base / "PLAN.md").read_bytes()), "unexpected study plan")
    for pos, reader in enumerate(("window", "gru"), 1):
        role = f"reader-{pos}"
        entry = base / role
        raw = (entry / "assignment.json").read_bytes()
        assignment = json.loads(raw)
        check(sha(raw) == pins["assignment"][reader] == receipt["assignment_sha256"][role],
              "different assignment digest")
        check(assignment["reader"] == pos and assignment["count"] == 240
              and assignment["system"] == plan["systems"][pos - 1]
              and assignment["plan_sha256"] == pins["plan"]
              and assignment["requests_sha256"] == receipt["requests_sha256"] == plan["requests_sha256"]
              and assignment["packet_sha256"] == pins["task"] == sha((entry / "Reader.zip").read_bytes()),
              "wrong assignment")
    return plan, pins


def csv_rows(path):
    with path.open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def tables():
    towns = csv_rows(ROOT / "municipalities.csv")
    districts = {}
    docs = {}
    complete = []
    for row in towns:
        check(int(row["total"]) == int(row["men"]) + int(row["women"]), "bad source total")
        districts.setdefault(row["district"], []).append(row)
    check(list(districts) == ["CZ0202", "CZ020C", "CZ0314", "CZ0631", "CZ0633"], "district order")
    for i, pair in enumerate(districts.values()):
        check(len(pair) == 2 and pair[0]["name"] == "Olešná" and pair[1]["name"] != "Olešná",
              "wrong municipality selection")
        short = [dict(id=t["code"], label=t["name"], value=t["total"], unit="people") for t in pair]
        long = [dict(r, label=" · ".join((t["name"], t["district"]))) for t, r in zip(pair, short, strict=True)]
        docs["view%02d" % (2 * i + 1)] = short
        docs["view%02d" % (2 * i + 2)] = long
        complete.extend(long)
    check(len({r["id"] for r in complete}) == len({r["label"] for r in complete}) == 10
          and len({t["name"] for t in towns}) == 6, "duplicate full identity")
    docs["view11"] = complete
    return towns, docs


def interpret(record, towns, docs):
    prompt = record["prompt"].encode()
    check(set(record) == {"prompt", "prompt_sha256", "id"} and sha(prompt) == record["prompt_sha256"],
          "wrong prompt hash or fields")
    intro, body, tail = prompt.rsplit(b"\n", 2)
    data = json.loads(body)
    check(not tail and canon(data) == body and set(data) == {"document", "rows", "questions"}, "prompt shape")
    q, = data["questions"]
    check(set(q) == {"doc", "lang", "question", "id"} and sha(intro) == HEADERS[q["lang"]],
          "changed instruction or public question")
    rows = data["rows"]
    check(q["doc"] == data["document"] and docs.get(q["doc"]) == rows, "table order or cells")
    public = {k: v for k, v in q.items() if k != "id"}
    uid = "q-" + sha(canon([public, rows]))[:24]
    check(uid == record["id"] == q["id"], "wrong outer ID")
    local, across = [re.fullmatch(p, q["question"]) for p in FORMS[q["lang"]]]
    check(bool(local) != bool(across), "unexpected wording")
    label, code = (local or across).group("name", "code")
    full = " · " in label
    combined = len(rows) == 10
    check(not across or (combined and full), "cross-district scope")
    if combined:
        context = "across" if across else "resolved" if full else "pooled"
    elif " · " in rows[0]["label"]:
        context = "complete" if full else "extended"
    else:
        check(not full, "qualified label in a bare local view")
        context = "local"

    by_id = {r["id"]: r for r in rows}
    by_label = {r["label"]: r for r in rows}
    check(code in by_id, "missing ID")
    source = next(t for t in towns if t["code"] == code)
    # A bare name in the pooled view is deliberately incomplete. Identify the
    # matched design row from the code's district, but grade only the visible label.
    matches = [t for t in towns if (t["name"] + " · " + t["district"] == label if full else
                                    t["name"] == label and t["district"] == source["district"])]
    check(len(matches) == 1, "unknown target")
    target = matches[0]
    same = target["code"] == code
    if across and not same:
        check((towns.index(source) - towns.index(target)) % 10 == 2, "wrong cross-district rival")
    else:
        check(target["district"] == source["district"], "wrong local rival")
    expected = dict(value=None, unit=None)
    if label not in by_label:
        expected.update(pair=None, status="unknown", citations=[])
    else:
        expected["pair"] = "-".join((target["code"], q["lang"], context))
        named = by_label[label]
        if named["id"] == code:
            expected.update(status="answer", citations=[code], value=by_id[code]["value"], unit="people")
        else:
            expected.update(status="conflict", citations=[code, named["id"]])
    return dict(public, request=uid, prompt_hash=record["prompt_sha256"], query=dict(id=code, label=label),
                expected=expected, rows=rows, excluded=None, context=context, target=target["code"],
                repeated_name=target["name"] == "Olešná", same=same)


def audit(folder=FROZEN):
    plan, _ = registration(folder)
    towns, docs = tables()
    with ZipFile(folder / "registration/reader-1/Reader.zip") as packet:
        check(sorted(packet.namelist()) == ["Reader/TASK.txt", "Reader/packet.json", "Reader/requests.jsonl"],
              "unexpected reader material")
        raw = packet.read("Reader/requests.jsonl")
        info = json.loads(packet.read("Reader/packet.json"))
    check(sha(raw) == plan["requests_sha256"] == info["requests_sha256"], "changed request stream")
    items = [interpret(json.loads(line), towns, docs) for line in raw.splitlines()]
    result = {c["request"]: c for c in items}
    check(list(result) == sorted(result) and len(items) == len(result) == info["count"] == 240, "request order")
    grid = {(c["target"], c["lang"], c["context"], c["same"]): c for c in items}
    check(set(grid) == set(product([r["code"] for r in towns], FORMS, CONTEXTS, (True, False))),
          "incomplete comparison")
    check(Counter(c["expected"]["status"] for c in items) == {"answer": 80, "conflict": 80, "unknown": 80},
          "unexpected decision totals")
    for t, lang, same in product(towns, FORMS, (True, False)):
        for comparison in (("local", "extended", "pooled"), ("complete", "resolved")):
            check(len({grid[t["code"], lang, k, same]["question"] for k in comparison}) == 1,
                  "question changed across matched views")

    # Open the evaluator key only after deriving every answer from the source.
    suite = folder / "suite"
    check({f.stem: csv_rows(f) for f in (suite / "documents").glob("*.csv")} == docs, "different local tables")
    remaining = {(c["doc"], c["lang"], c["question"]): c for c in items}
    refs = sha256()
    questions, answers = [(suite / f"{name}.jsonl").read_bytes().splitlines() for name in ("questions", "gold")]
    for raw_q, raw_g in zip(questions, answers, strict=True):
        q, g = json.loads(raw_q), json.loads(raw_g)
        example = remaining.pop((q["doc"], q["lang"], q["question"]), None)
        check(example is not None and example["query"] == q["query"], "different selector")
        check(dict(example["expected"], id=q["id"]) == g, "different local answer")
        example["case"] = q["id"]
        refs.update(canon(["custom", example["request"], q, g]) + b"\n")
    check(not remaining and refs.hexdigest() == plan["references_sha256"], "reference hash differs")
    return result


if __name__ == "__main__":
    print(len(audit()), "visible requests checked against the source and the private key")
