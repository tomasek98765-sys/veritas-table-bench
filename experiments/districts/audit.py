"""Reconstruct the archived Districts experiment from first replies. Standard library only.

This check is specific to the exact, pinned transcripts. Use Veritas to parse
new submissions. Here we separately check every original response and verdict.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from decimal import Decimal
import json
from pathlib import Path

from experiments.signal48.audit import verdict
from .audit_inputs import ROOT, audit, canon, check, lines, read_pins, sha

FILES = {
    "window": ("5f2607c36098eb8fdae7c51e62a86007de3df473d70432def4a38b8b30e8b3fe",
               "e63fbc8c0a20e37e6dc5003152b61f8adfcf61064737139d089ff6aad65496ab"),
    "gru": ("2c775baa9138dfb5a10cf19bdc0b06c92018ec9c8074164c2aaa2c1ec9f22f5d",
            "02370c20f54f2dcaa27e6baab122077df6ce3b0ea8e34d42f6c09f2ce0d3fd61"),
}


def transcripts(kind, cases, number):
    original = ROOT / "original"
    plan = json.loads((ROOT / "frozen/plan.json").read_bytes())
    raw = (original / kind / "responses.jsonl").read_bytes()
    receipt = (original / f"{kind}-receipt.json").read_bytes()
    check((sha(raw), sha(receipt)) == FILES[kind], "changed transcript or receipt")
    record = json.loads(receipt)
    inputs = record["inputs"]
    for name, file in [
        ("weights.npz", ROOT.parent / f"signal48/weights/{kind}.npz"),
        ("model.py", ROOT.parent / "signal48/model.py"), ("invoke.py", ROOT / "invoke.py"),
        ("CREDIT.txt", ROOT / "CREDIT.txt"), ("assignment/Reader.zip", ROOT / "frozen/Districts-576.zip"),
        ("assignment/assignment.json", ROOT / "frozen" / kind / "assignment.json")
    ]:
        check(sha(file.read_bytes()) == inputs[name], "different reader material")
    session = record["session"]
    condition = dict(plan["systems"][number - 1], date="2026-12-25")
    check(condition["revision"] == "sha256=" + inputs["weights.npz"]
          and condition["parameters"]["model_source_sha256"] == inputs["model.py"], "different model")
    shared = dict(system=condition, requests_sha256=plan["requests_sha256"], count=len(cases),
                  protocol=plan["protocol"])
    check(session == dict(shared, schema="veritas-reader-v1", version=plan["version"]),
          "session differs from plan")
    manifest = dict(shared, schema="veritas-submission-v1", responses_sha256=sha(raw))
    check((original / kind / "run.json").read_bytes() == canon(manifest) + b"\n", "manifest differs")
    previous = sha(canon(session) + b"\n")
    check(record["initial"] == previous, "session hash differs")
    replies = {}
    for uid, line in zip(sorted(cases), raw.splitlines(keepends=True), strict=True):
        r = json.loads(line)
        check(line == canon(r) + b"\n" and r["id"] == uid and r["prompt_sha256"] == cases[uid]["prompt_hash"]
              and r["outcome"] == "response", "altered first attempt")
        marker = sha(previous.encode() + canon([uid, r["prompt_sha256"]]))
        previous = sha(marker.encode() + line)
        replies[uid] = r["output"]
    check((len(replies), marker, previous) == (record["attempts"], record["last_start"], record["last_reply"]),
          "attempt sequence changed")
    return replies


def observation(c, text):
    meta = c["factors"]
    excluded = meta["competitor"] if meta["style"] == "excluded" else None
    # The earlier independent scorer accepts exactly the vocabulary used by
    # these two local decoders. It has no import from the benchmark package.
    m, extra, weak = verdict(dict(c, excluded=excluded), text)
    p = json.loads(text)
    missed = extra["right_number_unit_wrong_citations"]
    category = None
    cited = p["citations"]
    if missed:
        if not cited:
            category = "missing"
        elif len(cited) != 1 or cited[0] not in {r["id"] for r in c["rows"]}:
            category = "other"
        elif m["number_in_cited_row"]:
            category = "same_age"
        else:
            category = "different_age"
    absent = m["invalid"]
    copied = bool(not absent and excluded and cited == [excluded] and p["status"] == "answer"
                  and m["number_in_cited_row"])
    # The two constructs below isolate the value-only check from a correct
    # decision in a conflict, where no numeric answer should be present.
    weak_answer = bool(m["answer_passed"] or missed)
    if weak_answer:
        check(Decimal(p["value"]) == Decimal(c["expected"]["value"]) and p["unit"] == "years",
              "inconsistent weak answer")
    return dict(counts=m, weak=sorted(weak), detail=extra, category=category, value_ok=weak_answer,
                copied_exclusion=copied, masked=bool(copied and missed), failed=not m["passed"])


def verify_case(c, record, saved, index):
    m = record["counts"]
    check(saved["case"] == c["case"] and saved["request"] == c["request"] and saved["run"] == index
          and saved["lang"] == c["lang"] and saved["suite"] == "custom"
          and saved["passed"] is m["passed"] and saved["unsupported_number"] is m["unsupported_number"]
          and saved["failure"] == ("invalid_format" if m["invalid"] else None)
          and sorted(saved["weak_checks_passed"]) == record["weak"],
          "inconsistent verdict for " + c["request"])


def recount(cases, raw, rows, number):
    totals, details = Counter(), Counter()
    by_lang, by_style = defaultdict(Counter), defaultdict(Counter)
    changes, matched = Counter(), Counter()
    errors = Counter(same_age=0, different_age=0, missing=0, other=0)
    pairs, answers, wordings, by_id = defaultdict(list), defaultdict(dict), defaultdict(dict), {}
    masked_ids = []
    for uid, c in cases.items():
        rec = observation(c, raw[uid])
        by_id[uid] = rec
        m, meta = rec["counts"], c["factors"]
        if rows is not None:
            verify_case(c, rec, rows[number, uid], number)
        lang, style, status = c["lang"], meta["style"], c["expected"]["status"]
        for group in (totals, by_lang[lang], by_style[style]):
            group.update(m)
        details.update(rec["detail"])
        details["answer_value_unit"] += rec["value_ok"]
        details["conflict_right_decision_wrong_rows"] += status == "conflict" and m["decision_correct"] and rec["failed"]
        if rec["category"]:
            errors[rec["category"]] += 1
        wordings[meta["target"], meta["year"], lang, status][style] = rec
        if status != "unknown":
            pairs[meta["target"], meta["year"], lang, style].append(m["passed"])
        if status == "answer" and style == "excluded":
            answers[meta["match"], meta["direction"], lang][meta["tied"]] = (uid, rec)
    for (_, _, lang, style), pair in pairs.items():
        check(len(pair) == 2, "missing minimal pair")
        for group in (totals, by_lang[lang], by_style[style]):
            group["pair_total"] += 1
            group["pairs_passed"] += all(pair)
    for group in wordings.values():
        a, b = [group[k]["counts"]["passed"] for k in ("direct", "excluded")]
        changes["both" if a and b else "lost" if a else "gained" if b else "neither"] += 1
    for key in sorted(answers):
        uid, tied = answers[key][True]
        other_uid, separated = answers[key][False]
        matched["total"] += 1
        matched["copied_in_other_year"] += separated["copied_exclusion"]
        matched["masked"] += tied["masked"]
        matched["masked_then_still_copied"] += tied["masked"] and separated["copied_exclusion"]
        matched["masked_then_exact"] += tied["masked"] and not separated["failed"]
        if tied["masked"]:
            masked_ids.append([uid, other_uid])
    check(matched["total"] == 48 and sum(changes.values()) == 288 and totals["pair_total"] == 192,
          "incomplete comparisons")
    check(sum(errors.values()) == details["answer_value_unit"] - totals["answer_passed"],
          "wrong evidence cases do not reconcile")
    return dict(counts=totals, by_language=dict(by_lang), by_style=dict(by_style), details=details,
                wrong_rows=errors, matched=matched, masked_and_counterpart=masked_ids,
                direct_to_excluded=changes), by_id


def analyze(score=None):
    cases = audit(ROOT / "frozen")
    pins = read_pins(ROOT / "frozen")
    rows = None
    if score is not None:
        report = json.loads((score / "study.json").read_bytes())
        check(report["plan"]["sha256"] == pins["plan"] and report["plan"]["expected_digest_supplied"]
              and len(report["runs"]) == 2, "different registered plan or readers")
        saved = lines(score / "cases.jsonl")
        rows = {(r["run"], r["request"]): r for r in saved}
        check(len(rows) == len(saved) == 1152, "incomplete verdicts")
    paired, output, records = Counter(), {}, {}
    for number, kind in enumerate(FILES, 1):
        raw = transcripts(kind, cases, number)
        summary, records[kind] = recount(cases, raw, rows, number)
        output[kind] = summary
        if score is not None:
            run = report["runs"][number - 1]
            for field in ("counts", "by_language"):
                check(canon(run[field]) == canon(summary[field]), "totals differ for " + field)
            check(run["manifest"] == json.loads((ROOT / "original" / kind / "run.json").read_bytes()),
                  "different submission")
    for uid in cases:
        a, b = [records[k][uid]["counts"] for k in FILES]
        x, y = a["passed"], b["passed"]
        paired["both" if x and y else "window_only" if x else "gru_only" if y else "neither"] += 1
        paired["new_unsupported"] += b["unsupported_number"] and not a["unsupported_number"]
        paired["resolved_unsupported"] += a["unsupported_number"] and not b["unsupported_number"]
    output["paired"] = paired

    def order(uid):
        c = cases[uid]
        return c["factors"]["match"], c["factors"]["direction"], c["lang"]

    ids = sorted((uid for uid, c in cases.items() if c["expected"]["status"] == "answer"
                  and c["factors"]["style"] == "excluded" and c["factors"]["tied"]), key=order)
    first = next(((uid, kind) for uid in ids for kind in FILES if records[kind][uid]["masked"]), (ids[0], None))
    output["example"] = dict(request=first[0], reader=first[1])
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", type=Path, help="reconcile with a saved score directory")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = analyze(args.score)
    if args.out:
        with args.out.open("xb") as stream:
            stream.write(canon(result) + b"\n")
    else:
        print(json.dumps(result, indent=2))
