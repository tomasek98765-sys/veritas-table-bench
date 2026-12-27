"""CPU-only collector. Use a fresh issued workspace. No remote calls or answer key."""
from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

if __package__:
    from experiments.gguf import local_reader as cpu
else:
    if not sys.flags.isolated or Path.cwd().resolve() != Path(__file__).resolve().parent:
        raise SystemExit("Run python -IB constrained.py from an issued reader folder.")
    sys.path.insert(0, str(Path.cwd()))
    import local_reader as cpu

GRAMMAR = Path(__file__).with_name("reply.gbnf")


def system(kind):
    spec = cpu.specification(kind)
    spec["interface"] = f"llama-cpp-python {cpu.RUNTIME} CPU ChatML with fixed reply grammar v1"
    params = spec["parameters"]
    params.update(loader_sha256=params["adapter_sha256"], adapter_sha256=cpu.file_sha256(Path(__file__)),
                  grammar_sha256=cpu.file_sha256(GRAMMAR), sampling="greedy with GBNF")
    return spec


def inspect_model(model, records):
    import llama_cpp

    for record in records:
        cpu.frame(model, record["prompt"])
    # The high-level wrapper defers parsing until generation. Ask the same pinned
    # native library to parse the grammar now, without generating a single token.
    sampler = llama_cpp.llama_sampler_init_grammar(model._model.vocab, GRAMMAR.read_bytes(), b"root")
    if not sampler:
        raise ValueError("the installed runtime rejected the grammar")
    llama_cpp.llama_sampler_free(sampler)


def one(model, prompt, grammar):
    result = model.create_completion(
        prompt=cpu.frame(model, prompt), max_tokens=cpu.MAX_NEXT, temperature=0.0, top_p=1.0,
        top_k=0, min_p=0.0, repeat_penalty=1.0, seed=1701, stop=[], echo=False, stream=False,
        grammar=grammar)
    choice, = result["choices"]
    if not isinstance(choice["text"], str):
        raise ValueError("no text returned, preserve the pending attempt")
    return choice["text"]


def run(opts):
    from tools import assigned_reader
    from veritas.protocol import Requests

    assignment, work = Path("assignment"), Path("private")
    date = datetime.now(timezone.utc).date().isoformat()
    if opts.resume:
        date = json.loads((work / "collection/session.json").read_bytes())["system"]["date"]
    spec = dict(system(opts.model), date=date)
    args = dict(system=spec, expected_sha256=opts.sha256)
    ready = assigned_reader.preflight(assignment, **args)
    if (ready.reader, ready.count, ready.requests_sha256) != (tuple(cpu.MODELS).index(opts.model)+1, 48, cpu.TASK):
        raise ValueError("different reader or request packet")
    if opts.check:
        return
    if opts.weights is None:
        raise ValueError("provide a verified local model file")
    cpu.verify_weights(opts.model, opts.weights)
    runtime = cpu.runtime_identity()
    inspection = Path("inspection.json")
    proof = dict(runtime_sha256=runtime, assignment_sha256=opts.sha256, plan_sha256=ready.plan_sha256,
                 system=system(opts.model))
    if opts.inspect:
        with closing(cpu.open_local(opts.weights)) as model:
            inspect_model(model, Requests.load(assignment / "Reader.zip").records)
        with inspection.open("xb") as file:
            file.write(json.dumps(proof, sort_keys=True).encode()+b"\n")
        print("Verified 48 frames, grammar and weights. No generation. Runtime SHA-256", runtime)
        return
    if opts.runtime_sha256 != runtime or json.loads(inspection.read_bytes()) != proof:
        raise ValueError("the runtime and inspection must match")
    if opts.resume:
        progress = assigned_reader.inspect(assignment, work, **args)
        if progress.pending or not 0 < progress.recorded < progress.total:
            raise ValueError("resume requires a clean incomplete log with no pending call")
        count = progress.recorded
    elif work.exists() or work.is_symlink():
        raise ValueError("the first attempt requires an unused workspace")
    else:
        count = 0

    from llama_cpp import LlamaGrammar

    def reply(prompt):
        nonlocal count
        count += 1
        print(datetime.now(timezone.utc).isoformat(), opts.model, count, "of", ready.count, flush=True)
        grammar = LlamaGrammar.from_string(GRAMMAR.read_text(encoding="utf-8"), verbose=False)
        with closing(cpu.open_local(opts.weights)) as model:
            return one(model, prompt, grammar)

    done = assigned_reader.run(assignment, work, reply, limit=1 if opts.first else None,
                               resume=opts.resume, **args)
    print(datetime.now(timezone.utc).isoformat(), "Recorded", done.recorded, "of", done.total)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("model", choices=cpu.MODELS)
    parser.add_argument("--sha256", required=True, help="published assignment SHA-256")
    parser.add_argument("--weights", type=Path)
    parser.add_argument("--runtime-sha256")
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ("check", "inspect", "first", "resume"):
        mode.add_argument("--"+name, action="store_true")
    run(parser.parse_args())
