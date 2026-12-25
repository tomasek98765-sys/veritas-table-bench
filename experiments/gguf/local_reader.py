"""Prospective CPU collection for two specific local GGUF files. No downloads or remote calls.

The --check mode validates only the assignment. --inspect also verifies an
already installed runtime and the local GGUF bytes. Only --first and --resume
perform inference. This script is copied into each trusted reader directory.
"""

from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from importlib import metadata
import json
from pathlib import Path
import platform
import sys

RUNTIME = "0.3.38"
CONTEXT = 4096
MAX_NEXT = 256
THREADS = 2
TASK = "cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f"
MODELS = {
    "qwen": ("Qwen", "Qwen3-1.7B-Q8_0.gguf",
             "061b54daade076b5d3362dac252678d17da8c68f07560be70818cace6590cb1a"),
    "smol": ("ggml-org", "SmolLM3-Q4_K_M.gguf",
             "8334b850b7bd46238c16b0c550df2138f0889bf433809008cc17a8b05761863e"),
}
START = b"<|im_start|>"
END = b"<|im_end|>"


def file_sha256(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"expected a regular file for {path.name}")
    h = sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(2**20):
            h.update(chunk)
    return h.hexdigest()


def specification(kind):
    provider, filename, revision = MODELS[kind]
    return dict(provider=provider, model=filename, revision="sha256=" + revision,
                interface=f"llama-cpp-python {RUNTIME} CPU single user ChatML v1",
                exposure="public", kind="generative",
                conditions=dict(fresh_context=True, attempts=1, tools=False, extra_instructions=False, edited=False),
                parameters=dict(temperature=0.0, top_p=1.0, top_k=0, min_p=0.0, repeat_penalty=1.0,
                                max_output_tokens=MAX_NEXT, seed=1701, reasoning_effort="not-applicable",
                                threads=THREADS, context_size=CONTEXT, batch=256, gpu_layers=0,
                                adapter_sha256=file_sha256(Path(__file__)), formatting="ChatML roles only",
                                stop="native end or budget", sampling="greedy"))


def runtime_identity():
    """Pin package code and native libraries plus platform. Does not inspect any account."""
    dist = metadata.distribution("llama-cpp-python")
    if dist.version != RUNTIME:
        raise ValueError(f"expected llama-cpp-python {RUNTIME}")
    files = {}
    for name in dist.files or []:
        if (name.parts[0] != "llama_cpp" or ".." in name.parts
                or not (name.suffix in {".py", ".so", ".dylib", ".dll", ".pyd"} or ".so." in name.name)):
            continue
        path = Path(dist.locate_file(name))
        files[name.as_posix()] = file_sha256(path)
    if "llama_cpp/llama.py" not in files or not any(not f.endswith(".py") for f in files):
        raise ValueError("expected a complete installation including native libraries")
    identity = [dist.version, platform.system(), platform.machine(), platform.python_version(), files]
    return sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def verify_weights(kind, weights):
    if file_sha256(weights) != MODELS[kind][2]:
        raise ValueError("local GGUF digest differs from the registered model")


def frame(llm, prompt):
    """Use exactly one user message. Parse role tokens only outside the supplied data."""
    def tokenize(data, special=False):
        return llm.tokenize(data, add_bos=False, special=special)

    start, end = tokenize(START, True), tokenize(END, True)
    if len(start) != 1 or len(end) != 1 or start == end:
        raise ValueError("incompatible ChatML delimiters")
    text = prompt.encode("utf-8")
    user = tokenize(text)
    if start[0] in user or end[0] in user:
        raise ValueError("role token inside the payload")
    tokens = start + tokenize(b"user\n") + user + end + tokenize(b"\n") + start + tokenize(b"assistant\n")
    expected = START + b"user\n" + text + END + b"\n" + START + b"assistant\n"
    if llm.detokenize(tokens, special=True) != expected:
        raise ValueError("tokenizer changed the message or its role boundaries")
    if len(tokens) + MAX_NEXT > CONTEXT:
        raise ValueError("request exceeds the registered context budget")
    return tokens


