"""Independent, frozen request generator. It never imports the stability implementation."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil

from veritas.protocol import digest, encoded
from veritas.world.engine import build, parse_csv
from veritas.world.catalog import instructions

from . import collect

HOME = Path(__file__).parent
ROOT = HOME.parents[1]
LANGS = ("cs", "en")
ALT = {
    "cs": "Najdi v tabulce hodnotu pro název „{label}“ a ID {id}.",
    "en": "Find the value in the table for the label “{label}” and ID {id}.",
}
FILES = {
    "collect.py": HOME / "collect.py",
    "experiments/gguf/local_reader.py": ROOT / "experiments/gguf/local_reader.py",
    "experiments/constrained/constrained.py": ROOT / "experiments/constrained/constrained.py",
    "experiments/constrained/reply.gbnf": ROOT / "experiments/constrained/reply.gbnf",
}


def frozen(code):
    rows = parse_csv((HOME / "relays.csv").read_text(encoding="utf-8"))
    project = build(rows, [code])
    cases = []
    for case in project.cases:
        public_id = "r-" + case["id"][2:12]
        for order, rephrase in ((0, 0), (1, 0), (0, 1), (1, 1)):
            question = ALT[code].format(**case["query"]) if rephrase else case["question"]
            field = dict(doc="custom", id=public_id, lang=code, question=question)
            body = dict(document="custom", questions=[field], rows=rows[::-1] if order else rows)
            text = instructions(code, "text") + "\n" + encoded(body).decode() + "\n"
            checksum = digest(text.encode())
            ticket = "v-" + checksum[:32]
            record = dict(id=ticket, prompt_sha256=checksum, prompt=text)
            answer = {k: case["gold"][k] for k in ("status", "value", "unit", "citations")}
            ref = dict(id=ticket, echo=public_id, variant=order + rephrase * 2, query=case["query"],
                       language=code, expected=answer)
            cases.append((record, ref))
    if len(cases) != 48 or len({r[1]["echo"] for r in cases}) != 12:
        raise ValueError("unexpected selectors")
    return sorted(cases, key=lambda x: x[0]["id"])


def lines(data):
    return b"".join(encoded(row) + b"\n" for row in data)


def files():
    cases = {code: frozen(code) for code in LANGS}
    requests = b"".join(lines(r for r, _ in part) for part in cases.values())
    key = b"".join(lines(c for _, c in part) for part in cases.values())
    plan = dict(
        schema="relay-48-v1", sample="two languages, 12 selectors per language, four views per selector",
        design="2 x 2 repeated observations, listed or reversed, original or label first",
        ordering="Czech then English, ascending routing ID within each language",
        primary="exact passes per 48 questions in each language and 96 together, invalid replies included",
        secondary=["all four exact", "order flips", "wording flips", "valid field changes",
                   "unsupported numbers", "invalid replies", "decisions with exact citations"],
        models=collect.MODELS, runtime_sha256=collect.RUNTIME,
        decoding=dict(max_new_tokens=collect.cpu.MAX_NEXT, threads=collect.cpu.THREADS, gpu=0,
                      ctx=collect.cpu.CONTEXT, seed=1701, sampling="greedy", grammar="reply.gbnf",
                      engine="llama-cpp-python " + collect.cpu.RUNTIME, role="one user message per new context"),
        code={n: digest(f.read_bytes()) for n, f in FILES.items()},
        requests_sha256=digest(requests), reference_sha256=digest(key),
        table_sha256=digest((HOME / "relays.csv").read_bytes()),
        languages={c: digest(lines(r for r, _ in part)) for c, part in cases.items()})
    return {"plan.json": encoded(plan) + b"\n", "requests.jsonl": requests, "reference.jsonl": key}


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
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--out", type=Path, required=True)
    prepare(args.parse_args().out)
