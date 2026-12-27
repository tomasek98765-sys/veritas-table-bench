"""Rebuild individual pasted answers without trusting a saved score or answer key."""
from __future__ import annotations

from dataclasses import replace

from veritas.protocol import Requests, digest, encoded, object_from
from veritas.submission import validate_responses
from .engine import MAX_OUTPUT, MAX_SAVE, Project, build
from . import robust
from .results import report, score

SCHEMA = "veritas-guided-test-v1"
V2 = "veritas-guided-test-v2"
MODES = ("quick", "six", "all")
ALL_MODES = MODES + robust.MODES
MAX_READERS = 5


def select(rows: list[dict], language: str, mode: str) -> Project:
    """Select whole answer/conflict pairs and missing selectors identically across languages."""
    if mode not in ALL_MODES or type(language) is not str:
        raise ValueError("invalid test selection")
    if mode in robust.MODES:
        base_mode = "quick" if mode == "stress" else mode.removeprefix("stress-")
        return robust.expand(select(rows, language, base_mode))
    project = build(rows, [language])
    if mode == "all":
        return project
    n = 1 if mode == "quick" else 2
    # Group hashes bind the selectors independently of question language.
    ordered = sorted(project.cases, key=lambda c: c["group"])
    pairs = [c["gold"]["pair"] for c in ordered if c["gold"]["status"] == "answer"][:n]
    missing = [c["id"] for c in ordered if c["gold"]["status"] == "unknown"][:n]
    cases = [c for c in project.cases if c["gold"]["pair"] in pairs or c["id"] in missing]
    keep = {c["id"] for c in cases}
    if len(keep) != 3 * n:
        raise ValueError("incomplete test selection")
    records = [r for r in project.packet.records if r["id"] in keep]
    return replace(project, cases=cases, packet=Requests.create(records))


def _source(project: Project, run: dict, *, complete: bool) -> dict:
    if type(run) is not dict or set(run) != {"name", "replies"}:
        raise ValueError("expected only a reader name and replies")
    name = run["name"]
    if type(name) is not str or len(name) > 60 or name != name.strip() or not name.isprintable():
        raise ValueError("invalid reader name")
    replies = run["replies"]
    records = project.packet.records
    if type(replies) is not list or len(replies) > len(records) or (complete and len(replies) != len(records)):
        raise ValueError("expected a complete set of first replies" if complete else "invalid reader progress")
    if replies:
        prefix = Requests.create(records[:len(replies)])
        validate_responses(prefix, replies)
        if any(r["id"] != p["id"] for r, p in zip(replies, prefix.records, strict=True)):
            raise ValueError("out-of-order responses")
    raw = b"".join(encoded(row) + b"\n" for row in replies)
    if len(raw) > MAX_OUTPUT:
        raise ValueError("a reader exceeds 2 MiB of captured records")
    return {"answers": raw.decode()}


def save(project: Project, mode: str, runs: list[dict]) -> bytes:
    """Store only inputs. The checksum detects accidental edits, not a resubmitted forgery."""
    if mode not in ALL_MODES or type(runs) is not list or not 1 <= len(runs) <= MAX_READERS:
        raise ValueError("expected one to five readers")
    if (mode in robust.MODES) != ("variant" in project.cases[0]):
        raise ValueError("test design does not match the project")
    for run in runs:
        _source(project, run, complete=False)
    schema = V2 if mode in robust.MODES or len(runs) > 2 else SCHEMA
    state = dict(schema=schema, mode=mode, project=project.settings(), runs=runs)
    data = encoded(dict(state, sha256=digest(encoded(state)))) + b"\n"
    if len(data) > MAX_SAVE:
        raise ValueError("test exceeds 12 MiB")
    return data


def restore(data: bytes) -> tuple[Project, str, list[dict]]:
    if type(data) is not bytes or len(data) > MAX_SAVE:
        raise ValueError("expected a private test under 12 MiB")
    obj = object_from(data.decode("utf-8"), "test")
    settings = obj.get("project")
    if (obj.get("schema") not in (SCHEMA, V2) or type(settings) is not dict or "mode" not in obj
            or "runs" not in obj or "rows" not in settings or type(settings.get("languages")) is not list
            or len(settings["languages"]) != 1):
        raise ValueError("expected a Veritas guided test")
    project = select(settings["rows"], settings["languages"][0], obj["mode"])
    if data != save(project, obj["mode"], obj["runs"]):
        raise ValueError("test bytes or request hashes differ")
    return project, obj["mode"], obj["runs"]


def evaluate(data: bytes) -> tuple[Project, dict]:
    project, _, runs = restore(data)
    sources = [_source(project, run, complete=True) for run in runs]
    if len(runs) <= 2 and "variant" not in project.cases[0]:
        return project, report(project, sources)
    assessed = [score(project, source) for source in sources]
    if "variant" in project.cases[0]:
        for run in assessed:
            run["stability"] = robust.summarize(project.cases, run["items"])
    return project, dict(schema="veritas-guided-report-v2", project=project.settings(),
                         cases=project.cases, runs=assessed)


def combine(first: bytes, second: bytes) -> bytes:
    """Append completed tests in order. Never align different prompts by question count."""
    p, mode, a = restore(first)
    other, _, b = restore(second)
    if (p.settings() != other.settings() or p.requests() != other.requests()
            or any(len(r["replies"]) != len(p.cases) for r in a + b)):
        raise ValueError("expected completed tests on identical requests")
    return save(p, mode, a + b)
