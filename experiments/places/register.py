"""Rebuild or issue Places-72 prompts offline, without loading a model or contacting a service."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import shutil

from veritas.protocol import digest, encoded, overlap_identity, row_and_query_identities, suites
from veritas.world import trial
from veritas.world.engine import parse_csv
from veritas.world.reminders import REMINDERS
from . import collect, source

HOME = Path(__file__).parent
ROOT = HOME.parents[1]
LANGS = ("cs", "en")
TABLES = tuple(source.ORDER)
BASE = "27525ed9512ba8b185d26da1c89a7e55ef54d991"
SEED = "Places-72/order/v1"
OPERATOR = {name: (HOME if name == "collect.py" else ROOT) / name for name in collect.FILES}
INPUTS = {p: HOME / p for p in ("register.py", "source.py", "PROTOCOL.md", "places.csv",
                                *(t + ".csv" for t in TABLES))}
INPUTS["anchor/notes.json"] = HOME.parent / "anchor/notes.json"
REVISIONS = {
    "S": ["ggml-org/SmolLM3-3B-GGUF", "4965cb60b150737b68a0408c36aeefb65078f894"],
    "M": ["Qwen/Qwen3-4B-GGUF", "bc640142c66e1fdd12af0bd68f40445458f3869b"],
    "L": ["Qwen/Qwen3-8B-GGUF", "7c41481f57cb95916b40956ab2f0b139b296d974"],
}


def projects():
    notes = json.loads(INPUTS["anchor/notes.json"].read_bytes())
    if notes != {code: REMINDERS[code] for code in LANGS}:
        raise ValueError("the two instructions differ from Anchor")
    for filename, blob in source.tables(INPUTS["places.csv"].read_bytes()):
        if INPUTS[filename].read_bytes() != blob:
            raise ValueError("table no longer matches the extract")
        rows = parse_csv(blob.decode())
        for lang in LANGS:
            yield filename.removesuffix(".csv"), lang, trial.design(rows, lang, "all", ["", notes[lang]])


def prior():
    used = row_and_query_identities(suites("all"))
    for folder, files in (("relay", ("relays",)), ("anchor", ("ferries", "silos", "probes")),
                          ("anchor/series2", ("ferries", "silos", "probes"))):
        for name in files:
            rows = parse_csv((HOME.parent / folder / (name + ".csv")).read_text(encoding="utf-8"))
            used.update(overlap_identity(r) for r in rows)
    return used


def check_key(case, rows):
    """Independent application of the two literal selectors for these ASCII names."""
    q = case["query"]
    a = [r for r in rows if r["id"] == q["id"]]
    b = [r for r in rows if r["label"] == q["label"]]
    if len(a) > 1 or len(b) > 1 or any(x not in case["question"] for x in q.values()):
        raise ValueError("ambiguous or missing selector")
    value = unit = None
    if not a or not b:
        status, citations = "unknown", []
    elif a == b:
        status, citations = "answer", [a[0]["id"]]
        value, unit = a[0]["value"], a[0]["unit"]
    else:
        status, citations = "conflict", sorted([a[0]["id"], b[0]["id"]])
    gold = case["gold"]
    if (status, value, unit, citations) != (
            gold["status"], gold["value"], gold["unit"], sorted(gold["citations"])):
        raise ValueError("unverified reference")
    return dict(status=status, value=value, unit=unit, citations=citations)


def frozen():
    used, groups = prior(), {}
    for table, language, plan in projects():
        rows = plan.base.rows
        if Counter(c["gold"]["status"] for c in plan.base.cases) != {"answer": 4, "conflict": 4, "unknown": 4}:
            raise ValueError("unbalanced classes")
        for i, c in enumerate(plan.base.cases):
            if overlap_identity(c["query"]) in used:
                raise ValueError("selector overlaps an earlier dataset")
            key = check_key(c, rows)
            group, uid = c["group"], c["id"]
            identity = table, c["query"], key
            if groups.setdefault(group, identity) != identity:
                raise ValueError("translations disagree")
            for arm, project in zip("AB", plan.arms, strict=True):
                req = project.packet.records[i]
                payload = json.loads(req["prompt"].splitlines()[-1])
                public = {k: c[k] for k in ("doc", "lang", "question", "id")}
                if req["id"] != uid or payload != dict(document=c["doc"], rows=rows, questions=[public]):
                    raise ValueError("unexpected reader payload")
                ticket = "p-" + req["prompt_sha256"][:32]
                yield (dict(req, id=ticket), dict(id=ticket, case=uid, group=group, table=table,
                                                language=language, arm=arm, query=c["query"], expected=key))
    if len(groups) != 36:
        raise ValueError("wrong number of matched selectors")


def files():
    data = sorted(frozen(), key=lambda pair: digest(encoded([SEED, pair[0]["id"]])))
    if len(data) != collect.N or len({r["id"] for r, _ in data}) != collect.N:
        raise ValueError("incomplete or duplicate packet")
    requests, key = [b"".join(encoded(row[i]) + b"\n" for row in data) for i in (0, 1)]
    plan = dict(
        schema=collect.SCHEMA, reference_version=BASE, seed=SEED, models=collect.MODELS,
        revisions=REVISIONS, runtime_sha256=collect.RUNTIME,
        source=dict(agency=source.AGENCY, national_csv=source.DATA, csv_sha256=source.DATA_PIN,
                    layout=source.LAYOUT, layout_sha256=source.LAYOUT_PIN),
        design="3 tables x 12 selectors x 2 languages x 2 prompts x 3 configurations",
        primary="change in exact passes B minus A over 216 matched pairs, all responses included",
        secondary=["strict gains and losses", "new and resolved unsupported numbers", "readable wrong IDs",
                   "wrong evidence with the right number", "instruction format", "generation limit",
                   "by language, configuration, target, table, and equal-value conflict"],
        decoding=dict(engine="llama-cpp-python " + collect.cpu.RUNTIME, role="fresh single user ChatML",
                      temperature=0, top_p=1, top_k=0, min_p=0, repeat_penalty=1, seed=1701,
                      max_tokens=collect.cpu.MAX_NEXT, context=collect.cpu.CONTEXT, batch=256,
                      threads=collect.cpu.THREADS, gpu_layers=0, sampling="greedy with reply.gbnf"),
        operator={k: digest(v.read_bytes()) for k, v in OPERATOR.items()},
        inputs={k: digest(v.read_bytes()) for k, v in INPUTS.items()},
        requests_sha256=digest(requests), reference_sha256=digest(key))
    return {"plan.json": encoded(plan) + b"\n", "requests.jsonl": requests, "reference.jsonl": key}


def check():
    data = files()
    if any((HOME / name).read_bytes() != content for name, content in data.items()):
        raise ValueError("the study packet has changed")
    return data


def prepare(folder):
    data = check()
    pin = digest(data["plan.json"])
    folder.mkdir(mode=0o700, exist_ok=False)
    for code in collect.MODELS:
        dest = folder / code
        dest.mkdir(mode=0o700)
        for name, src in OPERATOR.items():
            (dest / name).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(src, dest / name)
        for name in ("plan.json", "requests.jsonl"):
            (dest / name).write_bytes(data[name])
        collect.inputs(dest, pin)
    return pin


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--out", type=Path, help="new directory for three separate reader folders")
    args = cli.parse_args()
    pin = prepare(args.out) if args.out else digest(check()["plan.json"])
    print("Places-72 · offline check · 144 requests per configuration · plan SHA-256", pin)
