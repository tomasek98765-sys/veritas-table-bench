"""Independent hand-keyed checks for release builds. Never infer expected groups from the grader."""
from __future__ import annotations

from collections import Counter
import itertools
import json

from veritas.evidence import judge
from veritas.evidence_examples import examples

# Each entry represents one complete proof. No row order assumption is allowed.
PRICES = ("AB", "A", "B", "A", "B", "C", "B")
REFERENCE = {
    **{f"p{i:02}": [("10", "JPY", (c,)) for c in options] for i, options in enumerate(PRICES, 1)},
    "p08": [("10", "JPY", ("A", "B"))],
    "p09": [("10", "JPY", ("A", "B"))],
    "e01": [("43.2", "years", ("CZ0413",))],
    "e02": [("43.2", "years", ("S1",)), ("43.2", "years", ("S2",))],
    "e03": [("3", "districts", ("D1", "D3", "D5"))],
    "e04": [("43.2", "years", ("L1", "Y1"))],
    "e05": [("Buk", "district", ("D3",))],
    "e06": [("10", "points", ("N1",)), ("10", "points", ("N2",))],
    "e07": [("10", "points", ("N1", "N2"))],
    "e08": [("10", "points", ("N1",)), ("10", "points", ("N2",))],
    "e09": [("10", "points", ("N1", "N2"))],
    "e10": [("2", "legs", ("R1", "R2")), ("2", "legs", ("R3", "R4"))],
    "e11": [("19", "min", ("T1",)), ("24", "min", ("T2",))],
    "e12": [("12", "kg", ("B1", "B3")), ("17", "kg", ("B2", "B4"))],
    "e13": [("3", "districts", ("D1", "D2", "D3", "D4", "D5"))],
}


def check(condition, name):
    if not condition:
        raise ValueError(f"evidence regression: {name}")


def probes(case, answers):
    ids = [r["id"] for r in case["rows"]]
    groups = [set(g) for _, _, g in answers]
    bad_value = "wrong" if case["op"] == "argmax" else "-999"
    candidates = sorted({(a, u) for a, u, _ in answers})
    for value, unit in candidates + [(bad_value, candidates[0][1]), (candidates[0][0], "BAD")]:
        proof = [set(g) for a, u, g in answers if (a, u) == (value, unit)]
        for size in range(len(ids) + 1):
            for subset in itertools.combinations(ids, size):
                cited = set(subset)
                answer = dict(id=case["id"], status="answer", value=value, unit=unit, citations=list(subset))
                want = dict(answer_correct=bool(proof), evidence_sufficient=any(cited >= g for g in groups),
                            evidence_exact=cited in groups, joint=any(cited >= g for g in proof),
                            passed=cited in proof)
                yield answer, want


def grid(cases):
    """Fixed 6 x 3 replies. Compare deliberately weak rules against the manual matrix."""
    matrix = {}
    shortcuts = {k: [0, 0] for k in ("amount", "first", "exclude", "plan", "day", "complete")}
    for uid in ("p01", "p02", "p03", "p04", "p05", "p06"):
        case = cases[uid]
        expected = [group[0] for _, _, group in REFERENCE[uid]]
        hits = {}
        for r in case["rows"]:
            rid = r["id"]
            valid = rid in expected
            actual = judge(case, dict(id=uid, value="10", unit="JPY", citations=[rid], status="answer"))
            check(actual["passed"] == valid, (uid, rid, actual))
            hits[rid] = valid
            allowed = rid not in case["exclude"]
            checks = dict(amount=r["value"] == "10" and r["unit"] == "JPY", first=rid == expected[0],
                          exclude=allowed, plan=allowed and r["plan"] == case["query"]["plan"],
                          day=allowed and case["query"]["day"] in r["days"], complete=actual["passed"])
            for name, result in checks.items():
                if result != valid:
                    shortcuts[name][int(valid)] += 1
        matrix[uid] = hits
    check(shortcuts == dict(amount=[11, 0], first=[0, 1], exclude=[9, 0], plan=[2, 0], day=[7, 0],
                            complete=[0, 0]), ("price controls", shortcuts))
    return dict(matrix=matrix, errors_false_accept_then_reject=shortcuts)


def districts():
    """Compare every original answerable Districts item with the new lookup contract."""
    from experiments.districts import audit as old

    data = old.audit(old.ROOT / "frozen")
    archived = old.lines(old.ROOT / "results/cases.jsonl")
    decisions = {(r["request"], r["run"]): r for r in archived}
    check(len(archived) == len(decisions) == 1152, "Districts archive")
    totals = {}
    for number, name in enumerate(old.FILES, 1):
        inputs = old.transcripts(name, data, number)
        counts = Counter()
        for uid, c in data.items():
            if c["expected"]["status"] != "answer":
                continue
            factors = c["factors"]
            year = str(factors["year"])
            rows = [dict(r, code=r["id"], year=year) for r in c["rows"]]
            task = dict(id=uid, op="lookup", rows=rows,
                        query=dict(code=c["query"]["id"], label=c["query"]["label"], year=year),
                        exclude=[factors["competitor"]] if factors["style"] == "excluded" else [])
            reference = old.observation(c, inputs[uid])
            old.verify_case(c, reference, decisions[uid, number], number)
            row = judge(task, json.loads(inputs[uid]))
            check(row["passed"] == decisions[uid, number]["passed"]
                  and row["answer_correct"] == reference["value_ok"], (name, c["case"], row))
            counts["checked"] += 1
            counts["passed"] += int(row["passed"])
            counts["correct_value_wrong_proof"] += int(row["answer_correct"] and not row["passed"])
        check(counts["checked"] == 192, name)
        totals[name] = dict(counts)
    return totals


def audit():
    cases = {c["id"]: c for c in examples()}
    check(cases.keys() == REFERENCE.keys(), "missing or extra exercise")
    counts = Counter()
    for uid, case in cases.items():
        rows = case["rows"]
        orders = itertools.permutations(rows) if case["op"] == "price" else (rows, rows[::-1])
        for order in orders:
            current = dict(case, rows=list(order))
            for answer, want in probes(current, REFERENCE[uid]):
                result = judge(current, answer)
                check(all(result[key] == expected for key, expected in want.items())
                      and bool(result["errors"]) != want["passed"], (uid, answer, want, result))
                counts["valid" if want["passed"] else "invalid"] += 1
            base, unit, _ = REFERENCE[uid][0]
            row = rows[0]["id"]
            reply = dict(id=uid, status="answer", value=base, unit=unit, citations=["not-a-row"])
            check(not judge(current, reply)["passed"], (uid, "unknown citation"))
            counts["unknown"] += 1
            try:
                judge(current, dict(reply, citations=[row, row]))
            except ValueError as exc:
                check("duplicate citations" in str(exc), (uid, str(exc)))
                counts["duplicates"] += 1
            else:
                check(False, (uid, "repeated row silently deduplicated"))
    return dict(cases=len(cases), counts=dict(counts), districts=districts(), **grid(cases))


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True))
