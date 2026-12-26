"""Reconstruct the archived public development exercise and audit each first attempt independently."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
from decimal import Decimal
import io
import json
from pathlib import Path
import re

from experiments.districts.collect import inventory
from tools import value_local, value_probe
from veritas.cli import _new_output
from veritas.protocol import Requests, digest, encoded, read_file, unpack
from veritas.submission import Submission

HERE = Path(__file__).resolve().parent
TABLE = HERE.parents[1] / "examples/value-exercise.csv"
FROZEN = HERE / "frozen"
ORIGINAL = HERE / "original"
PLAN = "3ce7ee48d3fa6c56ce641623e9087cb2d7128554131be2d1c5c08d39f7a60129"
FIRST = "0b7cb9fc9a2ef0e09525152786c4ef8b00b011cb674e26b90be0f32a3fec1393"
RESULT = "b2a4f65a28cfc0ad510064a61fe1e38a95372f148681e776b153946ef9c9d431"
OBSERVED = "0ef43f396510c3d5f788685e5ea180570ea0646235f2fa7aa8224af328c8348e"
READERS = ("window", "gru")


def check(ok, label):
    if not ok:
        raise ValueError(label)


def tree(folder):
    return {f.relative_to(folder).as_posix(): read_file(f) for f in folder.rglob("*") if f.is_file()}


def original():
    first = read_file(HERE / "first.json")
    check(digest(first) == FIRST and encoded(inventory(tree(ORIGINAL))) + b"\n" == first, "first returns changed")
    check(digest(read_file(FROZEN / "value-plan.json")) == PLAN, "incorrect exercise plan")
    manifest = json.loads(read_file(FROZEN / "registration/registration.json"))
    operators, pins = value_local.operators(FROZEN, manifest)
    packet = Requests.load(FROZEN / "registration/reader-1/Reader.zip")
    check(pins["task"] == "888cd79194dea60c73323ccca568068fe2b05860687d891e26e2dfcc7f0e60c2"
          and len(packet.records) == 96, "different request packet")
    runs = []
    for name in READERS:
        run = Submission.load(packet, ORIGINAL / name)
        rec = json.loads(read_file(ORIGINAL / f"{name}-receipt.json"))
        check(rec["inputs"] == inventory(operators[name]) and rec["attempts"] == 96,
              "different operator or request count")
        check(rec["session"]["system"] == run.system and run.system["exposure"] == "public"
              and rec["session"]["requests_sha256"] == packet.sha256, "wrong development metadata")
        previous = digest(encoded(rec["session"])+b"\n")
        check(previous == rec["initial"], "changed session")
        for raw in run.bytes().splitlines(keepends=True):
            record = json.loads(raw)
            start = digest(previous.encode() + encoded([record["id"], record["prompt_sha256"]]))
            previous = digest(start.encode() + raw)
        check((start, previous) == (rec["last_start"], rec["last_reply"]), "attempt chain changed")
        runs.append(run)
    return packet, runs


def selectors(question, rows):
    """Parse only these two exact exercise templates. Rebuild decisions from the visible rows."""
    patterns = {
        "cs": r"Jakou hodnotu má v této simulované tabulce položka „(\w+)“ \(kód (M-\d+)\)\? Vynech položku „(\w+)“ \(kód (M-\d+)\)\.",
        "en": r"In this simulated table, what is the value for “(\w+)” \(code (M-\d+)\)\? Exclude “(\w+)” \(code (M-\d+)\)\.",
    }
    match = re.fullmatch(patterns[question["lang"]], question["question"])
    check(match, "unexpected question text")
    label, code, ignored, excluded = match.groups()
    visible = {r["id"]:r for r in rows}
    check(len(visible) == 3 and visible[excluded]["label"] == ignored and code != excluded
          and label != ignored and code in visible, "ambiguous exclusion")
    name = next((r["id"] for r in rows if r["label"] == label), None)
    if name is None:
        return "unknown", set(), code, excluded
    if name != code:
        return "conflict", {name,code}, name, excluded
    return "answer", {code}, code, excluded


def input_audit(packet):
    source = list(csv.DictReader(io.StringIO(TABLE.read_text(encoding="utf-8"))))
    check(len(source) == 4, "expected the four public rows")
    by_id = {row["id"]:row for row in source}
    seen, audit = Counter(), {}
    for request in packet.records:
        q, rows = unpack(request)
        kind, citations, target, exclude = selectors(q, rows)
        index = {x["id"]:x for x in rows}
        order = [x["id"] for x in source]
        offset = order.index(target)
        rotate = order[offset:]+order[:offset]
        check(exclude == rotate[1] and [x["id"] for x in rows] == [x for x in order if x != rotate[3]],
              "unexpected visible rows")
        check(all(dict(r, value=by_id[r["id"]]["value"]) == by_id[r["id"]] and
                  (r["id"] == exclude or r == by_id[r["id"]]) for r in rows), "changed target or context")
        if kind == "unknown":
            check(by_id[rotate[3]]["label"] in q["question"], "incorrect missing name")
        amount = Decimal(index[exclude]["value"])
        check(amount in {Decimal(by_id[k]["value"]) for k in (target, exclude)}, "different excluded value")
        same = amount == Decimal(index[target]["value"])
        seen[target,q["lang"],kind,same] += 1
        audit[q["id"]] = kind, citations, index, q["lang"]
    check(len(seen) == 48 and set(seen.values()) == {2}, "missing or repeated controls")
    return audit


def verdict(row, case):
    """A second adjudicator for the observed JSON shapes only. Reject any unrecognized format."""
    expected, required, table, lang = case
    body = json.loads(row["output"])
    check(row["outcome"] == "response" and body["id"] == row["id"] and
          set(body) == {"id","value","unit","citations","status"}, "unrecognized attempt")
    ids = body["citations"]
    check(set(ids) <= table.keys() and body["status"] in ("answer", "conflict"), "unrecognized response")
    numeric = body["status"] == "answer"
    if numeric:
        check(len(ids) == 1 and body["value"] is not None, "malformed recorded number")
        source = table[ids[0]]
        supported = Decimal(source["value"]) == Decimal(body["value"]) and source["unit"] == body["unit"]
        invalid = False
    else:
        supported = False
        invalid = len(ids) != len(set(ids)) or body["value"] is not None or body["unit"] is not None
    exact = not invalid and expected == body["status"] and set(ids) == required and (not numeric or supported)
    return dict(lang=lang, expected=expected, passed=exact, invalid=invalid, cited=supported,
                unsupported=numeric and expected != "answer")


def reconcile(packet, runs, report):
    audit = input_audit(packet)
    rows = [json.loads(s) for s in read_file(report / "standard/cases.jsonl").splitlines()]
    result = []
    for n, run in enumerate(runs, 1):
        standard = {r["request"]:r for r in rows if r["run"] == n}
        check(standard.keys() == audit.keys() == run.responses.keys() and len(rows) == 192, "missing grades")
        totals = Counter()
        for uid, record in run.responses.items():
            alt, actual = verdict(record, audit[uid]), standard[uid]
            check(alt["passed"] == actual["passed"] and alt["invalid"] == (actual["failure"] == "invalid_format")
                  and alt["unsupported"] == actual["unsupported_number"] and alt["lang"] == actual["lang"]
                  and alt["cited"] == ("number_in_cited_row" in actual["weak_checks_passed"]),
                  "individual verdict differs")
            totals[alt["expected"]] += int(alt["passed"])
            totals["invalid"] += int(alt["invalid"])
            totals["unsupported"] += int(alt["unsupported"])
            totals["would_pass"] += int(alt["cited"] and not alt["passed"])
        values = tuple(totals[k] for k in ("answer", "conflict", "unknown", "invalid", "unsupported", "would_pass"))
        check(values == ((32,20,0,12,32,32) if n==1 else (32,16,0,16,32,28)), "different observed counts")
        result.append(dict(totals))
    return result


def reproduce(out, *, inference=False):
    packet, runs = original()
    with _new_output(out) as staged:
        value_probe.score(TABLE, FROZEN, PLAN, [ORIGINAL / name for name in READERS],
                          staged / "report", inspect_language="en")
        report = staged / "report"
        check(digest(read_file(report / "value-check.json")) == RESULT and
              digest(read_file(report / "observations.json")) == OBSERVED, "different observations")
        counts = reconcile(packet, runs, report)
        if inference:
            value_local.collect(TABLE, FROZEN, PLAN, staged / "repeat")
            for name in READERS:
                replies = Path("original") / name / "responses.jsonl"
                check(read_file(staged / "repeat" / replies) == read_file(HERE / replies),
                      "regenerated replies differ")
        receipt = dict(schema="veritas-values-96-audit-v1", public_development=True, first_sha256=FIRST,
                       plan_sha256=PLAN, result_sha256=RESULT, observations_sha256=OBSERVED,
                       verified=192, regenerated=192 if inference else 0, counts=dict(zip(READERS, counts, strict=True)))
        (staged / "audit.json").write_bytes(encoded(receipt)+b"\n")
    return receipt


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--inference", action="store_true", help="replay both model fits locally with NumPy 2.3.5")
    args = cli.parse_args()
    print(json.dumps(reproduce(args.out, inference=args.inference), indent=2))
