"""Check numeric answers and complete alternative evidence groups without changing classic scores."""
from __future__ import annotations

import argparse
from decimal import Decimal
from fractions import Fraction
import io
from pathlib import Path
import sys

from .data import parse_jsonl
from .evidence_examples import CREDIT, example_pair, examples, question
from .evidence_rules import derive, require, string
from .protocol import digest, encoded, read_file
from .scoring import validate_prediction
from .world.trial_cli import deliver

SCHEMA = "veritas-evidence-v1"
PAIR_SCHEMA = "veritas-evidence-comparison-v1"
OUTCOMES = ("both_pass", "only_first", "only_second", "both_fail", "invalid")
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
    references = _ready(cases)
    return _evaluate(references, _aligned(references, replies))


def _ready(cases):
    references = keys(cases)
    for k in references:
        require(k["state"] == "ready", f"{k['id']}: cannot score {k['state']}")
    return references


def _aligned(references, replies):
    given = _index(replies, "predictions")
    expected = {key["id"] for key in references}
    require(expected == given.keys(), f"prediction ID mismatch, missing {sorted(expected-given.keys())[:5]}, "
            f"extra {sorted(given.keys()-expected)[:5]}")
    return given


def _evaluate(references, given):
    results = []
    for key in references:
        uid = key["id"]
        try:
            result = _judge(key, given[uid])
        except ValueError as exc:
            result = dict(id=uid, op=key["op"], errors=["invalid_prediction"], problem=str(exc),
                          **dict.fromkeys(METRICS, False))
        results.append(result)
    totals = {metric: sum(r[metric] for r in results) for metric in METRICS}
    totals.update(total=len(results), invalid=sum("invalid_prediction" in r["errors"] for r in results))
    return dict(schema=SCHEMA, summary=totals, results=results)


def _difference(op, first, second):
    """Compare only validated fields using the grading semantics, including long decimals."""
    def fields(p):
        if p["status"] != "answer":
            return p["status"], None, None
        value = p["value"] if op == "argmax" else _number(p["value"])
        return p["status"], value, p["unit"].strip()

    names = ("status", "value", "unit")
    changed = [name for name, a, b in zip(names, fields(first), fields(second), strict=True) if a != b]
    a, b = set(first["citations"]), set(second["citations"])
    if a != b:
        changed.append("citations")
    return dict(changed=changed, first_only=sorted(a - b), second_only=sorted(b - a), shared=sorted(a & b))


def compare(cases, first, second):
    """Grade both complete sets on one table per ID. Never align by file order."""
    return _compare(_ready(cases), first, second)


def _compare(references, first, second):
    left, right = _aligned(references, first), _aligned(references, second)
    a, b = _evaluate(references, left), _evaluate(references, right)
    counts = dict.fromkeys(OUTCOMES, 0)
    pairs = []
    for x, y in zip(a["results"], b["results"], strict=True):
        uid = x["id"]
        if "invalid_prediction" in x["errors"] or "invalid_prediction" in y["errors"]:
            outcome, difference = "invalid", None
        else:
            if x["passed"]:
                outcome = "both_pass" if y["passed"] else "only_first"
            else:
                outcome = "only_second" if y["passed"] else "both_fail"
            difference = _difference(x["op"], left[uid], right[uid])
        counts[outcome] += 1
        pairs.append(dict(id=uid, outcome=outcome, difference=difference, first=x, second=y))
    return dict(schema=PAIR_SCHEMA, summary=dict(total=len(pairs), **counts),
                first=a["summary"], second=b["summary"], results=pairs)


def jsonl(items):
    return b"".join(encoded(item) + b"\n" for item in items)


