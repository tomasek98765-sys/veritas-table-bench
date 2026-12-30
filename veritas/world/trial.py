"""Paired prompt edits and private regression selections for one guided test.

Keep the question ID, data and key stable. Each side has its own prompt
digests. The trial pin binds the ordered packets and the failed-case selection.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from veritas.protocol import Requests, digest, encoded, object_from
from . import guided, robust, results
from .engine import MAX_PACKET, MAX_SAVE, Project

SCHEMA = "veritas-prompt-trial-v1"
LIMIT = 800


def _check_notes(notes):
    if type(notes) is not list or not 1 <= len(notes) <= 2:
        raise ValueError("use one instruction or an A/B pair")
    for value in notes:
        if (type(value) is not str or len(value) > LIMIT or value.strip() != value
                or not value.replace("\n", "").isprintable() or value.count("{qid}") > 1):
            raise ValueError("use at most 800 printable characters and one optional {qid} per instruction")


def _block(c):
    # The strict scorer expects intact answer/conflict pairs. A stability
    # estimate also needs all four views, even if a single one failed.
    pair = c["gold"]["pair"]
    return ("pair", pair.split("/")[0]) if pair else ("single", c.get("selector", c["group"]))


def _narrow(base, targets):
    if type(targets) is not list or any(type(t) is not str for t in targets):
        raise ValueError("invalid regression selection")
    if not targets:
        return base
    selected = set(targets)
    focus = [c for c in base.cases if c["id"] in selected]
    if [c["id"] for c in focus] != targets:
        raise ValueError("expected ordered, distinct case IDs from this test")
    keep = {_block(c) for c in focus}
    cases = [c for c in base.cases if _block(c) in keep]
    ids = {c["id"] for c in cases}
    records = [r for r in base.packet.records if r["id"] in ids]
    return replace(base, cases=cases, packet=Requests.create(records))


def _arm(base, note):
    if not note:
        return base
    requests, size = [], 0
    for c, row in zip(base.cases, base.packet.records, strict=True):
        intro, body = row["prompt"].removesuffix("\n").rsplit("\n", 1)
        extra = note.replace("{qid}", c.get("echo", c["id"]))
        prompt = intro + "\n" + extra + "\n" + body + "\n"
        requests.append(dict(id=row["id"], prompt=prompt, prompt_sha256=digest(prompt.encode())))
        size += len(encoded(requests[-1])) + 1
        if size > MAX_PACKET:
            raise ValueError("prompt packet exceeds 32 MiB, use fewer cases or rows")
    return replace(base, packet=Requests.create(requests))


@dataclass(frozen=True)
class Plan:
    mode: str
    base: Project
    notes: list[str]
    targets: list[str]
    arms: list[Project]
    pin: str

    def settings(self):
        return dict(self.base.settings(), requests_sha256=self.pin)

    def blank(self, name=""):
        return [dict(name=name, replies=[]) for _ in self.arms]


def design(rows, language, mode, notes, targets=None) -> Plan:
    _check_notes(notes)
    targets = [] if targets is None else targets
    base = _narrow(guided.select(rows, language, mode), targets)
    arms = [_arm(base, note) for note in notes]
    if len(arms) == 2 and any(
            x["prompt_sha256"] == y["prompt_sha256"]
            for x, y in zip(*(a.packet.records for a in arms), strict=True)):
        raise ValueError("A and B must differ for every selected question")
    pins = [a.packet.sha256 for a in arms]
    pin = digest(encoded(dict(schema=SCHEMA, arms=pins, targets=targets)))
    return Plan(mode, base, list(notes), list(targets), arms, pin)


def _sources(plan, runs, complete):
    if type(runs) is not list or len(runs) != len(plan.arms):
        raise ValueError("one set of replies per instruction is required")
    sources = [guided._source(arm, run, complete=complete)
               for arm, run in zip(plan.arms, runs, strict=True)]
    if len({r["name"] for r in runs}) != 1:
        raise ValueError("use the same reader for both instructions")
    return sources


def save(plan: Plan, runs: list[dict]) -> bytes:
    _sources(plan, runs, False)
    state = dict(schema=SCHEMA, project=plan.settings(), mode=plan.mode, notes=plan.notes,
                 targets=plan.targets, arms=[a.packet.sha256 for a in plan.arms], runs=runs)
    data = encoded(dict(state, sha256=digest(encoded(state)))) + b"\n"
    if len(data) > MAX_SAVE:
        raise ValueError("trial exceeds 12 MiB")
    return data


def restore(data: bytes):
    if type(data) is not bytes or len(data) > MAX_SAVE:
        raise ValueError("expected a private trial under 12 MiB")
    obj = object_from(data.decode("utf-8"), "trial")
    try:
        lang, = obj["project"]["languages"]
        plan = design(obj["project"]["rows"], lang, obj["mode"], obj["notes"], obj["targets"])
        if data != save(plan, obj["runs"]):
            raise ValueError("trial inputs, ordering or hashes differ")
    except (KeyError, TypeError, IndexError, AttributeError) as exc:
        raise ValueError("invalid trial settings") from exc
    return plan, obj["runs"]


def evaluate(data: bytes):
    plan, runs = restore(data)
    sources = _sources(plan, runs, True)
    assessed = [results.score(arm, source) for arm, source in zip(plan.arms, sources, strict=True)]
    if plan.mode in robust.MODES:
        for run in assessed:
            run["stability"] = robust.summarize(plan.base.cases, run["items"])
    report = dict(schema="veritas-prompt-results-v1", project=plan.settings(), cases=plan.base.cases,
                  arms=[p.packet.sha256 for p in plan.arms], targets=plan.targets, runs=assessed)
    return plan, report


def is_trial(data):
    if len(data) > MAX_SAVE:
        raise ValueError("test exceeds 12 MiB")
    return object_from(data.decode(), "test").get("schema") == SCHEMA


def review(data):
    """Common audit surface for unmodified guided tests and explicit interventions."""
    if is_trial(data):
        plan, report = evaluate(data)
        return plan.base, plan.mode, plan.notes, restore(data)[1], report
    base, report = guided.evaluate(data)
    _, mode, runs = guided.restore(data)
    return base, mode, [""] * len(runs), runs, report


def regressions(data: bytes, reader: int, candidate: str | None = None) -> Plan:
    base, mode, notes, runs, report = review(data)
    if type(reader) is not int or not 0 <= reader < len(runs):
        raise ValueError("unknown reader")
    scored = report["runs"][reader]["items"]
    targets = [c["id"] for c in base.cases if not scored[c["id"]]["passed"]]
    if not targets:
        raise ValueError("no failures to retest")
    selected = [notes[reader]] if candidate is None else [notes[reader], candidate]
    return design(base.rows, base.codes[0], mode, selected, targets)
