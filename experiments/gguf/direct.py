"""Separate, single-reader check on the 20 public gauge corrections."""

import argparse
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import sys

if __package__:
    from . import local_reader as cpu
else:
    if not sys.flags.isolated or Path.cwd().resolve() != Path(__file__).resolve().parent:
        raise SystemExit("Use python -IB direct.py inside the issued reader folder.")
    sys.path.insert(0, str(Path.cwd()))
    import local_reader as cpu

REQUESTS = "8d68045587aa61be980198fd0d3c92ca7b45d762d6ef8ef53cf926e9ffa0140e"
TEMPLATE = "a55ee1b1660128b7098723e0abcd92caa0788061051c62d51cbe87d9cf1974d8"
# Qwen/Qwen3-1.7B, tokenizer_config.json, add_generation_prompt=True,
# enable_thinking=False, one user message and no tools or system prompt.
SUFFIX = b"<think>\n\n</think>\n\n"


def system():
    spec = cpu.specification("qwen")
    spec["interface"] = "llama-cpp-python 0.3.38 CPU Qwen3 single user non-thinking"
    spec["parameters"].update(loader_sha256=spec["parameters"]["adapter_sha256"],
                              adapter_sha256=cpu.file_sha256(Path(__file__)),
                              template_sha256=TEMPLATE, enable_thinking=False,
                              reasoning_effort="off", formatting="Qwen3 non-thinking")
    return spec


def prepare(out):
    from tools import assign, package_operator
    from veritas import study_plan
    from veritas.cli import _new_output
    from veritas.protocol import Study, suites

    study = Study.create(suites("challenge"))
    if study.packet.sha256 != REQUESTS:
        raise ValueError("unexpected challenge inputs")
    with _new_output(out) as dest:
        plan = study_plan.write(dest, study_plan.create(study, [system()], [], None))
        reader = dest / "reader"
        files = package_operator.runtime()
        for module in (Path(__file__), Path(cpu.__file__)):
            files[module.name] = module.read_bytes()
        for name, data in files.items():
            path = reader / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        assignment = assign.issue(study, dest / "plan.json", plan, 1, reader / "assignment")
    return plan, assignment


def frame(model, prompt):
    tokens = cpu.frame(model, prompt) + model.tokenize(SUFFIX, add_bos=False, special=True)
    expected = cpu.START + b"user\n" + prompt.encode() + cpu.END + b"\n" + cpu.START + b"assistant\n" + SUFFIX
    if (model.detokenize(tokens, special=True) != expected
            or tokens != model.tokenize(expected, add_bos=False, special=True)
            or len(tokens) + cpu.MAX_NEXT > cpu.CONTEXT):
        raise ValueError("unexpected Qwen3 framing or context size")
    return tokens


def operate(args):
    from tools import assigned_reader
    from veritas.protocol import Requests

    assignment = Path("assignment")
    spec = dict(system(), date=datetime.now(timezone.utc).date().isoformat())
    options = dict(system=spec, expected_sha256=args.sha256)
    ready = assigned_reader.preflight(assignment, **options)
    if (ready.reader, ready.count, ready.requests_sha256) != (1, 20, REQUESTS):
        raise ValueError("different reader or packet")
    cpu.verify_weights("qwen", args.weights)
    runtime = cpu.runtime_identity()
    if args.inspect:
        with closing(cpu.open_local(args.weights)) as model:
            for request in Requests.load(assignment / "Reader.zip").records:
                frame(model, request["prompt"])
        print("Verified 20 inputs without generation. Runtime SHA-256", runtime)
        return
    if args.collect != runtime:
        raise ValueError("provide the inspected runtime digest")

    def reply(prompt):
        with closing(cpu.open_local(args.weights)) as model:
            completion = model.create_completion(
                prompt=frame(model, prompt), max_tokens=cpu.MAX_NEXT, temperature=0.0, top_p=1.0,
                top_k=0, min_p=0.0, repeat_penalty=1.0, seed=1701, stop=[], echo=False, stream=False)
            choice, = completion["choices"]
            return choice["text"]

    result = assigned_reader.run(assignment, "private", reply, **options)
    print("Recorded", result.recorded, "of", result.total)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    if __package__:
        parser.add_argument("--prepare", type=Path, required=True)
        print("Plan and assignment SHA-256", *prepare(parser.parse_args().prepare), sep="\n")
    else:
        parser.add_argument("--sha256", required=True, help="independently retained assignment digest")
        parser.add_argument("--weights", type=Path, required=True)
        mode = parser.add_mutually_exclusive_group(required=True)
        mode.add_argument("--inspect", action="store_true")
        mode.add_argument("--collect", metavar="RUNTIME_SHA256")
        operate(parser.parse_args())
