"""Local-only Places operator. This module does nothing on import.

An issued folder has prompts, code, the grammar and hashes. The reference
answers and scorer stay with the coordinator. Never retry a pending start.
"""
from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys

if not __package__:
    if not sys.flags.isolated or Path.cwd().resolve() != Path(__file__).resolve().parent:
        raise SystemExit("Use python -IB collect.py inside an issued reader folder.")
    sys.path.insert(0, str(Path.cwd()))

from experiments.relay.collect import RUNTIME, checked, cpu, fixed, line, now, store

N = 144
SCHEMA = "veritas-places-72-v1"
MODELS = {
    "S": ["SmolLM3 3B", "SmolLM3-Q4_K_M.gguf",
          "8334b850b7bd46238c16b0c550df2138f0889bf433809008cc17a8b05761863e"],
    "M": ["Qwen3 4B", "Qwen3-4B-Q4_K_M.gguf",
          "7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5"],
    "L": ["Qwen3 8B", "Qwen3-8B-Q4_K_M.gguf",
          "d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785"],
}
FILES = ("collect.py", "experiments/relay/collect.py", "experiments/gguf/local_reader.py",
         "experiments/constrained/constrained.py", "experiments/constrained/reply.gbnf")


def stamp(value):
    if type(value) is not str:
        raise ValueError("use a UTC timestamp")
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo != timezone.utc or parsed.isoformat() != value:
        raise ValueError("noncanonical timestamp")
    return parsed


def records(data, requests):
    """Read an exact completed prefix. A partial write or unresolved attempt halts collection."""
    rows = data.splitlines(keepends=True)
    if len(rows) % 2 or len(rows) > 2 * len(requests):
        raise ValueError("unresolved or extra attempt")
    result = []
    previous = None
    for i, (start, end) in enumerate(zip(rows[::2], rows[1::2], strict=True)):
        a, b = json.loads(start), json.loads(end)
        expected = requests[i]
        if (type(a) is not dict or type(b) is not dict or line(a) != start or line(b) != end
                or set(a) != {"begin", "pin", "at"} or set(b) != {"end", "at", "output", "finish", "tokens"}
                or a["begin"] != expected["id"] or b["end"] != a["begin"]
                or a["pin"] != expected["prompt_sha256"] or type(b["output"]) is not str
                or type(b["tokens"]) is not int or not 0 <= b["tokens"] <= cpu.MAX_NEXT
                or b["finish"] not in ("stop", "length")
                or (b["finish"] == "length" and b["tokens"] != cpu.MAX_NEXT)):
            raise ValueError("damaged or out-of-order attempt")
        first, last = stamp(a["at"]), stamp(b["at"])
        if last < first or (previous is not None and first < previous):
            raise ValueError("timer reversed")
        result.append((a, b))
        previous = last
    return result


def inputs(root, pin):
    plan = json.loads(checked(root / "plan.json", pin))
    if (plan["schema"] != SCHEMA or plan["models"] != MODELS or plan["runtime_sha256"] != RUNTIME
            or set(plan["operator"]) != set(FILES)):
        raise ValueError("unexpected registration")
    for path in FILES:
        checked(root / path, plan["operator"][path])
    prompts = checked(root / "requests.jsonl", plan["requests_sha256"])
    requests = [json.loads(v) for v in prompts.splitlines()]
    if len(requests) != N or len({r["id"] for r in requests}) != N:
        raise ValueError("missing or duplicate prompt")
    for r in requests:
        if (set(r) != {"prompt", "prompt_sha256", "id"}
                or sha256(r["prompt"].encode()).hexdigest() != r["prompt_sha256"]
                or r["id"] != "p-" + r["prompt_sha256"][:32]):
            raise ValueError("prompt changed")
    return requests


def receipt(code, pin):
    _, filename, digest = MODELS[code]
    return dict(model=code, file=filename, sha256=digest, runtime=RUNTIME, count=N, plan=pin)


def complete(model, prompt):
    """Preserve the finish reason as well as the verbatim text, including truncated replies."""
    from llama_cpp import LlamaGrammar
    grammar = LlamaGrammar.from_string(fixed.GRAMMAR.read_text(encoding="utf-8"), verbose=False)
    result = model.create_completion(
        prompt=cpu.frame(model, prompt), max_tokens=cpu.MAX_NEXT, temperature=0.0, top_p=1.0,
        top_k=0, min_p=0.0, repeat_penalty=1.0, seed=1701, stop=[], echo=False, stream=False,
        grammar=grammar)
    choice, = result["choices"]
    return dict(output=choice["text"], finish=choice["finish_reason"], tokens=result["usage"]["completion_tokens"])


def window(journal, requests, through):
    if through == 1 and journal is None:
        return range(1)
    if not journal:
        raise ValueError("begin once with --through 1 in a fresh folder")
    offset = len(records(journal, requests))
    if type(through) is not int or not 0 < offset < through <= len(requests):
        raise ValueError("choose a new end position after the last completed attempt")
    return range(offset, through)


def run(args):
    root = Path.cwd()
    requests = inputs(root, args.plan)
    proof = receipt(args.model, args.plan)
    if cpu.file_sha256(args.weights) != proof["sha256"] or cpu.runtime_identity() != RUNTIME:
        raise ValueError("different model or runtime")
    inspection, journal = root / "inspection.json", root / "journal.jsonl"
    lock = root / ".collecting"
    lock.mkdir()
    try:
        if args.inspect:
            if journal.exists() or inspection.exists():
                raise ValueError("preflight needs a new reader folder")
            with closing(cpu.open_local(args.weights)) as model:
                fixed.inspect_model(model, requests)
            with inspection.open("xb") as file:
                store(file, proof)
            print(args.model, "all frames checked, no generation", flush=True)
            return
        if inspection.is_symlink() or inspection.read_bytes() != line(proof) or journal.is_symlink():
            raise ValueError("invalid inspection or journal")
        block = window(journal.read_bytes() if journal.exists() else None, requests, args.through)
        with journal.open("ab" if block.start else "xb") as file:
            for index in block:
                req = requests[index]
                with closing(cpu.open_local(args.weights)) as model:
                    store(file, dict(begin=req["id"], pin=req["prompt_sha256"], at=now()))
                    answer = complete(model, req["prompt"])
                    store(file, dict(end=req["id"], at=now(), **answer))
                records(journal.read_bytes(), requests)
                print(now(), args.model, index + 1, "of", N, flush=True)
    finally:
        lock.rmdir()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("model", choices=MODELS)
    cli.add_argument("--weights", type=Path, required=True)
    cli.add_argument("--plan", required=True, help="independently verified SHA-256 of plan.json")
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--inspect", action="store_true")
    action.add_argument("--through", type=int, help="last one-based attempt, start at 1")
    run(cli.parse_args())
