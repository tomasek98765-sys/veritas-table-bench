"""Verify the interrupted Qwen3 journals. No inference, grading or imputation."""
from __future__ import annotations

import json
from pathlib import Path

from experiments.constrained.verify import archived_clock
from experiments.gguf.prepare import FROZEN
from veritas import STUDY_VERSION
from veritas.protocol import PROTOCOL, Requests, digest, encoded, read_file
from .reader import system

ROOT = Path(__file__).resolve().parent
RECORDS = ROOT / "interrupted"
PLAN_COMMIT = "dc6b9bad70d3b8a8e87939df425e32583ce890c8"
PLAN = "32c930552e3f3e21cc6491e81aa9059252c15707843654eeacdb32d3f4a0fb23"
STATUS = "6c3cb669cc56dfd1b3b1fbbeae1dd9dd46f2a1056a85c45b76a8851e01a6946e"


def verify_prefix(packet: Requests, key: str, info: dict, data: bytes) -> dict:
    """Check all submitted bytes, then prove the position of the final reservation."""
    rows = data.splitlines(keepends=True)
    starts = list(map(archived_clock, info["starts_utc"]))
    reserved = info["pending"] is not None
    if (len(rows) != info["recorded"] or len(starts) != len(rows) + int(reserved) or
            len(starts) + info["not_started"] != len(packet.records) or not starts):
        raise ValueError("the interrupted counts do not describe an exact prefix")
    description = dict(schema="veritas-reader-v1", protocol=PROTOCOL, version=STUDY_VERSION,
                       system=dict(system(key), date=starts[0].date().isoformat()),
                       requests_sha256=packet.sha256, count=len(packet.records))
    tail = digest(encoded(description) + b"\n")
    if tail != info["session_sha256"]:
        raise ValueError("different reader, settings or session")
    for pos, request in enumerate(packet.records[:len(starts)]):
        uid = request["id"]
        marker = digest(tail.encode() + encoded([uid, request["prompt_sha256"]]))
        if pos == len(rows):
            if uid != info["pending"]:
                raise ValueError("the pending attempt is not next in the packet")
            tail = marker
            break
        line = rows[pos]
        row = json.loads(line)
        if (type(row.get("output")) is not str or line != encoded(dict(
                id=uid, prompt_sha256=request["prompt_sha256"], outcome="response", output=row["output"])) + b"\n"):
            raise ValueError("a saved first reply differs from its request")
        tail = digest(marker.encode() + line)
    if (marker != info["last_marker"] or tail != info["chain_tail"] or
            digest(data) != info["responses_sha256"]):
        raise ValueError("different interrupted journal")
    return dict(recorded=len(rows), pending=info["pending"], not_started=info["not_started"])


def inspect() -> dict:
    status = read_file(RECORDS / "status.json")
    record = json.loads(status)
    packet = Requests.load(FROZEN / "Signal-48.zip")
    pins = json.loads(read_file(ROOT / "planned/pins.json"))
    if (digest(status) != STATUS or digest(read_file(ROOT / "planned/plan.json")) != PLAN or
            record["plan_sha256"] != pins["plan"] or pins["plan"] != PLAN or
            record["plan_commit"] != PLAN_COMMIT or record["scored"] is not False or
            record["outcome"] != "interrupted_unresolved" or len(packet.records) != 48):
        raise ValueError("this record must remain incomplete and unscored")
    result = {}
    first = [archived_clock(record["plan_verified_utc"])]
    rest = []
    for key in ("small", "large"):
        info = record["collection"][key]
        stamps = list(map(archived_clock, info["starts_utc"]))
        first.extend([stamps[0], archived_clock(info["first_saved_utc"])])
        rest.extend(stamps[1:])
        if info["assignment_sha256"] != pins[key]:
            raise ValueError("different assignment")
        result[key] = verify_prefix(packet, key, info, read_file(RECORDS / f"{key}.jsonl"))
    times = first + rest
    if any(a >= b for a, b in zip(times, times[1:])):
        raise ValueError("incorrect first attempt order")
    return result


if __name__ == "__main__":
    print(json.dumps(inspect(), sort_keys=True))
    print("Interrupted study excluded from scoring. No pending or missing result inferred.")