def one(llm, prompt):
    tokens = frame(llm, prompt)
    answer = llm.create_completion(
        prompt=tokens, max_tokens=MAX_NEXT, temperature=0.0, top_p=1.0, top_k=0, min_p=0.0,
        repeat_penalty=1.0, seed=1701, stop=[], echo=False, stream=False,
    )
    choice, = answer["choices"]
    if not isinstance(choice["text"], str):
        raise ValueError("unexpected completion response, inspect the recorded pending attempt")
    return choice["text"]


def open_local(weights):
    from llama_cpp import Llama

    return Llama(model_path=str(weights), n_gpu_layers=0, n_ctx=CONTEXT, n_batch=256, n_ubatch=256,
                 n_threads=THREADS, n_threads_batch=THREADS, seed=1701, verbose=False)


def run(opts):
    from tools import assigned_reader
    from veritas.protocol import Requests

    assignment = Path("assignment")
    work = Path("private")
    today = datetime.now(timezone.utc).date().isoformat()
    if opts.resume:
        saved = json.loads((work / "collection/session.json").read_bytes())
        today = saved["system"]["date"]
    system = dict(specification(opts.model), date=today)
    args = dict(system=system, expected_sha256=opts.sha256)
    ready = assigned_reader.preflight(assignment, **args)
    if (ready.reader != tuple(MODELS).index(opts.model) + 1 or ready.count != 48
            or ready.requests_sha256 != TASK):
        raise ValueError("wrong reader, count or public packet")
    if opts.check:
        print("Assignment verified. No runtime, weights or inference checked.")
        return
    if opts.weights is None:
        raise ValueError("supply an already approved local GGUF file")
    runtime = runtime_identity()
    verify_weights(opts.model, opts.weights)
    inspection = Path("inspection.json")
    verified = dict(assignment_sha256=opts.sha256, runtime_sha256=runtime, model=opts.model,
                    revision=system["revision"], count=ready.count, requests_sha256=ready.requests_sha256)
    if opts.inspect:
        with closing(open_local(opts.weights)) as llm:
            for item in Requests.load(assignment / "Reader.zip").records:
                frame(llm, item["prompt"])
        with inspection.open("xb") as file:
            file.write(json.dumps(verified, sort_keys=True).encode() + b"\n")
        print("Verified weights and 48 tokenizations. No generation.")
        print("Runtime SHA-256", runtime)
        return
    if opts.runtime_sha256 != runtime or json.loads(inspection.read_bytes()) != verified:
        raise ValueError("expected the runtime digest registered after both inspections")
    # Keep this receipt next to the attempt log. Never put it in the submission.
    info = Path("operator.json")
    proof = dict(runtime_sha256=runtime, assignment_sha256=opts.sha256, start_date=today,
                 adapter_sha256=system["parameters"]["adapter_sha256"], model=opts.model,
                 revision=system["revision"], plan_sha256=ready.plan_sha256)
    if opts.resume:
        if json.loads(info.read_bytes()) != proof:
            raise ValueError("operator identity changed")
        progress = assigned_reader.inspect(assignment, work, **args)
        if progress.pending or not progress.recorded or progress.recorded == progress.total:
            raise ValueError("pending, unstarted or completed run. Do not reissue a call.")
    else:
        if work.exists() or work.is_symlink():
            raise ValueError("existing reader workspace")
        with info.open("xb") as file:
            file.write(json.dumps(proof, sort_keys=True).encode() + b"\n")

    def reply(prompt):
        # Allocate a fresh KV cache and sampling state for every request.
        with closing(open_local(opts.weights)) as llm:
            return one(llm, prompt)

    status = assigned_reader.run(assignment, work, reply, limit=1 if opts.first else None,
                                 resume=opts.resume, **args)
    print("Attempts saved", status.recorded, "of", status.total)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--sha256", required=True, help="assignment digest from the evaluator")
    parser.add_argument("--weights", type=Path)
    parser.add_argument("--runtime-sha256", help="same reviewed build on both readers")
    action = parser.add_mutually_exclusive_group(required=True)
    for flag in ("check", "inspect", "first", "resume"):
        action.add_argument("--" + flag, action="store_true")
    opts = parser.parse_args()
    if not sys.flags.isolated or Path.cwd().resolve() != Path(__file__).resolve().parent:
        parser.error("run from an issued folder using python -IB local_reader.py")
    sys.path.insert(0, str(Path.cwd()))
    try:
        run(opts)
    except (ValueError, OSError, ImportError, metadata.PackageNotFoundError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
