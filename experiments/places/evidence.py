"""Check a Places collection without loading a model or interpreting any answers.

A local observation is an operator statement. It does not authenticate GitHub,
a third-party timestamp, hardware, a model or the absence of other attempts.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re

from veritas.batches import is_link
from veritas.protocol import digest, object_from, read_file
from veritas.world.trial_cli import private_file

from . import collect, register

CODES = tuple(collect.MODELS)
MARK = "observation.json"
LIMIT = 4 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def stamp(raw, pin, inspections):
    proof = object_from(raw.decode(), "observation")
    require(set(proof) == {"revision", "observed", "plan_sha256", "inspections"}
            and collect.line(proof) == raw and proof["plan_sha256"] == pin
            and type(proof["revision"]) is str and re.fullmatch("[0-9a-f]{40}", proof["revision"])
            and proof["revision"] != "0" * 40 and proof["revision"] != register.BASE
            and set(inspections) == set(CODES)
            and proof["inspections"] == {code: digest(blob) for code, blob in inspections.items()},
            "invalid registration observation")
    collect.stamp(proof["observed"])
    return proof


def record(root: Path, revision: str, expected: str):
    """Write once, only after all frame inspections and before the first start."""
    batch = inventory(root)
    require(expected == batch.pin and batch.observation is None and not batch.attempts,
            "verify the published plan before recording a new observation")
    item = dict(revision=revision, observed=collect.now(), plan_sha256=batch.pin,
                inspections={code: digest(data) for code, data in batch.inspections.items()})
    raw = collect.line(item)
    stamp(raw, batch.pin, batch.inspections)
    with private_file(root / MARK) as file:
        collect.store(file, item)
    require(read_file(root / MARK, 4096) == raw, "observation write failed")


def schedule(count=collect.N):
    """Each reader completes one leading request before any continues."""
    require(type(count) is int and count > 0, "invalid schedule length")
    return [(code, 1) for code in CODES] + [(code, i) for code in CODES for i in range(2, count + 1)]


def prefix(raw, requests):
    """Permit an unresolved start only for reporting. It must never be scored or repeated."""
    lines = raw.splitlines(keepends=True)
    require(lines and len(lines) <= 2 * len(requests), "empty or oversized journal")
    pending = lines.pop() if len(lines) % 2 else None
    pairs = collect.records(b"".join(lines), requests)
    if pending is not None:
        row = object_from(pending.decode(), "pending")
        req = requests[len(pairs)]
        require(set(row) == {"at", "begin", "pin"} and pending == collect.line(row)
                and row["begin"] == req["id"] and row["pin"] == req["prompt_sha256"],
                "damaged pending start")
        collect.stamp(row["at"])
        pairs.append((row, None))
    return pairs


def chronology(observation, attempts, count=collect.N):
    """Check all readers against one global schedule, including equal UTC clock readings."""
    order = schedule(count)
    require(len(attempts) <= len(order) and set(attempts) == set(order[:len(attempts)]),
            "missing or out-of-sequence attempts")
    previous = collect.stamp(observation["observed"])
    for n, key in enumerate(order[:len(attempts)], 1):
        a, b = attempts[key]
        start = collect.stamp(a["at"])
        require(start >= previous, "attempts precede observation, overlap or violate reader order")
        if b is None:
            require(n == len(attempts), "collection continued after an unresolved attempt")
            return key
        previous = collect.stamp(b["at"])
        require(previous >= start, "attempt finished before it began")
    return None


@dataclass
class Batch:
    pin: str
    observation: dict | None
    inspections: dict
    attempts: dict
    pending: tuple | None
    files: dict

    @property
    def ready(self):
        return bool(self.observation) and self.pending is None and set(self.attempts) == set(schedule())

    def status(self):
        return dict(plan_sha256=self.pin, observation=self.observation,
                    inspected=list(self.inspections), expected=len(schedule()),
                    completed={k: sum(c == k and end is not None for (c, _), (_, end) in self.attempts.items())
                               for k in CODES}, unresolved=self.pending, complete=self.ready,
                    files={k: [len(v), digest(v)] for k, v in self.files.items()})


def regular(folder, name, limit):
    path = folder / name
    require(not is_link(path), "unexpected link in evidence")
    return read_file(path, limit) if path.exists() else None


def inventory(root: Path):
    packet = register.check()
    pin = digest(packet["plan.json"])
    requests = [json.loads(v) for v in packet["requests.jsonl"].splitlines()]
    require(root.is_dir() and not is_link(root), "reader directory missing or linked")
    inspections, attempts, files = {}, {}, {}
    for code in CODES:
        path = root / code
        require(path.is_dir() and not is_link(path) and not (path / ".collecting").exists(),
                "reader absent, linked or still collecting")
        # The operator folder must still contain the exact preparation code
        # and requests. Resolve only the fixed paths in the checked packet.
        for filename in (*collect.FILES, "plan.json", "requests.jsonl"):
            f = path / filename
            require(not is_link(f) and f.is_file() and f.resolve().is_relative_to(path.resolve())
                    and f.stat().st_size <= LIMIT, "missing or unsafe reader input")
        require(collect.inputs(path, pin) == requests, "reader packet differs")
        proof = regular(path, "inspection.json", 4096)
        if proof is not None:
            require(proof == collect.line(collect.receipt(code, pin)), "wrong model or inspection")
            files[f"{code}/inspection.json"] = inspections[code] = proof
        data = regular(path, "journal.jsonl", LIMIT)
        if data is not None:
            require(proof is not None, "inspection missing")
            files[f"{code}/journal.jsonl"] = data
            for i, pair in enumerate(prefix(data, requests), 1):
                attempts[code, i] = pair
    raw = regular(root, MARK, 4096)
    require(raw is not None or not attempts, "missing observation before collection")
    observation = pending = None
    if raw is not None:
        files[MARK] = raw
        observation = stamp(raw, pin, inspections)
        pending = chronology(observation, attempts)
    return Batch(pin, observation, inspections, attempts, pending, files)
