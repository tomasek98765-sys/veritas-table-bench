"""Freeze a separate sample without consulting any answers or changing the first plan."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import shutil

from veritas.protocol import digest, encoded, overlap_identity, row_and_query_identities, suites
from veritas.world.engine import build, parse_csv

from .. import collect, register as first

HOME = Path(__file__).parent
FILES = {**first.FILES, "bounded.py": HOME / "bounded.py"}
INPUTS = {p: HOME / p for p in [*(t + ".csv" for t in first.TABLES), "before.json", "PROTOCOL.md", "register.py"]}
INPUTS["notes.json"] = first.HOME / "notes.json"
SEED = "Anchor-72/order/v2"
INITIAL = "03f6a37c9a616b66f00e633f90dbd109c52cf95b9dd84debe148bff6f5af4169"


def rows(path):
    return parse_csv(path.read_text(encoding="utf-8"))


def frozen():
    dev = row_and_query_identities(suites("all"))
    dev.update(overlap_identity(r) for r in rows(first.HOME.parent / "relay/relays.csv"))
    old = [r for t in first.TABLES for r in rows(first.HOME / (t + ".csv"))]
    used = {key: {r[key] for r in old} for key in ("id", "label")}
    dev.update(overlap_identity(r) for r in old)
    notes = json.loads(INPUTS["notes.json"].read_bytes())
    for name in first.TABLES:
        table = rows(INPUTS[name + ".csv"])
        ids = {overlap_identity(r) for r in table}
        if len(table) != len(ids) or len(ids) != 4 or ids & dev:
            raise ValueError("missing or overlapping source rows")
        dev.update(ids)
        for key in used:
            values = {r[key] for r in table}
            if values & used[key]:
                raise ValueError("repeated row ID or label")
            used[key].update(values)
        groups = {}
        for lang in first.LANGS:
            p = build(table, [lang])
            if Counter(c["gold"]["status"] for c in p.cases) != {"answer": 4, "conflict": 4, "unknown": 4}:
                raise ValueError("unbalanced cases")
            for c, req in zip(p.cases, p.packet.records, strict=True):
                target = {k: c["gold"][k] for k in ("status", "value", "unit", "citations")}
                if groups.setdefault(c["group"], target) != target or req["id"] != c["id"]:
                    raise ValueError("unmatched bilingual selector")
                intro, body = req["prompt"].removesuffix("\n").rsplit("\n", 1)
                for arm in "AB":
                    extra = "" if arm == "A" else notes[lang].replace("{qid}", c["id"]) + "\n"
                    prompt = intro + "\n" + extra + body + "\n"
                    pin = digest(prompt.encode())
                    uid = "a-" + pin[:32]
                    record = dict(id=uid, prompt=prompt, prompt_sha256=pin)
                    key = dict(id=uid, case=c["id"], group=c["group"], language=lang, table=name,
                               arm=arm, query=c["query"], expected=target)
                    yield record, key
        if len(groups) != 12:
            raise ValueError("missing translations")


def files():
    base = first.files()
    if (digest(base["plan.json"]) != INITIAL or any((first.HOME / p).read_bytes() != blob
                                                    for p, blob in base.items())):
        raise ValueError("first registration differs")
    if json.loads(INPUTS["before.json"].read_bytes())["first_plan_sha256"] != INITIAL:
        raise ValueError("unexpected initial plan")
    data = sorted(frozen(), key=lambda pair: digest(encoded([SEED, pair[0]["id"]])))
    if len(data) != collect.N or len({r["id"] for r, _ in data}) != collect.N:
        raise ValueError("unexpected request count")
    for field in ("case", "id"):
        if {k[field] for _, k in data} & {json.loads(v)[field] for v in base["reference.jsonl"].splitlines()}:
            raise ValueError("repeated question or prompt digest")
    requests, refs = first.lines(r for r, _ in data), first.lines(k for _, k in data)
    plan = json.loads(base["plan.json"])
    plan.update(schema="anchor-72-series-ii-v1", initial_plan_sha256=INITIAL, seed=SEED,
                operator={n: digest(f.read_bytes()) for n, f in FILES.items()},
                inputs={p: digest(f.read_bytes()) for p, f in INPUTS.items()},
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
