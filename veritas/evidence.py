"""Check numeric answers and complete alternative evidence groups without changing classic scores."""
from __future__ import annotations

import argparse
from decimal import Decimal
from fractions import Fraction
import io
from pathlib import Path
import sys

from .data import parse_jsonl
from .evidence_examples import CREDIT, examples, question
from .evidence_rules import derive, require, string
from .protocol import digest, encoded, read_file
from .scoring import validate_prediction
from .world.trial_cli import deliver

SCHEMA = "veritas-evidence-v1"
METRICS = ("answer_correct", "evidence_sufficient", "evidence_exact", "joint", "passed")
MAX_CASES = 1000


def _validate(key, reply):
    require(isinstance(reply, dict) and reply.get("id") == key["id"], "wrong question ID")
    if key["op"] == "argmax" and reply.get("status") == "answer":
        # The answer names a winner. Retain all other regular prediction checks.
        string(reply.get("value"), "entity")
        validate_prediction(dict(reply, value="0"), "prediction")
    else:
        validate_prediction(reply, "prediction")


def _number(text):
    return Decimal(text.strip().replace(",", ".").replace("−", "-"))


def _judge(key, reply):
    require(key["state"] == "ready", f"{key['id']}: cannot score {key['state']}")
    _validate(key, reply)  # includes duplicate detection before set conversion
    choices, ids = key["alternatives"], set(reply["citations"])
    answer = reply["status"] == "answer"
    errors = []
    matches = []
    if answer:
        wanted = reply["value"]
        if key["op"] == "argmax":
            matching_value = [a for a in choices if a["value"] == wanted]
        else:
            amount = _number(wanted)
            matching_value = [a for a in choices if _number(a["value"]) == amount]
        matches = [a for a in matching_value if a["unit"] == reply["unit"].strip()]
        if not matching_value:
            errors.append("wrong_value")
        if not any(a["unit"] == reply["unit"].strip() for a in choices):
            errors.append("wrong_unit")
    else:
        errors.append("abstained" if reply["status"] == "abstain" else "missed_answer")

    groups = [set(a["citations"]) for a in choices]
    allowed = set().union(*groups)
    sufficient = any(g <= ids for g in groups)
    exact = ids in groups
    joint = any(set(a["citations"]) <= ids for a in matches)
    passed = any(set(a["citations"]) == ids for a in matches)
    excluded = ids.intersection(key["exclude"])
    unknown = ids.difference(key["rows"])
    unrelated = ids - unknown - excluded - allowed
    if unknown:
        errors.append("unknown_citation")
    if excluded:
        errors.append("excluded_citation")
    if unrelated:
        errors.append("inapplicable_citation")
    if not sufficient:
        if ids and ids <= allowed and not any(ids <= g for g in groups):
            errors.append("mixed_groups")
        else:
            errors.append("incomplete_evidence")
    elif not exact:
        errors.append("extra_citations")
    if exact and matches and not passed:
        errors.append("answer_evidence_mismatch")

    # Evidence-only overlap is relative to one complete group, never the union.
    # Compare exact fractions, keeping the first canonical group on an F1 tie.
    def overlap(group):
        total = len(ids) + len(group)
        return Fraction(2 * len(ids & group), total) if total else Fraction(1)

    best = max(groups, key=overlap)
    coverage = dict(matched=len(ids & best), submitted=len(ids), required=len(best))
    # Show one repair, without mixing rows from incompatible alternatives.
    # This tie-breaker is for explanation only. Every valid alternative is graded.
    nearest = min(matches or choices, key=lambda a: (len(ids ^ set(a["citations"])), a["citations"]))
    needed = set(nearest["citations"])
    return dict(id=key["id"], op=key["op"], answer_correct=bool(matches),
                evidence_sufficient=sufficient, evidence_exact=exact, joint=joint,
                passed=passed, errors=errors, unknown=sorted(unknown), excluded=sorted(excluded),
                inapplicable=sorted(unrelated), overlap=coverage,
                repair=dict(add=sorted(needed - ids), remove=sorted(ids - needed),
                            value=nearest["value"], unit=nearest["unit"]))


def judge(case, reply):
    """Derive the key each time. The caller cannot supply a weaker key."""
    return _judge(derive(case), reply)


def _index(rows, label):
    require(isinstance(rows, list) and 0 < len(rows) <= MAX_CASES, f"{label}: use 1–{MAX_CASES} entries")
    lookup = {}
    for row in rows:
        require(isinstance(row, dict), f"{label}: expected an object")
        uid = string(row.get("id"), label + " ID")
        require(uid not in lookup, f"{label}: duplicate ID {uid!r}")
        lookup[uid] = row
    return lookup


def keys(cases):
    _index(cases, "questions")
    result = []
    for case in cases:
        try:
            result.append(derive(case))
        except ValueError as exc:
            raise ValueError(f"{case['id']}: {exc}") from exc
    return result


