"""Recount the Placement register using only frozen files, with no neural runtime."""

from __future__ import annotations

from collections import Counter, defaultdict
from itertools import product
import json

from experiments.cells.audit import examine
from experiments.filters.audit import transcript
from .audit_inputs import FROZEN, PINS, ROOT, audit, canon, check, registration, sha

OUTPUTS = {
    "window": "597dc873d394cf95805cc05df33f7b3c9dae277e61e95ab42ea9581291ea4cbc",
    "gru": "5e51fcaa4450a9fe0b3074a975b4b61b8e28d20d0e9bf8c92ee83d1dd5824d1f",
    "both": "9912dea14b7ece2cd5a46538c4a710a2b6fb31a6dce476fa0a021595d3c9a03e",
}
RECEIPTS = {
    "window": "1ec135b8552d0dc53180ba7262f30f8e3d0c93cb9b13775998ee73eb3ddd53dc",
    "gru": "5371e14bb27d859467323b1e711823ff1a0907d648bff73455768f072b5603b1",
}
RULES = {"both": "15d23a0ecd6df55bae387752e09c2849921798de4d602b458af9ac637ba77dad"}
NOTES = ("source", "selectors")
POSITIONS = ("before", "after")


def counts(rows):
    return dict(n=len(rows), passed=sum(r["passed"] for r in rows), invalid=sum(r["invalid"] for r in rows),
                duplicate=sum(r["repeated"] for r in rows), unsupported=sum(r["unsupported"] for r in rows),
                unknown=sum(r["decision"] == "unknown" and not r["invalid"] for r in rows))


def paired(rows):
    by_key = {(r["original"], r["position"]): r for r in rows}
    keys = sorted({r["original"] for r in rows})
    check(len(keys) == 48 and len(by_key) == len(rows) == 96
          and set(by_key) == set(product(keys, POSITIONS)), "missing or repeated pair member")
    before, after = [[by_key[k, side] for k in keys] for side in POSITIONS]
    counter = Counter((a["passed"], b["passed"]) for a, b in zip(before, after, strict=True))
    return dict(before=counts(before), after=counts(after), both=counter[True, True], neither=counter[False, False],
                before_only=counter[True, False], after_only=counter[False, True],
                delta=counter[False, True] - counter[True, False])


def summarize(rows):
    groups, strata = defaultdict(list), defaultdict(list)
    for r in rows:
        groups[r["original"]].append(r)
        strata["_".join((r["reminder"], r["lang"], r["expected"]))].append(r)
    check(len(groups) == 192 and len(strata) == 8
          and all(len(g) == 4 and {(r["reminder"], r["position"]) for r in g} == set(product(NOTES, POSITIONS))
                  for g in groups.values()), "incomplete four-way group")
    distribution = Counter(sum(r["passed"] for r in g) for g in groups.values())
    result = {k: paired(v) for k, v in strata.items()}
    return dict(all=counts(rows), variants={str(n): distribution[n] for n in range(5)}, paired=result,
                all_lookups=sum(all(x["passed"] for x in g) for g in groups.values() if g[0]["expected"] == "answer"),
                all_conflicts=sum(all(x["passed"] for x in g) for g in groups.values() if g[0]["expected"] == "conflict"))


def example(cases, details):
    pairs = defaultdict(dict)
    for r in details["window"]:
        if (r["lang"], r["expected"], r["reminder"]) == ("en", "conflict", "source"):
            pairs[r["original"]][r["position"]] = r

    def order(pair):
        a, b = pair["before"], pair["after"]
        coords = cases[a["request"]]["coordinates"][a["target"]]
        return a["passed"] == b["passed"], *coords

    chosen = min(pairs.values(), key=order)
    return {side: chosen[side]["request"] for side in POSITIONS}


def analyze(inventories=None, *, cases=None):
    if cases is None:
        cases = audit()
    plan, _ = registration(FROZEN)
    details, totals, diagnostics = {}, {}, {}
    root = ROOT / "original"
    for reader in OUTPUTS:
        files = None
        if reader in RECEIPTS:
            blob = (root / f"{reader}-receipt.json").read_bytes()
            check(sha(blob) == RECEIPTS[reader], "different reader receipt")
            files = json.loads(blob)["inputs"] if inventories is None else inventories[reader]
        replies = transcript(reader, cases, files, root, plan, OUTPUTS, RECEIPTS, RULES)
        rows, totals[reader], diagnostics[reader] = [], Counter(), {}
        for uid, text in replies.items():
            case = cases[uid]
            item, metrics, weak = examine(case, text)
            totals[reader].update(metrics)
            diagnostics[reader][uid] = sorted(weak)
            rows.append(dict(item, original=case["original"], position=case["position"], reminder=case["reminder"]))
        details[reader] = rows
    a, b = details["window"], details["gru"]
    check([r["request"] for r in a] == [r["request"] for r in b], "misaligned reader streams")
    changes = Counter((x["passed"], y["passed"]) for x, y in zip(a, b, strict=True))
    result = dict(schema="veritas-placement-768-v1", pins_sha256=PINS,
                  results={name: summarize(rows) for name, rows in details.items()},
                  overlap=dict(both=changes[True, True], window_only=changes[True, False],
                               gru_only=changes[False, True], neither=changes[False, False]),
                  example=example(cases, details))
    return result, details, totals, diagnostics


if __name__ == "__main__":
    data = analyze()[0]
    for reader, row in data["results"].items():
        print(reader, row["all"], row["variants"])
        for key, counts_by_side in sorted(row["paired"].items()):
            if key.endswith("conflict"):
                print(key, *(counts_by_side[k] for k in ("both", "before_only", "after_only", "neither", "delta")))
    print(data["example"], data["overlap"])
    print("Independent summary SHA-256", sha(canon(data) + b"\n"))