# Guidance belongs to the reviewer only. Keep the machine-readable reasons
# stable while making blocked cases actionable before any answers are collected.
GUIDANCE = {
    "ready": ("A complete permitted proof exists.", "Existuje úplný přípustný důkaz."),
    "no_rule": ("Check the day and plan or supply the missing pricing rule.",
                "Zkontroluj den a tarif nebo doplň chybějící pravidlo."),
    "no_match": ("No solution meets the conditions. Check the selection and table coverage.",
                 "Žádné řešení nevyhovuje. Zkontroluj výběr a úplnost tabulky."),
    "no_permitted_citation": ("Check the citation restrictions. No complete proof is permitted.",
                              "Prověř omezení citací. Žádný úplný důkaz není přípustný."),
    "selector_conflict": ("The code and name point to different rows. Correct the lookup or ask for conflict detection.",
                          "Kód a název ukazují na různé řádky. Oprav výběr nebo zadej rozpoznání rozporu."),
    "ambiguous_identity": ("Resolve the name-to-code mapping before joining.",
                           "Před spojením tabulek vyjasni přiřazení názvu ke kódu."),
    "non_unique_rule": ("Several rules match. Clarify the priority or the overlap policy.",
                        "Vyhovuje několik pravidel. Upřesni jejich přednost nebo podmínky překryvu."),
    "ambiguous_price": ("Resolve conflicting prices or units. A citation ban cannot remove a rule.",
                        "Vyřeš rozpor cen nebo jednotek. Zákaz citace neruší platnost pravidla."),
    "conflicting_values": ("Reconcile the conflicting values or units for this selection.",
                           "Vyřeš rozpor v hodnotách nebo jednotkách vybraných záznamů."),
    "selection_unobserved": ("Provide the billing record or ask which rules could apply.",
                             "Doplň záznam o účtování nebo se zeptej, která pravidla mohla platit."),
    "mixed_or_unexpected_units": ("Check the requested unit and every row in the group.",
                                  "Zkontroluj požadovanou jednotku a všechny řádky skupiny."),
    "cap_violated": ("The data exceed the stated cap. Verify the cap and the scores.",
                     "Data přesahují zadaný strop. Ověř horní hranici a výsledky."),
}


def materials(cases, lang):
    require(lang in ("cs", "en"), "use cs or en")
    reference = keys(cases)
    blocked = [k["id"] for k in reference if k["state"] != "ready"]
    parts = {"review/keys.jsonl": jsonl(reference), "cases.jsonl": jsonl(cases)}
    parts["review/checks.jsonl"] = jsonl(
        dict(id=k["id"], state=k["state"], alternatives=len(k["alternatives"]),
             guidance=GUIDANCE[k["state"]][1 if lang == "cs" else 0])
        for k in reference
    )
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
                "compare": "compare two sets on the same questions (exit 1 for invalid pairs or second-set failures)",
                "score": "check one complete reply set (exit 0 clean, 1 failures, 2 design/input error)"}
    for name, purpose in commands.items():
        p = sub.add_parser(name, help=purpose, description=purpose, allow_abbrev=False)
        if name != "demo":
            p.add_argument("--cases", type=Path, required=True, help="structured questions, one JSON object per line")
        if name in ("score", "compare"):
            if name == "score":
                p.add_argument("--predictions", type=Path, required=True)
            else:
                p.add_argument("--first", type=Path, required=True, help="first set of replies (JSONL)")
                p.add_argument("--second", type=Path, required=True, help="second set of replies (JSONL)")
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
        if args.command in ("score", "compare"):
            require(args.expect_cases_sha256 is None or args.expect_cases_sha256 == source, "different questions file")
            # Refuse a broken design before even opening a predictions file.
            reference = _ready(cases)
            if args.command == "compare":
                first, a = _load(args.first)
                second, b = _load(args.second)
                report = _compare(reference, first, second)
                report.update(cases_sha256=source, first_sha256=a, second_sha256=b)
                failed = report["summary"]["invalid"] or report["second"]["passed"] != len(reference)
            else:
                replies, fingerprint = _load(args.predictions)
                report = _evaluate(reference, _aligned(reference, replies))
                report.update(cases_sha256=source, predictions_sha256=fingerprint)
                failed = report["summary"]["passed"] != len(reference)
            parts = {"report.json": encoded(report) + b"\n", "results.jsonl": jsonl(report["results"]),
                     "keys.jsonl": jsonl(reference)}
            deliver(args.out, parts)
            counts = report["summary"]
            print(" ".join(f"{key}={value}" for key, value in counts.items()))
            return int(bool(failed))

        parts, blocked = materials(cases, args.lang)
        if args.command == "demo":
            parts["reader/CREDIT.txt"] = (CREDIT + "\n").encode()
            pairs = [example_pair(c["id"]) for c in cases]
            for i, name in enumerate(("first", "second")):
                parts[f"review/{name}.jsonl"] = jsonl(pair[i] for pair in pairs)
            parts["review/worked.jsonl"] = jsonl(dict(id=k["id"], status="answer", **k["alternatives"][0])
                                                  for k in keys(cases))
        parts["inventory.json"] = encoded(dict(schema=SCHEMA, language=args.lang, total=len(cases), blocked=blocked,
                                                input_sha256=source, cases_sha256=digest(parts["cases.jsonl"]))) + b"\n"
        deliver(args.out, parts)
        print(f"questions={len(cases)} blocked={len(blocked)} cases_sha256={digest(parts['cases.jsonl'])}")
        if blocked:
            print("See review/checks.jsonl for design issues. No reader packet was written.", file=sys.stderr)
        return 2 if blocked else 0
    except (ValueError, OSError) as exc:
        print(f"veritas-evidence: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
