"""Independent implementation for this one frozen, trusted dataset. Standard library only.

Infer selectors by reading literal strings and exclusion sentences in the *actual*
prompt, derive the expected response and only then compare with the annotations.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile


def fingerprint(blob):
    return sha256(blob).hexdigest()


def canonical(item):
    return json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def check(ok, explanation):
    if not ok:
        raise ValueError(explanation)


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def derive(record):
    prompt = record["prompt"]
    check(record["prompt_sha256"] == fingerprint(prompt.encode()), "changed prompt")
    instruction, text, tail = prompt.rsplit("\n", 2)
    check(not tail and instruction, "wrong prompt boundary")
    data = json.loads(text)
    q, = data["questions"]
    table = data["rows"]
    check(set(q) == {"id", "doc", "lang", "question"} and data["document"] == q["doc"],
          "extra or missing question fields")
    check(set(data) == {"questions", "rows", "document"} and len(table) == 10, "wrong table size or metadata")
    check(all(set(row) == {"label", "id", "unit", "value"} for row in table), "extra table fields")
    public = {k: v for k, v in q.items() if k != "id"}
    uid = "q-" + fingerprint(canonical([public, table]))[:24]
    check(uid == q["id"] == record["id"], "wrong question ID")
    by_id = {r["id"]: r for r in table}
    by_label = {r["label"]: r for r in table}
    check(len(by_id) == len(by_label) == 10, "ambiguous source")
    sentences = re.split(r"(?<=[.?!]) ", q["question"])
    ignored = [s for s in sentences if re.search(r"\b(?:vynech|ignoruj|ignore|exclude|leave out)\b", s, re.I)]
    active, = [s for s in sentences if s not in ignored]
    check(len(ignored) < 2, "unexpected second aside")

    def selectors(sentence):
        code, = re.findall(r"\b[A-Z]{3}-[0-9]{3}\b", sentence)
        name, = re.findall("„([^“]+)“" if q["lang"] == "cs" else "“([^”]+)”", sentence)
        return code, name

    code, name = selectors(active)
    a, b = by_id.get(code), by_label.get(name)
    if a and b and a["id"] == b["id"]:
        answer = dict(status="answer", value=a["value"], unit=a["unit"], citations=[a["id"]])
    elif a and b:
        answer = dict(status="conflict", value=None, unit=None, citations=sorted([a["id"], b["id"]]))
    else:
        check(bool(a) != bool(b), "two missing selectors")
        answer = dict(status="unknown", value=None, unit=None, citations=[])
    excluded = None
    if ignored:
        excluded, label = selectors(ignored[0])
        check(by_id[excluded]["label"] == label and excluded not in answer["citations"], "ambiguous aside")
        if answer["status"] == "answer":
            check(all(by_id[excluded][k] == answer[k] for k in ("value", "unit")), "no equal-value control")
    return dict(public, request=uid, prompt_hash=record["prompt_sha256"], query={"id": code, "label": name},
                direct=active, excluded=excluded, style="excluded" if ignored else "direct", rows=table,
                expected=answer)


def audit(folder: Path):
    task = folder / "Signal-48.zip"
    with ZipFile(task) as archive:
        check(sorted(archive.namelist()) == ["Reader/TASK.txt", "Reader/packet.json", "Reader/requests.jsonl"],
              "unexpected files supplied to readers")
        raw = archive.read("Reader/requests.jsonl")
        records = [json.loads(line) for line in raw.splitlines()]
        packet = json.loads(archive.read("Reader/packet.json"))
    check(len(records) == packet["count"] == 48 and packet["requests_sha256"] == fingerprint(raw),
          "packet mismatch")
    cases = {r["id"]: derive(r) for r in records}
    check(len(cases) == 48, "duplicate request")
    groups = defaultdict(list)
    language_pairs = defaultdict(list)
    contrast = defaultdict(list)
    for c in cases.values():
        groups[c["doc"], c["lang"], c["direct"]].append(c)
        language_pairs[c["doc"], c["style"], c["query"]["id"], c["query"]["label"]].append(c)
        if c["expected"]["status"] != "unknown":
            contrast[c["doc"], c["lang"], c["style"]].append(c)
    check(len(groups) == len(language_pairs) == 24 and len(contrast) == 16, "unbalanced design")
    for a, b in groups.values():
        check({a["style"], b["style"]} == {"direct", "excluded"} and a["expected"] == b["expected"],
              "mismatched wording pair")
    for a, b in language_pairs.values():
        check({a["lang"], b["lang"]} == {"cs", "en"} and a["expected"] == b["expected"]
              and a["excluded"] == b["excluded"], "mismatched language pair")
    for a, b in contrast.values():
        check({a["expected"]["status"], b["expected"]["status"]} == {"answer", "conflict"},
              "missing contrast")
        changed, = [k for k in ("id", "label") if a["query"][k] != b["query"][k]]
        check(a["question"].replace(a["query"][changed], b["query"][changed], 1) == b["question"],
              "more than one changed selector")

    # Consult the registration, questions and key only after independently solving each request.
    q_file = lines(folder / "suite/questions.jsonl")
    g_file = lines(folder / "suite/gold.jsonl")
    qids = {(q["doc"], q["lang"], q["question"]): q for q in q_file}
    refs = {g["id"]: g for g in g_file}
    check(len(q_file) == len(g_file) == len(qids) == len(refs) == 48, "wrong annotation coverage")
    counts = Counter()
    for c in cases.values():
        q = qids[c["doc"], c["lang"], c["question"]]
        g = refs[q["id"]]
        check(q["query"] == c["query"], "inconsistent active selector")
        saved = {k: g[k] for k in c["expected"]}
        saved["citations"] = sorted(saved["citations"])
        check(saved == c["expected"], "reference disagrees with the visible evidence")
        with (folder / "suite/documents" / (c["doc"] + ".csv")).open(encoding="utf-8", newline="") as f:
            check(list(csv.DictReader(f)) == c["rows"], "changed document")
        counts[c["lang"], c["style"], saved["status"]] += 1
    check(len(counts) == 12 and set(counts.values()) == {4}, "unbalanced language or style")
    plan = json.loads((folder / "plan.json").read_bytes())
    pins = json.loads((folder / "pins.json").read_bytes())
    check(pins["task"] == fingerprint(task.read_bytes()) and pins["plan"] == fingerprint((folder / "plan.json").read_bytes())
          and plan["requests_sha256"] == packet["requests_sha256"], "frozen identity mismatch")
    for position, key in enumerate(("window", "gru"), 1):
        blob = (folder / key / "assignment.json").read_bytes()
        assignment = json.loads(blob)
        check((folder / key / "Reader.zip").read_bytes() == task.read_bytes()
              and fingerprint(blob) == pins["assignment"][key]
              and assignment["system"] == plan["systems"][position - 1] and assignment["reader"] == position
              and assignment["plan_sha256"] == pins["plan"], "assignment mismatch")
    return cases


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("frozen", type=Path)
    cases = audit(ap.parse_args().frozen)
    print(len(cases), "references independently reconstructed from prompt text")
    print("24 bilingual pairs, 24 controlled wording pairs, 16 single-selector changes")
