"""Prepare a local /v1/responses Batch file without a key, network connection or API call.

Use a separately verified assignment, or a known packet and an undated system plan.
Only input.jsonl has request bodies. Keep prepared.json and the original records private.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from veritas.cli import _new_output
from veritas.protocol import MAX_BYTES, Requests, digest, encoded, object_from, read_file
from veritas.submission import validate_system

from . import assigned_reader

GENERATED = ("temperature", "top_p", "max_output_tokens", "reasoning_effort")
INTERFACE = "OpenAI Batch Responses"
MAX_REQUESTS = 50_000


def validate_declaration(system, *, planning=False):
    validate_system(system, planning=planning)
    if (system["kind"] != "generative" or system["interface"] != INTERFACE
            or system["provider"] != "OpenAI"):
        raise ValueError("expected an OpenAI Batch Responses declaration")
    settings = system["parameters"]
    if set(settings) != {*GENERATED, "seed"} or settings["seed"] not in (None, "not-applicable"):
        raise ValueError("use the five documented generation settings and an unreported or inapplicable seed")


def render(packet, system):
    """Emit only the fixed prompt, its public ID and the explicitly declared request options."""
    validate_declaration(system, planning=True)
    if len(packet.records) > MAX_REQUESTS:
        raise ValueError("too many requests for one Batch file")
    if any(c.isspace() for c in system["model"]):
        raise ValueError("expected a model identifier without spaces")
    body = dict(model=system["model"], store=False)
    for name in GENERATED:
        val = system["parameters"][name]
        if val in (None, "not-applicable"):
            continue
        if name == "reasoning_effort":
            if val not in ("none", "minimal", "low", "medium", "high", "xhigh", "max"):
                raise ValueError("unsupported reasoning effort in this exporter")
            body["reasoning"] = {"effort": val}
        else:
            if name == "temperature" and val > 2:
                raise ValueError("temperature must be between 0 and 2")
            body[name] = val
    output = bytearray()
    for request in packet.records:
        row = dict(custom_id=request["id"], method="POST", url="/v1/responses",
                   body=dict(body, input=request["prompt"]))
        output.extend(encoded(row) + b"\n")
        if len(output) > MAX_BYTES:
            raise ValueError("batch input exceeds the 64 MiB supported by the importer")
    return bytes(output)


def preparation(packet, system, data):
    """The actual start date is recorded only at import. All other fields must match."""
    plan = {key: value for key, value in system.items() if key != "date"}
    record = dict(schema="veritas-batch-preparation-v1", requests_sha256=packet.sha256,
                  count=len(packet.records), system_plan_sha256=digest(encoded(plan) + b"\n"),
                  batch_input_sha256=digest(data))
    return encoded(record) + b"\n"


def _public(packet, expected, system_path):
    if not packet or not expected or not system_path:
        raise ValueError("provide --packet, --requests-sha256 and an undated --system together")
    task = Requests.load(Path(packet))
    if task.sha256 != expected:
        raise ValueError("packet differs from the separately supplied requests digest")
    raw = read_file(Path(system_path), 16384)
    try:
        system = object_from(raw.decode("utf-8"), "system plan")
    except (ValueError, RecursionError):
        raise ValueError("expected one strict UTF-8 JSON object for the system plan") from None
    if "date" in system:
        raise ValueError("omit the collection date in a plan. Record the actual date at import")
    if system.get("exposure") == "unseen":
        raise ValueError("use a verified assignment for a withheld study")
    return task, system


def prepare(out, *, packet=None, requests_sha256=None, system_path=None, assignment=None,
            assignment_sha256=None):
    if assignment is not None:
        if not assignment_sha256 or any(x is not None for x in (packet, requests_sha256, system_path)):
            raise ValueError("use only --assignment and its separately supplied --assignment-sha256")
        source = Path(assignment)
        assigned, _ = assigned_reader._load(source, assignment_sha256)
        task = Requests.load(source / "Reader.zip")
        if task.sha256 != assigned["requests_sha256"]:
            raise ValueError("reader task changed while preparing the input")
        system = assigned["system"]
    else:
        if assignment_sha256 is not None:
            raise ValueError("--assignment-sha256 requires --assignment")
        task, system = _public(packet, requests_sha256, system_path)
        source = Path(packet)
    if Path(out).resolve().is_relative_to(source.resolve()):
        raise ValueError("keep the prepared files outside the packet or assignment")
    data = render(task, system)
    record = preparation(task, system, data)
    with _new_output(Path(out)) as stage:
        for name, contents in (("input.jsonl", data), ("prepared.json", record)):
            path = stage / name
            path.write_bytes(contents)
            if read_file(path) != contents:
                raise ValueError("reopened preparation differs from the planned bytes")
    return len(task.records), digest(record)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--assignment", type=Path, help="directory with assignment.json and Reader.zip")
    source.add_argument("--packet", type=Path, help="known reader task ZIP or directory")
    parser.add_argument("--assignment-sha256", help="trusted digest of assignment.json")
    parser.add_argument("--requests-sha256", help="trusted digest of requests.jsonl for --packet")
    parser.add_argument("--system", dest="system_path", type=Path, help="undated system plan for --packet")
    parser.add_argument("--out", type=Path, required=True, help="new private output directory")
    args = parser.parse_args(argv)
    try:
        count, pin = prepare(**vars(args))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
    print(f"Prepared {count} local requests. No upload or API call. Check model support before use.")
    print("Preparation SHA-256", pin)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
