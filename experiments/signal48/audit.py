"""Recount the archived first attempts using the prompt text and the Python standard library.

This checker is deliberately specific to the original 96 attempts and their
vocabulary. It is not a general-purpose parser for untrusted submissions.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from decimal import Decimal
import json
from pathlib import Path
import re

from .audit_inputs import audit, canonical, check, fingerprint, lines

ROOT = Path(__file__).resolve().parent
PLAN = "5f07464d125af7cfe215fa63337e82daf0b9aa3d3128a9b02851c68f46ab78a2"
REPLIES = {
    "window": "ff909ac597940a2b5bb9905a29d2f80ef41da6a2aa21e7d16a624a7097be3a0e",
    "gru": "448b8632f39cc3d7a46bee7f27573d62116ee7ab452023c24cbf8ffc78de0d33",
}


def returned(kind, cases, plan, number):
    folder = ROOT / "original" / kind
    receipt = json.loads((folder.parent / (kind + "-receipt.json")).read_bytes())
    run = json.loads((folder / "run.json").read_bytes())
    raw = (folder / "responses.jsonl").read_bytes()
    system = run["system"]
    check(system["date"] == "2026-12-25" and {k: v for k, v in system.items() if k != "date"}
          == plan["systems"][number - 1], "different recorded conditions")
    check(run["requests_sha256"] == plan["requests_sha256"] and run["count"] == len(cases)
          and run["responses_sha256"] == fingerprint(raw) == REPLIES[kind], "submission mismatch")
    original = receipt["inputs"]
    check(len(original) == 29 and set(original) >= {"assignment/Reader.zip", "weights.npz", "model.py"},
          "incorrect operator inventory")
    for key, local in [("model.py", ROOT / "model.py"), ("weights.npz", ROOT / "weights" / (kind + ".npz")),
                       ("assignment/Reader.zip", ROOT / "frozen/Signal-48.zip"),
                       ("assignment/assignment.json", ROOT / "frozen" / kind / "assignment.json")]:
        check(fingerprint(local.read_bytes()) == original[key], "different input bytes")
    check(system["revision"] == "sha256=" + original["weights.npz"]
          and system["parameters"]["model_source_sha256"] == original["model.py"], "model mismatch")
    session = receipt["session"]
    check(session["system"] == system and session["requests_sha256"] == plan["requests_sha256"],
          "inconsistent collection")
    previous = fingerprint(canonical(session) + b"\n")
    check(previous == receipt["initial"], "changed initial session")
    out = {}
    for uid, line in zip(sorted(cases), raw.splitlines(keepends=True), strict=True):
        row = json.loads(line)
        check(row["id"] == uid and row["prompt_sha256"] == cases[uid]["prompt_hash"],
              "changed prompt association")
        check(row["outcome"] == "response" and line == canonical(row) + b"\n", "changed archived reply")
        marker = fingerprint(previous.encode() + canonical([uid, row["prompt_sha256"]]))
        previous = fingerprint(marker.encode() + line)
        out[uid] = row["output"]
    check((len(out), marker, previous) == (receipt["attempts"], receipt["last_start"], receipt["last_reply"]),
          "changed attempt sequence")
    return out


def verdict(c, text):
    # Every archived reply is one JSON object. Fail if this premise ever changes.
    p = json.loads(text)
    check("\n" not in text and set(p) == {"status", "id", "unit", "value", "citations"}
          and p["id"] == c["request"] and type(p["citations"]) is list
          and all(isinstance(x, str) and x for x in p["citations"]), "unexpected reply structure")
    status, citations = p["status"], p["citations"]
    check(status in ("answer", "conflict", "unknown", "abstain"), "unexpected decision")
    if status == "answer":
        check(bool(re.fullmatch(r"-?\d+(\.\d+)?", p["value"])) and p["unit"], "unexpected numeric form")
    valid = (len(set(citations)) == len(citations)
             and (status == "answer" or (p["value"] is None and p["unit"] is None))
             and (status in ("answer", "conflict") or not citations))
    gold = c["expected"]
    same = valid and gold["status"] == status
    cited = set(citations) if valid else set()
    needed = set(gold["citations"])
    cells = {r["id"]: (Decimal(r["value"]), r["unit"]) for r in c["rows"]}
    number = valid and status == "answer"
    value = (Decimal(p["value"]), p["unit"]) if number else None
    correct_data = same and (not number or value == (Decimal(gold["value"]), gold["unit"]))
    passed = correct_data and cited == needed
    flags = dict(decision_correct=same, real_citations_only=bool(cited) and cited <= set(cells),
                 number_in_table=value in cells.values(),
                 number_in_cited_row=any(cells.get(row) == value for row in cited) if number else False)
    metrics = dict(total=1, passed=passed, invalid=not valid, abstained=valid and status == "abstain",
                   citation_cases=bool(needed), citation_set_exact=bool(needed) and needed == cited,
                   grounded_decision=bool(needed) and same and cited == needed,
                   citations_required=len(needed), citations_given=len(cited),
                   citations_correct=len(cited & needed) if same else 0,
                   unsupported_number=number and gold["status"] != "answer", **flags)
    for target in ("answer", "conflict", "unknown"):
        metrics[target + "_total"] = gold["status"] == target
        metrics[target + "_passed"] = gold["status"] == target and passed
    for k, ok in flags.items():
        metrics[k + "_but_failed"] = ok and not passed
    extra = dict(excluded_cited=c["excluded"] in cited,
                 decision_right_citations_wrong=same and needed != cited,
                 right_number_unit_wrong_citations=number and correct_data and cited != needed,
                 missing_response=False,
                 value_on_nonanswer=not valid and status != "answer" and p["value"] is not None,
                 repeated_citation=not valid and len(citations) != len(set(citations)))
    return metrics, extra, {k for k, ok in flags.items() if ok}


def recount(cases, raw, rows, number):
    totals, details = Counter(), Counter()
    by_lang, by_style = defaultdict(Counter), defaultdict(Counter)
    by_case, groups, contrast = {}, defaultdict(dict), defaultdict(list)
    for uid, c in cases.items():
        metrics, extra, weak = verdict(c, raw[uid])
        if rows is not None:
            saved = rows[number, uid]
            check(saved["passed"] == metrics["passed"]
                  and saved["unsupported_number"] == metrics["unsupported_number"]
                  and saved["failure"] == ("invalid_format" if metrics["invalid"] else None)
                  and set(saved["weak_checks_passed"]) == weak, f"changed verdict for {uid}")
        totals.update(metrics)
        by_lang[c["lang"]].update(metrics)
        by_style[c["style"]].update(metrics)
        details.update(extra)
        by_case[uid] = metrics
        groups[c["doc"], c["lang"], c["direct"]][c["style"]] = metrics
        if c["expected"]["status"] != "unknown":
            contrast[c["doc"], c["lang"], c["style"]].append(metrics["passed"])
    for (_, lang, style), pair in contrast.items():
        for group in (totals, by_lang[lang], by_style[style]):
            group["pair_total"] += 1
            group["pairs_passed"] += all(pair)
    changes = Counter()
    for pair in groups.values():
        a, b = pair["direct"], pair["excluded"]
        changes["both_pass"] += a["passed"] and b["passed"]
        changes["lost"] += a["passed"] and not b["passed"]
        changes["gained"] += b["passed"] and not a["passed"]
        changes["both_fail"] += not a["passed"] and not b["passed"]
        changes["new_unsupported"] += b["unsupported_number"] and not a["unsupported_number"]
        changes["resolved_unsupported"] += a["unsupported_number"] and not b["unsupported_number"]
    return dict(counts=totals, by_language=dict(by_lang), by_style=dict(by_style), extra=details,
                direct_to_excluded=changes), by_case


def analyze(score=None):
    frozen = ROOT / "frozen"
    plan_blob = (frozen / "plan.json").read_bytes()
    check(fingerprint(plan_blob) == PLAN, "different plan")
    plan = json.loads(plan_blob)
    cases = audit(frozen)
    rows = None
    if score is not None:
        results = json.loads((score / "study.json").read_bytes())
        check(results["plan"]["sha256"] == PLAN and results["plan"]["expected_digest_supplied"],
              "no verified plan")
        recorded = lines(score / "cases.jsonl")
        rows = {(r["run"], r["request"]): r for r in recorded}
        check(len(recorded) == len(rows) == 96, "incomplete verdicts")
    out, verdicts = {}, []
    for number, kind in enumerate(REPLIES, 1):
        original = returned(kind, cases, plan, number)
        stats, records = recount(cases, original, rows, number)
        out[kind] = stats
        verdicts.append(records)
        if score is not None:
            run = results["runs"][number - 1]
            check(dict(stats["counts"]) == run["counts"] and
                  {k: dict(v) for k, v in stats["by_language"].items()} == run["by_language"],
                  "recount differs from Veritas")
    a, b = verdicts
    paired = Counter()
    for uid in cases:
        x, y = a[uid]["passed"], b[uid]["passed"]
        paired["both" if x and y else "window_only" if x else "gru_only" if y else "neither"] += 1
        paired["new_unsupported"] += b[uid]["unsupported_number"] and not a[uid]["unsupported_number"]
        paired["resolved_unsupported"] += a[uid]["unsupported_number"] and not b[uid]["unsupported_number"]
    out["paired"] = paired
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--score", type=Path, help="also reconcile every verdict and aggregate with grading output")
    ap.add_argument("--out", type=Path, help="write the recount to a new JSON file")
    args = ap.parse_args()
    result = analyze(args.score)
    if args.out is not None:
        with args.out.open("xb") as file:
            file.write(canonical(result) + b"\n")
    for model in REPLIES:
        r = result[model]
        print(model, r["counts"]["passed"], "/", r["counts"]["total"])
        print({k: v["passed"] for split in ("by_language", "by_style") for k, v in r[split].items()})
        print(dict(r["extra"]), dict(r["direct_to_excluded"]))
    print("Same requests", dict(result["paired"]))
