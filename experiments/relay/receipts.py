"""Verify the frozen Relay-48 inputs and the observed order of all five CPU journals.

A digest can show that a file changed. Neither this verifier nor a timestamp
attests who ran a model. Re-running inference requires the original setup.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path

from veritas.protocol import digest, encoded, object_from, read_file
from veritas.world import guided
from veritas.world.engine import parse_csv
from . import register

HOME, LANGS = register.HOME, register.LANGS
LETTERS = "ABCDE"
PLAN = "7e776c52716abf5b95caba3cc462f2ae61e9c0f90b970cba5cd72fee2f2a53c5"
REGISTRATION = "d31d05251552544da7b3222f10ba293cf9572eab"
PROOFS = ("inspection.json", "first.json", "resume.json", "journal.jsonl")
ORIGINALS = ["published.json", *(f"{k}/{p}" for k in LETTERS for p in PROOFS)]


@dataclass(frozen=True)
class Evidence:
    outputs: list[str]
    first: tuple[datetime, datetime]
    rest: tuple[datetime, datetime]


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def time_utc(stamp: str) -> datetime:
    if type(stamp) is not str:
        raise ValueError("invalid timestamp type")
    parsed = datetime.fromisoformat(stamp)
    expect(parsed.tzinfo == timezone.utc and stamp == parsed.isoformat(), "expected an explicit UTC timestamp")
    return parsed


def checkpoint(raw: bytes, fields: set[str]) -> dict:
    item = object_from(raw.decode("utf-8"), "checkpoint")
    expect(set(item) == fields and raw == json.dumps(item, sort_keys=True).encode(), "unexpected checkpoint")
    return item


def frozen():
    """Rebuild from the pre-collection program and independently from the guided client."""
    files = register.files()
    expect(digest(files["plan.json"]) == PLAN, "registration mismatch")
    for name, body in files.items():
        expect(read_file(HOME / name) == body, f"changed registration {name}")
    plan = json.loads(files["plan.json"])
    rows = parse_csv(read_file(HOME / "relays.csv").decode())
    projects = {c: guided.select(rows, c, "stress-all") for c in LANGS}
    requests = [r for p in projects.values() for r in p.packet.records]
    expect(len(requests) == 96 and register.lines(requests) == files["requests.jsonl"], "different prompts")
    reference = []
    for code, project in projects.items():
        expect(project.packet.sha256 == plan["languages"][code], "language hash changed")
        for c in project.cases:
            answer = {k: c["gold"][k] for k in ("status", "value", "unit", "citations")}
            reference.append(dict(id=c["id"], echo=c["echo"], language=code, variant=c["variant"],
                                  query=c["query"], expected=answer))
    expect(register.lines(reference) == files["reference.jsonl"], "different answer key")
    return plan, projects, requests


def read_journal(letter: str, plan: dict, requests: list[dict], files: dict[str, bytes]) -> Evidence:
    _, filename, weights = plan["models"][letter]
    inspection = dict(model=letter, file=filename, sha256=weights, plan=PLAN,
                      runtime=plan["runtime_sha256"], count=len(requests))
    expect(set(files) == set(PROOFS), "missing or extra receipt")
    expect(files["inspection.json"] == register.collect.line(inspection), "unexpected model, runtime or plan")
    journal = files["journal.jsonl"]
    lines = journal.splitlines(keepends=True)
    expect(len(requests) == 96 and len(lines) == 192, "pending, missing or extra attempt")
    outputs = []
    starts, ends = [], []
    for i, request in enumerate(requests):
        left, right = lines[i * 2:i * 2 + 2]
        start, result = [object_from(line.decode("utf-8"), "journal") for line in (left, right)]
        expect(left == register.collect.line(start) and right == register.collect.line(result),
               "noncanonical attempt")
        expect(set(start) == {"at", "begin", "pin"} and set(result) == {"at", "end", "output"},
               "unexpected journal keys")
        expect(request["id"] == start["begin"] == result["end"] and
               request["prompt_sha256"] == start["pin"] == digest(request["prompt"].encode()),
               "wrong request, order or prompt hash")
        expect(type(result["output"]) is str, "missing original text")
        first, last = time_utc(start["at"]), time_utc(result["at"])
        expect(first <= last and (not ends or first >= ends[-1]), "events out of order")
        starts.append(first)
        ends.append(last)
        outputs.append(result["output"])
    closed = []
    for phase, n in (("first", 1), ("resume", 96)):
        doc = checkpoint(files[phase + ".json"], {"count", "end", "inspection", "prefix"})
        expect(type(doc["count"]) is int and doc["count"] == n and
               doc["prefix"] == digest(b"".join(lines[:n * 2])) and
               doc["inspection"] == digest(files["inspection.json"]), "checkpoint digest mismatch")
        when = time_utc(doc["end"])
        expect(when >= ends[n - 1], "checkpoint before final attempt")
        closed.append(when)
    expect(closed[0] <= starts[1], "first checkpoint not sealed before continuing")
    return Evidence(outputs, (starts[0], closed[0]), (starts[1], closed[1]))


def archive(root: Path, plan: dict, requests: list[dict]):
    actual = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if not p.is_dir())
    expect(actual == sorted(ORIGINALS), "unexpected evidence inventory")
    files = {path: read_file(root / path, 512 * 1024) for path in ORIGINALS}
    check = checkpoint(files["published.json"], {"confirmed", "commit", "sha256"})
    expect(check["commit"] == REGISTRATION and check["sha256"] == PLAN, "wrong study")
    readers = {letter: read_journal(letter, plan, requests, {k: files[f"{letter}/{k}"] for k in PROOFS})
               for letter in LETTERS}
    at = time_utc(check["confirmed"])
    for phase in ("first", "rest"):
        for record in readers.values():
            start, end = getattr(record, phase)
            expect(start >= at, "collection order conflicts with the registered procedure")
            at = end
    return {path: digest(body) for path, body in sorted(files.items())}, {k: v.outputs for k, v in readers.items()}
