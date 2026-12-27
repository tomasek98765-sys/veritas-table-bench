"""Isolated CPU collector for two pinned, public Qwen2.5 Instruct Q8_0 files.

The actual tokenizer, runtime checks, single-turn framing, constrained
decoding and generation are the same functions as the original study.
The operator has a public prompt packet and no reference labels.
"""
from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

if not __package__:
    if not sys.flags.isolated or Path.cwd().resolve() != Path(__file__).resolve().parent:
        raise SystemExit("Run python -IB reader.py inside an issued reader directory.")
    sys.path.insert(0, str(Path.cwd()))

from experiments.constrained import constrained as fixed
from experiments.gguf import local_reader as cpu

MODELS = {
    "small": ("qwen2.5-0.5b-instruct-q8_0.gguf", "ca59ca7f13d0e15a8cfa77bd17e65d24f6844b554a7b6c12e07a5f89ff76844e"),
    "large": ("qwen2.5-1.5b-instruct-q8_0.gguf", "d7efb072e7724d25048a4fda0a3e10b04bdef5d06b1403a1c93bd9f1240a63c8"),
}


def system(key):
    """Use the registered CPU settings for both model sizes. Register the new dispatcher as well."""
    filename, sha = MODELS[key]
    spec = fixed.system("qwen")
    spec.update(model=filename, revision="sha256=" + sha)
    spec["parameters"]["dispatcher_sha256"] = cpu.file_sha256(Path(__file__))
    return spec


def verify_weights(key, path):
    if path is None or cpu.file_sha256(path) != MODELS[key][1]:
        raise ValueError("the local GGUF must match the pinned model")


def run(opts):
    from tools import assigned_reader
    from veritas.protocol import Requests, encoded

    assignment, work = Path("assignment"), Path("private")
    key = opts.model
    date = datetime.now(timezone.utc).date().isoformat()
    if opts.resume:
        date = json.loads((work / "collection/session.json").read_bytes())["system"]["date"]
    spec = system(key)
    args = dict(system=dict(spec, date=date), expected_sha256=opts.sha256)
    ready = assigned_reader.preflight(assignment, **args)
    expected = (tuple(MODELS).index(key) + 1, 48, cpu.TASK)
    if (ready.reader, ready.count, ready.requests_sha256) != expected:
        raise ValueError("different reader, request count or packet")
    if opts.check:
        print("Verified assignment and packet. No weights loaded.")
        return
    verify_weights(key, opts.weights)
    runtime = cpu.runtime_identity()
    inspection = Path("inspection.json")
    proof = encoded(dict(runtime_sha256=runtime, assignment_sha256=opts.sha256,
                         plan_sha256=ready.plan_sha256, system=spec)) + b"\n"
    if opts.inspect:
        with closing(cpu.open_local(opts.weights)) as model:
            fixed.inspect_model(model, Requests.load(assignment / "Reader.zip").records)
        with inspection.open("xb") as file:
            file.write(proof)
        print("Verified 48 frames, grammar and weights. No generation. Runtime SHA-256", runtime)
        return
    if opts.runtime_sha256 != runtime or inspection.read_bytes() != proof:
        raise ValueError("runtime and model must match the inspection")
    if opts.resume:
        progress = assigned_reader.inspect(assignment, work, **args)
        if progress.pending or not 0 < progress.recorded < progress.total:
            raise ValueError("only a clean, incomplete journal can be resumed")
        count = progress.recorded
    elif work.exists() or work.is_symlink():
        raise ValueError("the first attempt requires an unused workspace")
    else:
        count = 0

    from llama_cpp import LlamaGrammar

    def reply(prompt):
        nonlocal count
        count += 1
        print(datetime.now(timezone.utc).isoformat(), key, count, "of", ready.count, flush=True)
        grammar = LlamaGrammar.from_string(fixed.GRAMMAR.read_text(encoding="utf-8"), verbose=False)
        with closing(cpu.open_local(opts.weights)) as model:
            return fixed.one(model, prompt, grammar)

    done = assigned_reader.run(assignment, work, reply, limit=1 if opts.first else None,
                               resume=opts.resume, **args)
    print(datetime.now(timezone.utc).isoformat(), "Recorded", done.recorded, "of", done.total)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--sha256", required=True, help="published assignment SHA-256")
    parser.add_argument("--weights", type=Path)
    parser.add_argument("--runtime-sha256")
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ("check", "inspect", "first", "resume"):
        mode.add_argument("--" + name, action="store_true")
    run(parser.parse_args())
