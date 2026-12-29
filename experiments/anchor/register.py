"""Prepare the independent preregistration without importing the new prompt editor."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import shutil

from veritas.protocol import digest, encoded, overlap_identity, row_and_query_identities, suites
from veritas.world.engine import build, parse_csv
from veritas.world.catalog import instructions

from . import collect

HOME = Path(__file__).parent
ROOT = HOME.parents[1]
TABLES = ("ferries", "silos", "probes")
LANGS = ("cs", "en")
FILES = {
    "collect.py": HOME / "collect.py",
    **{p: ROOT / p for p in ("experiments/relay/collect.py", "experiments/gguf/local_reader.py",
                             "experiments/constrained/constrained.py", "experiments/constrained/reply.gbnf")},
}
INPUTS = [*(t + ".csv" for t in TABLES), "notes.json", "register.py", "PROTOCOL.md"]
SEED = "Anchor-72/order/v1"


def lines(records):
    return b"".join(encoded(row) + b"\n" for row in records)


def frozen():
    dev = row_and_query_identities(suites("all"))
    dev.update(overlap_identity(r) for r in parse_csv((HOME.parent / "relay/relays.csv").read_text(encoding="utf-8")))
    notes = json.loads((HOME / "notes.json").read_bytes())
    for name in TABLES:
        rows = parse_csv((HOME / (name + ".csv")).read_text(encoding="utf-8"))
        identities = {overlap_identity(r) for r in rows}
        if len(identities) != 4 or identities & dev:
            raise ValueError("overlapping or incomplete source rows")
        dev.update(identities)
        groups = {}
        for code in LANGS:
            p = build(rows, [code])
            if Counter(c["gold"]["status"] for c in p.cases) != {"answer": 4, "conflict": 4, "unknown": 4}:
                raise ValueError("unexpected status counts")
            for c, base in zip(p.cases, p.packet.records, strict=True):
                target = {k: c["gold"][k] for k in ("status", "value", "unit", "citations")}
                if groups.setdefault(c["group"], target) != target or base["id"] != c["id"]:
                    raise ValueError("unaligned targets")
                question = {k: c[k] for k in ("doc", "lang", "question", "id")}
                body = encoded(dict(document="custom", questions=[question], rows=rows)).decode()
                for arm in "AB":
                    extra = "" if arm == "A" else notes[code].replace("{qid}", c["id"]) + "\n"
                    prompt = instructions(code, "text") + "\n" + extra + body + "\n"
                    if arm == "A" and prompt != base["prompt"]:
                        raise ValueError("baseline changed")
                    pin = digest(prompt.encode())
                    uid = "a-" + pin[:32]
                    record = dict(id=uid, prompt=prompt, prompt_sha256=pin)
                    key = dict(id=uid, case=c["id"], group=c["group"], language=code, table=name,
                               arm=arm, query=c["query"], expected=target)
                    yield record, key
        if len(groups) != 12:
            raise ValueError("unequal cases across languages")


def files():
    data = sorted(frozen(), key=lambda pair: digest(encoded([SEED, pair[0]["id"]])))
    if len(data) != collect.N or len({r["id"] for r, _ in data}) != collect.N:
        raise ValueError("unexpected request count")
    requests, refs = lines(r for r, _ in data), lines(k for _, k in data)
    plan = dict(
        schema="anchor-72-v1", source="11f6bba078268887123e27350675ab3a0c270e0f",
        cases="36 selectors x 2 languages x 2 arms x 5 configurations",
        primary="B exact minus A exact over 360 matched pairs, all replies included",
        secondary=["strict gains and losses", "new and resolved unsafe numbers", "invalid",
                   "wrong_id", "row in id", "question in citations", "right number with wrong citations",
                   "abstentions", "both languages exact", "per model, table, language and status"],
        seed=SEED, models=collect.MODELS, runtime_sha256=collect.RUNTIME,
        decoding=dict(max_new_tokens=collect.cpu.MAX_NEXT, threads=collect.cpu.THREADS, gpu=0,
                      ctx=collect.cpu.CONTEXT, seed=1701, sampling="greedy", grammar="reply.gbnf",
                      engine="llama-cpp-python " + collect.cpu.RUNTIME, role="one user message per new context"),
        operator={n: digest(f.read_bytes()) for n, f in FILES.items()},
        inputs={p: digest((HOME / p).read_bytes()) for p in INPUTS},
        requests_sha256=digest(requests), reference_sha256=digest(refs))
    return {"plan.json": encoded(plan) + b"\n", "requests.jsonl": requests, "reference.jsonl": refs}


def prepare(folder):
    expected = files()
    if any((HOME / p).read_bytes() != content for p, content in expected.items()):
        raise ValueError("registration has drifted")
    folder.mkdir(exist_ok=False)
    for name in collect.MODELS:
        dest = folder / name
        dest.mkdir()
        for filename, src in FILES.items():
            (dest / filename).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(src, dest / filename)
        for file in ("plan.json", "requests.jsonl"):
            (dest / file).write_bytes(expected[file])
    print("Plan SHA-256", digest(expected["plan.json"]))


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    args.add_argument("--out", type=Path, required=True)
    prepare(args.parse_args().out)
