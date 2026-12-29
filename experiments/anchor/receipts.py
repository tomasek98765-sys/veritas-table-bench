"""Rebuild the preregistered inputs and verify all first-attempt records.

File times are operator observations. Hashes bind the published evidence but
cannot authenticate a model or prove that a wall clock was correct.
"""
from __future__ import annotations

import json
from pathlib import Path

from experiments.relay.receipts import expect, time_utc
from veritas.protocol import digest, encoded, object_from, read_file
from veritas.world import trial
from veritas.world.engine import parse_csv
from veritas.world.reminders import REMINDERS
from . import collect, register

HOME, LANGS, TABLES = register.HOME, register.LANGS, register.TABLES
MODELS = "ABCDE"
ARMS = "AB"
PLAN = "03f6a37c9a616b66f00e633f90dbd109c52cf95b9dd84debe148bff6f5af4169"
REGISTRATION = "b1204b5b82746eff5db5a57304be45f1506d0344"
RUN = dict(created_at="2026-12-29T01:50:56Z", head_sha=REGISTRATION,
           head_branch="studies/anchor-72", id=52428367252)
FILES = ["observed.json", *(f"{k}/{p}" for k in MODELS for p in ("journal.jsonl", "inspection.json"))]


def frozen():
    """Match both the registered generator and the new trial client, for each arm."""
    files = register.files()
    expect(digest(files["plan.json"]) == PLAN, "registration differs")
    for path, data in files.items():
        expect(read_file(HOME / path) == data, f"saved {path} differs")
    requests, refs = ([json.loads(line) for line in files[key].splitlines()]
                      for key in ("requests.jsonl", "reference.jsonl"))
    routing = {}
    for number, (req, ref) in enumerate(zip(requests, refs, strict=True), 1):
        expect(req["id"] == ref["id"], "attempt ID mismatch")
        index = (ref["case"], ref["arm"])
        expect(index not in routing, "duplicate case or condition")
        routing[index] = (number, req, ref)
    projects = {}
    used = set()
    for table in TABLES:
        rows = parse_csv(read_file(HOME / f"{table}.csv").decode("utf-8"))
        for code in LANGS:
            p = trial.design(rows, code, "all", ["", REMINDERS[code]])
            projects[table, code] = p
            for arm, project in zip(ARMS, p.arms, strict=True):
                for case, req in zip(project.cases, project.packet.records, strict=True):
                    key = case["id"], arm
                    number, registered, ref = routing[key]
                    target = {k: case["gold"][k] for k in ("status", "value", "unit", "citations")}
                    expect(number not in used and req["id"] == case["id"] and
                           req["prompt"] == registered["prompt"] and
                           req["prompt_sha256"] == registered["prompt_sha256"] and
                           (table, code, target, case["query"], case["group"]) ==
                           (ref["table"], ref["language"], ref["expected"], ref["query"], ref["group"]),
                           "guided prompts, pairs, order or answer key differ")
                    used.add(number)
    expect(used == set(range(1, 145)), "incomplete registered coverage")
    return projects, requests, routing


def observation(raw: bytes):
    doc = object_from(raw.decode("utf-8"), "observations")
    expect(raw == encoded(doc) + b"\n" and set(doc) == {
        "schema", "github_actions", "plan_sha256", "inspected_file_mtimes_utc", "verified_marker_mtime_utc"
    }, "unexpected observation record")
    expect(doc["schema"] == "anchor-72-observations-v1" and doc["plan_sha256"] == PLAN and
           doc["github_actions"] == RUN, "wrong study or Git revision")
    times = doc["inspected_file_mtimes_utc"]
    expect(type(times) is dict and list(times) == list(MODELS), "missing preflight times")
    ready = time_utc(doc["verified_marker_mtime_utc"])
    inspected = [time_utc(t) for t in times.values()]
    expect(inspected == sorted(inspected) and max(inspected) <= ready, "late or unordered preflight")
    expect(time_utc(RUN["created_at"].replace("Z", "+00:00")) <= ready, "registration follows verification")
    return ready


def reader(model, requests, inspection, journal):
    _, filename, pin = collect.MODELS[model]
    expected = dict(model=model, file=filename, sha256=pin, plan=PLAN,
                    runtime=collect.RUNTIME, count=len(requests))
    expect(inspection == collect.line(expected), "mismatched operator receipt")
    expect(len(requests) == collect.prefix(journal, requests) == collect.N, "incomplete first responses")
    records = [object_from(line.decode("utf-8"), "journal") for line in journal.splitlines()]
    result, starts, ends = [], [], []
    for a, b in zip(records[::2], records[1::2], strict=True):
        starts.append(time_utc(a["at"]))
        ends.append(time_utc(b["at"]))
        expect(starts[-1] <= ends[-1] and (len(ends) == 1 or ends[-2] <= starts[-1]),
               "nonmonotonic sequence")
        result.append(b["output"])
    return result, ((starts[0], ends[0]), (starts[1], ends[-1]))


def archive(root: Path, requests):
    inventory = {p.relative_to(root).as_posix() for p in root.rglob("*")}
    expect(inventory == set(FILES) | set(MODELS) and all(not (root / f).is_symlink() for f in inventory),
           "unexpected inventory or link in original evidence")
    files = {path: read_file(root / path, 512 * 1024) for path in FILES}
    when = observation(files["observed.json"])
    responses, intervals = {}, {}
    for k in MODELS:
        responses[k], intervals[k] = reader(k, requests, files[f"{k}/inspection.json"], files[f"{k}/journal.jsonl"])
    # The first generation of each configuration precedes any continuation.
    for phase in (0, 1):
        for k in MODELS:
            start, end = intervals[k][phase]
            expect(start >= when, "collection conflicts with the registered order")
            when = end
    return {path: digest(body) for path, body in sorted(files.items())}, responses
