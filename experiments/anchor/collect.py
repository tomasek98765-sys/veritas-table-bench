"""Anchor-72 CPU operator. Run in an isolated reader folder with verified local files."""
from __future__ import annotations

import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sys

if not __package__:
    if not sys.flags.isolated or Path.cwd().resolve() != Path(__file__).resolve().parent:
        raise SystemExit("Use python -IB collect.py inside an issued reader folder.")
    sys.path.insert(0, str(Path.cwd()))

from experiments.relay.collect import MODELS, RUNTIME, checked, cpu, fixed, line, now, store

N = 144


def prefix(data: bytes, requests: list[dict]) -> int:
    lines = data.splitlines(keepends=True)
    if len(lines) % 2 or len(lines) > 2 * len(requests):
        raise ValueError("unresolved or extra attempt")
    for n in range(0, len(lines), 2):
        a, b = [json.loads(v) for v in lines[n:n + 2]]
        record = requests[n // 2]
        if (set(a) != {"begin", "pin", "at"} or set(b) != {"end", "at", "output"}
                or a["begin"] != record["id"] or a["pin"] != record["prompt_sha256"]
                or b["end"] != record["id"] or type(b["output"]) is not str
                or line(a) + line(b) != b"".join(lines[n:n + 2])):
            raise ValueError("damaged or out-of-order attempt")
    return len(lines) // 2


def run(args):
    opts = json.loads(checked(Path("plan.json"), args.plan))
    if opts["models"] != MODELS or opts["runtime_sha256"] != RUNTIME:
        raise ValueError("unexpected reader configuration")
    for path, pin in opts["operator"].items():
        checked(Path(path), pin)
    requests = [json.loads(r) for r in checked(Path("requests.jsonl"), opts["requests_sha256"]).splitlines()]
    if len(requests) != N or len({r["id"] for r in requests}) != N:
        raise ValueError("invalid study size")
    for r in requests:
        if set(r) != {"prompt", "prompt_sha256", "id"} or sha256(r["prompt"].encode()).hexdigest() != r["prompt_sha256"]:
            raise ValueError("changed request")
    name, filename, pin = MODELS[args.model]
    if cpu.runtime_identity() != RUNTIME or cpu.file_sha256(args.weights) != pin:
        raise ValueError("runtime or model changed")
    receipt = dict(model=args.model, file=filename, sha256=pin, plan=args.plan,
                   runtime=RUNTIME, count=len(requests))
    inspection, journal = Path("inspection.json"), Path("journal.jsonl")
    if args.inspect:
        if inspection.exists() or journal.exists():
            raise ValueError("use a new folder for preflight")
        with closing(cpu.open_local(args.weights)) as model:
            fixed.inspect_model(model, requests)
        with inspection.open("xb") as file:
            store(file, receipt)
        print(name, "passed inspection", flush=True)
        return
    if inspection.read_bytes() != line(receipt):
        raise ValueError("missing or changed inspection")
    from llama_cpp import LlamaGrammar
    # Exclusive guard for simultaneous operators. Preserve the journal on every exit.
    lock = Path(".collecting")
    lock.mkdir()
    try:
        if args.first:
            mode, offset, stop = "xb", 0, 1
        else:
            offset = prefix(journal.read_bytes(), requests)
            if not 0 < offset < N:
                raise ValueError("resume requires a clean incomplete log")
            mode, stop = "ab", N
        with journal.open(mode) as file:
            for index in range(offset, stop):
                req = requests[index]
                grammar = LlamaGrammar.from_string(fixed.GRAMMAR.read_text(encoding="utf-8"), verbose=False)
                with closing(cpu.open_local(args.weights)) as model:
                    store(file, dict(begin=req["id"], pin=req["prompt_sha256"], at=now()))
                    output = fixed.one(model, req["prompt"], grammar)
                    store(file, dict(end=req["id"], output=output, at=now()))
                print(now(), args.model, index + 1, "of", N, flush=True)
    finally:
        lock.rmdir()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--plan", required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    for option in ("inspect", "first", "resume"):
        action.add_argument("--" + option, action="store_true")
    run(parser.parse_args())
