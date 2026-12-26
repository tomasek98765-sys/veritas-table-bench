"""Audit the two archived Districts-576 submissions against the strict reference after screening."""

from __future__ import annotations

import json
from pathlib import Path

from veritas.data import _mentions
from veritas.protocol import Requests, Study, digest, encoded, suites, unpack
from veritas.review import excluded_phrases as phrases, queue_rules, review_queue
from veritas.study_metrics import score
from veritas.submission import Submission

from . import queue_app, queue_example
from .audit_citations import require

ROOT = Path(__file__).resolve().parents[1]
DISTRICTS = ROOT / "experiments/districts"
PLAN = "d2204f35e80cb60ac31f8e7845ebad23b76e4efd1d32c77fdb2d2c9566d6345a"
# Passed, findings, set aside, still to review, first group size, true errors there,
# errors in the same budget ordered by ID, and errors outside the first group.
EXPECTED = {
    "gru": {"whole": (432, 54, 96, 426, 42, 2, 10, 88), "profile": (432, 142, 136, 298, 2, 2, 0, 0)},
    "window": {"whole": (401, 61, 96, 419, 71, 17, 22, 97), "profile": (401, 158, 150, 268, 17, 17, 1, 0)},
}


def convention(study, profile, expected):
    info, rows = phrases.plan(study.packet, profile)
    if phrases.receipt(info) != expected:
        raise ValueError("the plan differs from this authorized packet and profile")
    query = {study.ids[slug, q["id"]]: q["query"]
             for slug, suite in study.collection.items() for q in suite.questions}
    if set(query) != {r["id"] for r in study.packet.records}:
        raise ValueError("different author mapping")
    for request, locator in zip(study.packet.records, map(json.loads, rows.splitlines()), strict=True):
        question, _ = unpack(request)
        uid = request["id"]
        kept = question["question"][locator["start"]:locator["end"]]
        if (locator["request"] != uid or digest(kept.encode()) != locator["retained_sha256"]
                or not all(any(_mentions(kept, query[uid][field])) for field in ("id", "label"))):
            raise ValueError(f"{uid} violates the authoring convention. Inspect the profile before grading.")
    return info


def check(info, details, failures, expected):
    rows = [json.loads(line) for line in details.splitlines()]
    stats = info["totals"]
    keys = [r["request"] for r in rows]
    require(len(keys) == len(set(keys)) == stats["total"] == 576 and keys == sorted(keys),
            "unexpected Districts request count or order")
    require(digest(details) == info["details_sha256"] and failures <= set(keys),
            "queue records differ from the input run")
    flagged = {r["request"] for r in rows if r["group"] in queue_rules.FINDINGS}
    aside = {r["request"] for r in rows if r["group"] == "absence"}
    remaining = [r["request"] for r in rows if r["rank"] is not None]
    top = [r["request"] for r in rows if r["group"] == "unknown_to_review"]
    require(flagged <= failures and not failures & aside, "incorrect finding or absence")
    require(stats["findings"] == len(flagged) and len(aside) == stats["lower"]
            and stats["upper"] == 576-len(flagged) and stats["review"] == len(remaining),
            "inconsistent conditional bounds")
    first = len(top)
    caught = len(failures.intersection(top))
    by_id = len(failures.intersection(remaining[:first]))
    missed = len(failures.difference(flagged, top))
    values = (576-len(failures), len(flagged), len(aside), len(remaining), first, caught, by_id, missed)
    require(values == expected, "different outcomes from the archived first replies")
    return dict(passed=values[0], findings=values[1], aside=values[2], review=values[3], front=first,
                caught=caught, by_id=by_id, missed=missed, queue_sha256=queue_rules.receipt(info))


def review():
    packet = Requests.load(DISTRICTS / "frozen/Districts-576.zip")
    profile = phrases.Profile.load()
    plan, positions = phrases.plan(packet, profile)
    require(phrases.receipt(plan) == PLAN, "different plan")
    files = {"plan.json": encoded(plan)+b"\n", "positions.jsonl": positions,
             "exclusions.json": phrases.DEFAULT.read_bytes()}
    runs = [Submission.load(packet, DISTRICTS / "original" / name) for name in EXPECTED]
    queues = {}
    for name, run in zip(EXPECTED, runs, strict=True):
        queues[name] = {"whole": queue_rules.screen(packet, run),
                        "profile": queue_rules.screen(packet, run, profile=profile, pin=PLAN)}
    study = Study.create(suites(str(DISTRICTS / "frozen/suite")))
    require(study.packet == packet, "grade the exact same questions")
    convention(study, profile, PLAN)
    _, cases = score(study, runs)
    results = {}
    for number, (name, modes) in enumerate(queues.items(), 1):
        outcomes = {r["request"]:r["passed"] for r in cases if r["run"] == number}
        require(outcomes.keys() == runs[number-1].responses.keys(), "incomplete reference grades")
        errors = {uid for uid, passed in outcomes.items() if not passed}
        results[name] = {}
        for mode, (info, rows) in modes.items():
            results[name][mode] = check(info, rows, errors, EXPECTED[name][mode])
            for path, data in review_queue.files(info, rows).items():
                files[f"{name}/{mode}/{path}"] = data
    summary = dict(schema="veritas-districts-queue-example-v1", retrospective=True, replies_per_run=576,
                   requests_sha256=packet.sha256, plan_sha256=PLAN, readers=results,
                   ambiguity_fixture=queue_example.example())
    files["audit.json"] = encoded(summary) + b"\n"
    files[queue_app.PROGRAM] = queue_app.build()
    return summary, files


if __name__ == "__main__":
    print(json.dumps(review()[0], indent=2))
