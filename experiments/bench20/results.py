"""Recompute the preregistered pilot from captured first replies, with no model or network."""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from veritas.studio import comparison as cp, sessions
from veritas.studio.contracts import canonical, check, digest, fields, read, write
from .cases import DOMAINS, ROOT, key
from .collect import ARMS, PATH, cases, checked_plan, records

FROZEN = "41963de11d7f1238d2e52d765e9b146ce771f162"
PIN = "2f59bb26f3f81d57f3812447c2888d08507f46c49b76e48a1fdc874631d38f05"
CAPTURE = "veritas-pilot-captures-v1"
REPORT = "veritas-pilot-report-v1"
CREDIT = ROOT / "CREDIT.txt"
ASSET = ROOT.parents[1] / "veritas" / "studio" / "web" / "pilot.json"
SUMMARY = ROOT / "results.json"


def pack(folder):
    """First verify each journal, including every saved dispatch and first response."""
    return dict(schema=CAPTURE, revision=FROZEN, plan_sha256=PIN, credit=CREDIT.read_text(encoding="utf-8"),
                tasks=[dict(item=item, runs=runs) for item, runs in records(folder)])


def compare(data, a, b):
    return dict(schema=cp.PAIR, cases=[cp.pair(row["item"]["task"], [row["runs"][a]], [row["runs"][b]])
                                       for row in data["tasks"]])


def audit(data):
    """Require the original order, every assigned case and exactly the frozen settings."""
    canonical(data)
    fields(data, "schema revision plan_sha256 credit tasks")
    check(data["schema"] == CAPTURE and data["revision"] == FROZEN and
          data["plan_sha256"] == PIN == sha256(PATH.read_bytes()).hexdigest() and
          data["credit"] == CREDIT.read_text(encoding="utf-8"), "pilot identity changed")
    spec = checked_plan()
    tasks = cases()
    check(type(data["tasks"]) is list and len(data["tasks"]) == len(tasks), "incomplete pilot")
    for row, item, entry in zip(data["tasks"], tasks, spec["assignments"], strict=True):
        fields(row, "item runs")
        fields(row["runs"], " ".join(ARMS))
        check(canonical(row["item"]) == canonical(item), "case order, controls or source changed")
        for arm in ARMS:
            run = row["runs"][arm]
            result = sessions.replay(item["task"], run)
            check(run["config"] == spec["arms"][arm] and run["controls"] == item["controls"]
                  and run["studio"] == spec["initial_studio"] and run["repeat"] == 1
                  and result["origin"] == "model" and result["status"] != "blocked" and
                  digest(run["initial"]) == entry["initial_sha256"][arm], "trial differs from the frozen plan")
    return spec


def metrics(data, arm, answers):
    rows = data["tasks"]
    trials = [r["runs"][arm] for r in rows]
    outcomes = [r["result"] for r in trials]
    status = Counter(r["status"] for r in outcomes)
    issues = Counter(r["first"]["code"] for r in outcomes if r["first"])
    check(sum(issues.values()) == status["fail"], "unexplained failure")
    domains = {}
    for d in DOMAINS:
        group = [v for i, v in enumerate(outcomes) if rows[i]["item"]["domain"] == d]
        domains[d] = {"total": len(group), "pass": sum(r["status"] == "pass" for r in group)}
    numeric = [i for i, k in enumerate(answers) if k["status"] == "answer"]
    right_numbers = [i for i in numeric if outcomes[i]["value_ok"] and outcomes[i]["unit_ok"]]
    bad_sources = [rows[i]["item"]["task"]["id"] for i in right_numbers if outcomes[i]["citations_ok"] is False]
    return {
        "assigned": len(outcomes),
        "graded": status["pass"] + status["fail"],
        "counts": {k: status[k] for k in ("pass", "fail", "incomplete", "blocked")},
        "domains": domains,
        "wilson95_bp": cp.interval(status["pass"], len(outcomes)),
        "invalid_replies": sum(t["reason"] == "invalid_reply" for t in trials),
        "termination": dict(Counter(t["reason"] for t in trials)),
        "first_issues": dict(issues),
        "numeric_assigned": len(numeric),
        "correct_value_unit": len(right_numbers),
        "correct_value_unit_bad_citation": len(bad_sources),
        "bad_citation_cases": bad_sources,
        "pass_cases": [row["item"]["task"]["id"] for row, r in zip(rows, outcomes) if r["status"] == "pass"],
        "turns": sum(len(t["turns"]) for t in trials),
    }


def analyze(data):
    spec = audit(data)
    answers = [key(r["item"]) for r in data["tasks"]]
    stats = {arm: metrics(data, arm, answers) for arm in ARMS}
    contrasts = {}
    for a, b in spec["comparisons"]:
        report = cp.analyze(compare(data, a, b))
        for arm, side in ((a, "left"), (b, "right")):
            check(report[side]["counts"] == stats[arm]["counts"], "discrepant pass counts")
        contrasts[report["axis"]] = dict(left=a, right=b, n=report["total"], paired=report["paired"],
                                         difference=report["difference"])
    return dict(schema=REPORT, protocol=FROZEN, plan_sha256=PIN, capture_sha256=digest(data),
                exposure=spec["exposure"], arms=stats, comparisons=contrasts)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--journals", type=Path, help="also check full private journal files")
    parser.add_argument("--export", type=Path, help="write a fresh capture and report into a new directory")
    args = parser.parse_args()
    if args.export and not args.journals:
        parser.error("--export requires --journals")
    raw = pack(args.journals) if args.journals else None
    if args.export:
        report = analyze(raw)
        args.export.mkdir()
        write(args.export / "pilot.json", raw)
        write(args.export / "results.json", report)
    else:
        data = read(ASSET, CAPTURE)
        if raw is not None:
            check(canonical(raw) == canonical(data), "capture differs from journals")
        report = analyze(data)
        check(canonical(report) == canonical(read(SUMMARY, REPORT)), "pilot report changed")
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