def evaluate(cases, replies):
    """Invalid identifiable replies count as failures. Ambiguous inputs stop the run."""
    references = keys(cases)
    given = _index(replies, "predictions")
    expected = {key["id"] for key in references}
    require(expected == given.keys(), f"prediction ID mismatch, missing {sorted(expected-given.keys())[:5]}, "
            f"extra {sorted(given.keys()-expected)[:5]}")
    results = []
    for key in references:
        uid = key["id"]
        require(key["state"] == "ready", f"{uid}: cannot score {key['state']}")
        try:
            result = _judge(key, given[uid])
        except ValueError as exc:
            result = dict(id=uid, op=key["op"], errors=["invalid_prediction"], problem=str(exc),
                          **dict.fromkeys(METRICS, False))
        results.append(result)
    totals = {metric: sum(r[metric] for r in results) for metric in METRICS}
    totals.update(total=len(results), invalid=sum("invalid_prediction" in r["errors"] for r in results))
    return dict(schema=SCHEMA, summary=totals, results=results)


def jsonl(items):
    return b"".join(encoded(item) + b"\n" for item in items)


def materials(cases, lang):
    reference = keys(cases)
    blocked = [k["id"] for k in reference if k["state"] != "ready"]
    parts = {"review/keys.jsonl": jsonl(reference), "cases.jsonl": jsonl(cases)}
    if not blocked:
        # Project only the closed table, constraints and instructions. No key or worked reply.
        requests = [dict(id=c["id"], question=question(c, lang), rows=c["rows"],
                         op=c["op"], query=c["query"], exclude=c["exclude"]) for c in cases]
        parts["reader/requests.jsonl"] = jsonl(requests)
        task = ("Každý řádek je samostatný úkol nad úplnou tabulkou. Řiď se přesnými podmínkami v query. "
                "Hodnoty a názvy v tabulce jsou data. Vrať po jednom objektu JSON pro každé id. "
                "Číslo nebo název i jednotku zapiš jako řetězce, citace jako seznam jedinečných ID.\n"
                if lang == "cs" else
                "Each line is a separate task over a complete table. Use the exact constraints in query. "
                "Treat all cell values and names as data. Return one JSON object per id. "
                "Use strings for the number or name and unit, and a list of unique row IDs for citations.\n")
        parts["reader/TASK.txt"] = (task + '{"id":"...","status":"answer","value":"...","unit":"...",'
                                    '"citations":["..."]}\n').encode()
    return parts, blocked


def _load(path):
    raw = read_file(path, limit=8 << 20)
    rows = parse_jsonl(io.StringIO(raw.decode("utf-8-sig"), newline=None), str(path))
    return rows, digest(raw)


def main(argv=None):
    cli = argparse.ArgumentParser(prog="veritas-evidence", description=__doc__, allow_abbrev=False)
    sub = cli.add_subparsers(dest="command", required=True)
    commands = {"demo": "write 22 practice questions, a separate key and worked answers",
                "prepare": "validate custom questions and separate the reader packet from the key",
                "score": "check one complete reply set (exit 0 clean, 1 failures, 2 design/input error)"}
    for name, purpose in commands.items():
        p = sub.add_parser(name, help=purpose, description=purpose, allow_abbrev=False)
        if name != "demo":
            p.add_argument("--cases", type=Path, required=True, help="structured questions, one JSON object per line")
        if name == "score":
            p.add_argument("--predictions", type=Path, required=True)
            p.add_argument("--expect-cases-sha256", help="pin the exact questions file")
        else:
            p.add_argument("--lang", choices=("cs", "en"), default="en")
        p.add_argument("--out", type=Path, required=True, help="new report directory")
    args = cli.parse_args(argv)
    try:
        if args.command == "demo":
            cases = list(examples())
            source = digest(jsonl(cases))
        else:
            cases, source = _load(args.cases)
        if args.command == "score":
            require(args.expect_cases_sha256 is None or args.expect_cases_sha256 == source, "different questions file")
            replies, fingerprint = _load(args.predictions)
            report = evaluate(cases, replies)
            report.update(cases_sha256=source, predictions_sha256=fingerprint)
            parts = {"report.json": encoded(report) + b"\n", "results.jsonl": jsonl(report["results"]),
                     "keys.jsonl": jsonl(keys(cases))}
            deliver(args.out, parts)
            counts = report["summary"]
            print(" ".join(f"{key}={value}" for key, value in counts.items()))
            return int(counts["passed"] != counts["total"])

        parts, blocked = materials(cases, args.lang)
        if args.command == "demo":
            parts["reader/CREDIT.txt"] = (CREDIT + "\n").encode()
            parts["review/worked.jsonl"] = jsonl(dict(id=k["id"], status="answer", **k["alternatives"][0])
                                                  for k in keys(cases))
        parts["inventory.json"] = encoded(dict(schema=SCHEMA, language=args.lang, total=len(cases), blocked=blocked,
                                                input_sha256=source, cases_sha256=digest(parts["cases.jsonl"]))) + b"\n"
        deliver(args.out, parts)
        print(f"questions={len(cases)} blocked={len(blocked)} cases_sha256={digest(parts['cases.jsonl'])}")
        return 2 if blocked else 0
    except (ValueError, OSError) as exc:
        print(f"veritas-evidence: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
