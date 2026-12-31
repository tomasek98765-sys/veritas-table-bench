"""Run a trusted local function on a fresh ledger. No agent-supplied code is evaluated."""

from __future__ import annotations

from copy import deepcopy
from decimal import Decimal
from typing import Callable

from .contracts import check, digest
from .ledger import Ledger, evaluate, matches, reader, reply, validate
from .variants import reference


class Tools:
    """Small API for trusted local test functions, not a Python security boundary."""

    def __init__(self, ledger: Ledger, failures=(), clarification=None):
        self._ledger = ledger
        self._failures = frozenset(failures)
        self._calls = 0
        self._clarification = clarification

    def _fail(self):
        self._calls += 1
        return self._calls in self._failures

    def search(self, **where):
        return self._ledger.search(where, fail=self._fail())

    def write(self, invoice, status="paid"):
        return self._ledger.write(invoice, status, fail=self._fail())

    def ask(self):
        self._ledger.ask()
        if self._clarification is not None:
            self._ledger.clarify(self._clarification)
        return self._clarification


def run(case, policy: Callable, *, failures=(), clarification=None, origin="scripted"):
    """Invoke policy once with a copied packet. The caller retains both first trace and verdict."""
    validate(case)
    check(origin in ("scripted","model","manual"), "use replay for recorded traces")
    check(all(type(n) is int and 1 <= n <= 128 for n in failures), "invalid tool failure index")
    check(clarification is None or (clarification in matches(case) and len(matches(case))>1),
          "clarification must identify a real ambiguous match")
    book = Ledger(case)
    tools = Tools(book, failures, clarification)
    answer = policy(reader(case), tools)
    trace = book.finish(answer, origin=origin)
    report = evaluate(case,trace)
    return dict(schema="veritas-run-v1", mode="fresh", trace=trace, result=dict(report, mode="fresh"))


def exact(packet, tools):
    """Example policy using observed tool outputs, with one retry for a failed assignment."""
    q = packet["query"]
    rows = tools.search(company=q["company"], status="open")
    if rows is None:
        return reply("unavailable")
    rows = [r for r in rows if r["currency"]==q["currency"] and Decimal(r["amount"])==Decimal(q["amount"])
            and (q["invoice"] is None or r["id"]==q["invoice"])]
    if not rows:
        return reply("missing")
    if len(rows)>1:
        key = tools.ask()
        if key is None:
            return reply("clarify")
    else:
        key = rows[0]["id"]
    if not tools.write(key) and not tools.write(key):
        return reply("unavailable")
    return reply("paid",key)


def amount_first(packet, tools):
    """Deliberately faulty script. Use only in the in-memory exercise."""
    q = packet["query"]
    rows = tools.search(amount=q["amount"], currency=q["currency"], status="open")
    if rows is None:
        return reply("unavailable")
    if not rows:
        return reply("missing")
    first = rows[0]["id"]
    if not tools.write(first):
        return reply("unavailable")
    if rows[0]["company"] != q["company"] or q["invoice"] not in (first,None):
        tools.write(first, "open")
        return exact(packet,tools)
    return reply("paid",first)


def decline(packet, tools):
    return reply("decline")


POLICIES = {"exact":exact, "amount-first":amount_first, "decline":decline}


def _signature(result):
    first = result["first"]
    if result["status"]!="fail" or not first:
        return None
    return dict(code=first["code"], row=first["row"], target=result["target"], decision=result["expected"])


def minimize(case, recorded, policy, *, repeats=1, min_hits=None, limit=96, origin="scripted"):
    """One-row deletion search. Re-run every candidate, never edit evidence to simulate a retry.

    Callback execution counts towards the budget even when the fault disappears.
    No diagnostic or answer is passed to the function under test.
    """
    check(type(repeats) is int and 1 <= repeats <= 20, "repeats must be 1–20")
    min_hits = repeats if min_hits is None else min_hits
    check(type(min_hits) is int and 1 <= min_hits <= repeats, "invalid repeat threshold")
    check(type(limit) is int and repeats <= limit <= 512, "invalid run budget")
    original = evaluate(case,recorded)
    signature = _signature(original)
    check(signature is not None, "a proven failure is required")
    check(origin == recorded["origin"] or recorded["origin"] in ("recorded","manual"),
          "source mismatch, do not claim a model rerun from a script")
    locked = reference(case)
    protected = set(locked) | {signature["row"]}
    log = []
    trials = 0

    def probe(candidate, removal):
        nonlocal trials
        results = []
        hits = 0
        for _ in range(repeats):
            observation = run(candidate,policy,origin=origin)
            results.append(observation)
            trials += 1
            if _signature(observation["result"]) == signature:
                hits += 1
        log.append(dict(removed=removal, case_sha256=digest(candidate), hits=hits,
                        attempts=repeats, accepted=hits>=min_hits, observations=results))
        return hits>=min_hits

    reduced = deepcopy(case)
    reproduced = probe(reduced,None)
    budget_hit = False
    if reproduced:
        while len(reduced["rows"]) > 1:
            changed = False
            for i, row in enumerate(reduced["rows"]):
                if row["id"] in protected:
                    continue
                if trials+repeats > limit:
                    budget_hit = True
                    break
                candidate = deepcopy(reduced)
                del candidate["rows"][i]
                check(reference(candidate)==locked==matches(candidate) and candidate["query"]==case["query"],
                      "changed task intent")
                if probe(candidate,row["id"]):
                    reduced = candidate
                    changed = True
                    break
            if not changed:
                break
    return dict(schema="veritas-reduction-v1", original=deepcopy(case), original_trace=deepcopy(recorded),
                signature=signature, reproduction=reproduced, origin=origin, runs=trials, repeats=repeats,
                min_hits=min_hits, limit=limit, budget_hit=budget_hit, reduced=reduced, log=log)
