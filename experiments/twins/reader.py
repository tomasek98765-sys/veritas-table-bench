"""Collect exactly one CPU response per Twins request in an issued folder.

Use the same pinned grammar, frame and native collector as the earlier
Signal study. Do not copy the question generator or any reference file.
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

PACKET = "a3e85f579518ccbe70cbfe7e0fd21f439d64554cd34b5b2cbde20a44719090f3"
COUNT = 72
# Compare sizes within each family. Record which repository supplied each file.
MODELS = {
    "compact": ("Qwen", "Qwen3-0.6B-Q8_0.gguf",
                "9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031"),
    "standard": cpu.MODELS["qwen"],
    "tiny": ("bartowski", "SmolLM2-135M-Instruct-Q8_0.gguf",
             "5a1395716f7913741cc51d98581b9b1228d80987a9f7d3664106742eb06bba83"),
    "smol": ("HuggingFaceTB", "smollm2-360m-instruct-q8_0.gguf",
             "48ab3034d0dd401fbc721eb1df3217902fee7dab9078992d66431f09b7750201"),
}


def system(key):
    provider, filename, sha = MODELS[key]
    spec = fixed.system("qwen")
    spec.update(provider=provider, model=filename, revision="sha256=" + sha)
    spec["parameters"]["dispatcher_sha256"] = cpu.file_sha256(Path(__file__))
    return spec


def verify_weights(key, path):
    if path is None or cpu.file_sha256(path) != MODELS[key][2]:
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
    expected = (tuple(MODELS).index(key) + 1, COUNT, PACKET)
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
        print(f"Verified {COUNT} frames, grammar and weights. No generation. Runtime SHA-256", runtime)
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
