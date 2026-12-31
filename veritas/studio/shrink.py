"""Reduce a proven model failure through new, budgeted trials and check the whole search offline."""

from __future__ import annotations

from copy import deepcopy

from veritas.world.trial_cli import deliver

from . import ledger, sessions
from .contracts import CASE, LEDGER, TABLE, canonical, check, digest, fields, read
from .kit import file_bytes
from .model_cli import PLAN as MODEL_PLAN, journal, verify_run
from .reference import verified
from .variants import reference

SCHEMA = "veritas-model-reduction-v1"
PLAN = "veritas-reduction-plan-v1"


def signature(case, run):
    r = sessions.replay(case, run)
    if r["status"] != "fail" or not r["first"]:
        return None
    primary = r["first"]
    if case["rules"] == LEDGER:
        key = dict(target=r["target"], decision=r["expected"])
    else:
        key = dict(decision=verified(case)["status"], value_ok=r["value_ok"], unit_ok=r["unit_ok"],
                   citations_ok=r["citations_ok"])
    return dict(code=primary["code"], row=primary["row"], **key)


def intent(case):
    if case["rules"] == TABLE:
        key = verified(case)
        check(key["state"] == "ready", "original table task is blocked")
        return {k: key[k] for k in ("status", "value", "unit", "selected", "missing", "groups")}
    matches = reference(case)
    check(matches == ledger.matches(case), "invoice oracles disagree")
    return dict(selected=matches)


def plan(case, origin, *, repeats=3, min_hits=None, limit=48):
    check(type(repeats) is int and 1 <= repeats <= 20, "repeats must be 1–20")
    if min_hits is None:
        min_hits = repeats
    check(type(min_hits) is int and 1 <= min_hits <= repeats, "bad success threshold")
    check(type(limit) is int and repeats <= limit <= 512, "bad trial budget")
    sign = signature(case, origin)
    check(sign is not None, "a verified failure is required")
    check(origin["reason"] not in sessions.UNAVAILABLE, "cannot reduce an interrupted transport")
    return dict(schema=PLAN, case_sha256=digest(case), session_sha256=digest(origin),
                intent_sha256=digest(intent(case)), signature=sign, repeats=repeats, min_hits=min_hits, limit=limit)


def _search(case, original, spec, observe):
    repeats = spec["repeats"]
    check(spec == plan(case, original, repeats=repeats, min_hits=spec["min_hits"], limit=spec["limit"]),
          "invalid reduction plan")
    locked = intent(case)
    protected = set(locked["selected"]) | {spec["signature"]["row"]}
    if case["rules"] == TABLE:
        protected.update(case["allow"] or [])
        protected.update(case["exclude"])
    log = []
    calls = 0

    def trial(c, removed):
        nonlocal calls
        check(c["query"] == case["query"] and intent(c) == locked, "changed task meaning")
        index = len(log)+1
        runs = observe(index, c)
        check(len(runs) == repeats, "incomplete trial")
        hits = 0
        statuses = []
        for n, run in enumerate(runs, 1):
            check(canonical(run["config"]) == canonical(original["config"]) and
                  canonical(run["controls"]) == canonical(original["controls"]) and
                  run["repeat"] == n, "different conditions")
            match = signature(c, run) == spec["signature"]
            hits += int(match)
            statuses.append(dict(session_sha256=digest(run), hit=match, status=run["result"]["status"],
                                 reason=run["reason"]))
        calls += repeats
        retained = hits >= spec["min_hits"]
        log.append(dict(index=index, removed=removed, task_sha256=digest(c), hits=hits,
                        total=repeats, retained=retained, observations=statuses))
        return retained

    current = deepcopy(case)
    repeated = trial(current, None)
    exhausted = False
    if repeated:
        while len(current["rows"]) > 1:
            for i, row in enumerate(current["rows"]):
                if row["id"] in protected:
                    continue
                if calls + repeats > spec["limit"]:
                    exhausted = True
                    break
                smaller = deepcopy(current)
                del smaller["rows"][i]
                if trial(smaller, row["id"]):
                    current = smaller
                    break
            else:
                break
            if exhausted:
                break
    retained = next((r["index"] for r in reversed(log) if r["retained"]), None)
    return dict(schema=SCHEMA, plan_sha256=digest(spec), reproduced=repeated,
                smaller=len(current["rows"]) < len(case["rows"]), budget_hit=exhausted, runs=calls,
                before=len(case["rows"]), after=len(current["rows"]), retained_trial=retained,
                final_sha256=digest(current), log=log)


def reduce(case, original, transport, destination, *, repeats=3, min_hits=None, limit=48, progress=None):
    """Include the original trial in the new budget. Never edit the original evidence."""
    spec = plan(case, original, repeats=repeats, min_hits=min_hits, limit=limit)
    deliver(destination, {"original/case.json": file_bytes(case), "original/session.json": file_bytes(original),
                          "plan.json": file_bytes(spec)})

    def fresh(index, c):
        folder = destination / f"trial-{index:03d}"
        journal(c, original["config"], transport, folder, repeats=repeats,
                **original["controls"], observer=progress)
        return _trial(folder, c, repeats)

    result = _search(case, original, spec, fresh)
    parts = {"search.json": file_bytes(result)}
    if result["reproduced"]:
        part = destination/f"trial-{result['retained_trial']:03d}"
        final = read(part/"case.json", CASE)
        parts["case.json"] = file_bytes(final)
        for saved in _trial(part, final, repeats):
            if signature(final, saved) == spec["signature"]:
                parts["session.json"] = file_bytes(saved)
                break
    deliver(destination/"result", parts)
    return result


def _trial(folder, case, repeats):
    check(read(folder/"plan.json", MODEL_PLAN)["repeats"] == repeats and
          canonical(read(folder/"case.json", CASE)) == canonical(case), "wrong trial")
    verify_run(folder)
    return [read(folder/f"attempt-{i:03d}/session.json", sessions.SESSION) for i in range(1, repeats+1)]


def verify(folder):
    """Verify all candidate decisions using the immutable per-turn journals. No new model run."""
    c = read(folder/"original/case.json", CASE)
    original = read(folder/"original/session.json", sessions.SESSION)
    spec = read(folder/"plan.json", PLAN)
    fields(spec, "schema case_sha256 session_sha256 intent_sha256 signature repeats min_hits limit")
    result = _search(c, original, spec, lambda i, task: _trial(folder/f"trial-{i:03d}", task, spec["repeats"]))
    check({d.name for d in folder.glob("trial-*")} == {f"trial-{i+1:03d}" for i in range(len(result["log"]))},
          "unexpected trials")
    selected = folder/"result"
    check(canonical(read(selected/"search.json", SCHEMA)) == canonical(result), "search record changed")
    if result["reproduced"]:
        task = read(selected/"case.json", CASE)
        run = read(selected/"session.json", sessions.SESSION)
        chosen = result["log"][result["retained_trial"]-1]
        hits = [s for s in chosen["observations"] if s["hit"]]
        check(digest(task) == result["final_sha256"] and digest(run) == hits[0]["session_sha256"]
              and signature(task, run) == spec["signature"], "chosen evidence does not repeat the error")
    else:
        check(not (selected/"case.json").exists() and not (selected/"session.json").exists(),
              "a non-reproduced error has no reduced example")
    return result
