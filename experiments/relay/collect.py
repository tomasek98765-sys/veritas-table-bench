"""Single-use CPU reader for one issued Relay folder. Never load a scoring key."""
from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

if not __package__:
    if not sys.flags.isolated or Path.cwd().resolve() != Path(__file__).resolve().parent:
        raise SystemExit("Use python -IB collect.py inside an issued reader folder.")
    sys.path.insert(0, str(Path.cwd()))

from experiments.constrained import constrained as fixed
from experiments.gguf import local_reader as cpu

RUNTIME = "c62fb33c90a3831a9fd5a30f050d58f298c8cdbd2862a476375e83047bfac5dc"
MODELS = {
    "A": ["Qwen2.5 0.5B Instruct", "qwen2.5-0.5b-instruct-q8_0.gguf",
          "ca59ca7f13d0e15a8cfa77bd17e65d24f6844b554a7b6c12e07a5f89ff76844e"],
    "B": ["Qwen2.5 1.5B Instruct", "qwen2.5-1.5b-instruct-q8_0.gguf",
          "d7efb072e7724d25048a4fda0a3e10b04bdef5d06b1403a1c93bd9f1240a63c8"],
    "C": ["Qwen3 0.6B", "Qwen3-0.6B-Q8_0.gguf",
          "9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031"],
    "D": ["Qwen3 1.7B", "Qwen3-1.7B-Q8_0.gguf",
          "061b54daade076b5d3362dac252678d17da8c68f07560be70818cace6590cb1a"],
    "E": ["SmolLM2 360M Instruct", "smollm2-360m-instruct-q8_0.gguf",
          "48ab3034d0dd401fbc721eb1df3217902fee7dab9078992d66431f09b7750201"],
}


def line(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def now():
    return datetime.now(timezone.utc).isoformat()


def store(file, data):
    file.write(line(data))
    file.flush()
    os.fsync(file.fileno())


def checked(path, expected):
    if cpu.file_sha256(path) != expected:
        raise ValueError("input does not match the registration")
    return path.read_bytes()


def run(args):
    opts = json.loads(checked(Path("plan.json"), args.plan))
    if opts["models"] != MODELS or opts["runtime_sha256"] != RUNTIME:
        raise ValueError("model selection differs")
    for path, pin in opts["code"].items():
        checked(Path(path), pin)
    requests = [json.loads(row) for row in checked(Path("requests.jsonl"), opts["requests_sha256"]).splitlines()]
    if len(requests) != 96 or len({r["id"] for r in requests}) != 96:
        raise ValueError("incomplete requests")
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
        raise ValueError("inspection changed")
    if args.first:
        mode = "xb"
        offset = 0
    else:
        raw = journal.read_bytes().splitlines(keepends=True)
        if not raw or len(raw) % 2 or len(raw) >= 192:
            raise ValueError("resume only an intact, incomplete run with no pending attempt")
        offset = len(raw) // 2
        for i in range(offset):
            request = requests[i]
            start, result = [json.loads(v) for v in raw[i*2:i*2+2]]
            if (start.get("begin") != request["id"] or start.get("pin") != request["prompt_sha256"]
                    or result.get("end") != request["id"] or type(result.get("output")) is not str
                    or line(start) + line(result) != b"".join(raw[2*i:2*i+2])):
                raise ValueError("invalid journal")
        mode = "ab"
    from llama_cpp import LlamaGrammar
    with journal.open(mode) as file:
        for index in range(offset, 1 if args.first else len(requests)):
            sample = requests[index]
            question = sample["prompt"]
            if sha256(question.encode()).hexdigest() != sample["prompt_sha256"]:
                raise ValueError("changed request")
            grammar = LlamaGrammar.from_string(fixed.GRAMMAR.read_text(encoding="utf-8"), verbose=False)
            with closing(cpu.open_local(args.weights)) as model:
                store(file, dict(begin=sample["id"], pin=sample["prompt_sha256"], at=now()))
                output = fixed.one(model, question, grammar)
                store(file, dict(end=sample["id"], output=output, at=now()))
            print(now(), args.model, index+1, "of", len(requests), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--plan", required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    for option in ("inspect", "first", "resume"):
        action.add_argument("--" + option, action="store_true")
    run(parser.parse_args())
