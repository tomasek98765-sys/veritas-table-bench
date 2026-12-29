"""Continue an issued series II journal up to a chosen request boundary.

Preflight and first generation use the unchanged Anchor-72 collect.py.
Every invocation rechecks the input pins before opening a fresh context.
"""
from __future__ import annotations

import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sys

if __package__:
    from .. import collect as operator
else:
    if not sys.flags.isolated or Path.cwd().resolve() != Path(__file__).resolve().parent:
        raise SystemExit("Use python -IB bounded.py inside an issued reader folder.")
    sys.path.insert(0, str(Path.cwd()))
    import collect as operator


def window(journal, requests, through):
    offset = operator.prefix(journal, requests)
    if type(through) is not int or not 0 < offset < through <= len(requests) == operator.N:
        raise ValueError("specify an uncollected end position after the clean first response")
    return range(offset, through)


def run(args):
    opts = json.loads(operator.checked(Path("plan.json"), args.plan))
    if (opts["schema"] != "anchor-72-series-ii-v1" or opts["models"] != operator.MODELS
            or opts["runtime_sha256"] != operator.RUNTIME or "bounded.py" not in opts["operator"]):
        raise ValueError("wrong registration")
    for path, digest in opts["operator"].items():
        operator.checked(Path(path), digest)
    data = operator.checked(Path("requests.jsonl"), opts["requests_sha256"])
    requests = [json.loads(row) for row in data.splitlines()]
    if (len(requests) != operator.N or len({r["id"] for r in requests}) != operator.N
            or any(set(r) != {"prompt", "prompt_sha256", "id"} or
                   sha256(r["prompt"].encode()).hexdigest() != r["prompt_sha256"] for r in requests)):
        raise ValueError("unexpected input")
    _, filename, pin = operator.MODELS[args.model]
    if operator.cpu.runtime_identity() != operator.RUNTIME or operator.cpu.file_sha256(args.weights) != pin:
        raise ValueError("runtime or model changed")
    receipt = dict(model=args.model, file=filename, sha256=pin, plan=args.plan,
                   runtime=operator.RUNTIME, count=len(requests))
    if Path("inspection.json").read_bytes() != operator.line(receipt):
        raise ValueError("wrong preflight")
    from llama_cpp import LlamaGrammar
    journal = Path("journal.jsonl")
    lock = Path(".collecting")
    lock.mkdir()
    try:
        indexes = window(journal.read_bytes(), requests, args.through)
        with journal.open("ab") as file:
            for index in indexes:
                req = requests[index]
                grammar = LlamaGrammar.from_string(operator.fixed.GRAMMAR.read_text(encoding="utf-8"), verbose=False)
                with closing(operator.cpu.open_local(args.weights)) as model:
                    operator.store(file, dict(begin=req["id"], pin=req["prompt_sha256"], at=operator.now()))
                    output = operator.fixed.one(model, req["prompt"], grammar)
                    operator.store(file, dict(end=req["id"], output=output, at=operator.now()))
                print(operator.now(), args.model, index + 1, "of", operator.N, flush=True)
    finally:
        lock.rmdir()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("model", choices=operator.MODELS)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--through", type=int, required=True, help="last one-based request to collect")
    run(parser.parse_args())
