"""Recount the fixed pilot from its first replies and visible requests, independent of Veritas scoring."""

from __future__ import annotations

from collections import Counter
import json

from experiments.filters.audit import transcript
from experiments.signal48.audit import verdict
from .audit_inputs import FROZEN, ROOT, PINS, audit, canon, check, difference, registration, sha

OUTPUTS = {
    "window": "f5a3c112379e9dfc3cc135bb1b770678b74a23d99231e379cc27c54373ad4ebf",
    "gru": "e6858d2aa76935454ad7ff72a48d35fdd3acc6871cac34482a8c9ff438aea335",
    "both": "010a110e03c2a2cd77c8ed8c79a1b381b48a373158e3fa045cec91695292ad99",
}
RECEIPTS = {
    "window": "31f26e7f6bab9ec9d7c4e880369f9bdfb750c5248c9a17e46dbeb541094c8c23",
    "gru": "d402330f9c6bc2a247c4c6ea74cf2ab0ba053b34a238f5d2ee1715ba6552626b",
}
RULES = {"both": "6410860cdf1c6a56933e9418c626b4464e1fa01476fa4e2273560079316a45e5"}
AXES = ("year", "column")
REFERENCES = ("same", "year", "column", "both", "none", "multiple", "unlisted")


def examine(case, text):
    """The fixed runs use a small JSON vocabulary. Require the exact archived shape."""
    metrics, extra, weak = verdict(case, text)
    reply = json.loads(text)
    target = case["query"]["id"]
    expected = case["expected"]
    lookup = expected["status"] == "answer"
    ids = reply["citations"]
    amount = lookup and (metrics["passed"] or extra["right_number_unit_wrong_citations"])
    covered = amount and len(ids) == 1 and metrics["number_in_cited_row"]
    mismatch = None
    if amount:
        if not ids:
            mismatch = "none"
        elif len(ids) > 1:
            mismatch = "multiple"
        elif ids[0] not in case["coordinates"]:
            mismatch = "unlisted"
        else:
            coords = case["coordinates"]
            mismatch = difference(coords[target], coords[ids[0]])
        check(metrics["passed"] == (mismatch == "same"), "inconsistent citation address")
    primary = covered and case["tied"] and ids == [case["excluded"]]
    if primary:
        check(mismatch == case["axis"] and not metrics["passed"], "wrong primary error")
    # Removing the citations entirely is a diagnostic only. It never amends an answer.
    ignored = (reply["status"] == expected["status"] and reply["unit"] == expected["unit"]
               and reply["value"] == expected["value"])
    category = ("exact" if metrics["passed"] else "failed" if not ignored else
                "citation_format" if metrics["invalid"] else "citation_set")
    item = dict(request=case["request"], case=case["case"], lang=case["lang"], axis=case["axis"],
                expected=expected["status"], target=target, excluded=case["excluded"], equal=case["tied"],
                cited=ids, decision=reply["status"], measurement=amount, single_support=covered,
                address=mismatch, primary=primary, repeated=extra["repeated_citation"],
                criterion=category, passed=metrics["passed"], invalid=metrics["invalid"],
                unsupported=metrics["unsupported_number"], exact_set=metrics["citation_set_exact"])
    return item, metrics, weak


def counts(items):
    return dict(n=len(items), exact=sum(r["passed"] for r in items),
                invalid=sum(r["invalid"] for r in items), duplicate=sum(r["repeated"] for r in items),
                abstained=sum(r["decision"] == "abstain" and not r["invalid"] for r in items),
                lookup_measurement=sum(r["measurement"] for r in items),
                lookup_single_support=sum(r["single_support"] for r in items),
                numeric_to_conflict=sum(r["unsupported"] for r in items),
                exact_set=sum(r["exact_set"] for r in items), ignored=sum(r["criterion"] != "failed" for r in items))


def contrast(rows, axis):
    matched = {}
    for context in ("direct", axis):
        subset = [r for r in rows if r["axis"] == context]
        pairs = {(r["lang"], r["target"]): r for r in subset}
        check(len(pairs) == len(subset) == 96, "incomplete lookup comparison")
        matched[context] = pairs
    direct, excluded = matched["direct"], matched[axis]
    check(direct.keys() == excluded.keys(), "different cell or language")
    transitions = Counter((direct[k]["passed"], excluded[k]["passed"]) for k in direct)
    return dict(lookups=len(excluded), same_number=sum(r["equal"] for r in excluded.values()),
                primary=sum(r["primary"] for r in excluded.values()),
                both=transitions[True, True], direct_only=transitions[True, False],
                exclusion_only=transitions[False, True], neither=transitions[False, False])


def summarize(rows):
    answers = [r for r in rows if r["expected"] == "answer"]
    conflicts = [r for r in rows if r["expected"] == "conflict"]
    addresses = Counter(r["address"] for r in answers if r["measurement"])
    check(sum(addresses.values()) == sum(addresses[k] for k in REFERENCES), "unknown citation class")
    return dict(all=counts(rows), answer=counts(answers), conflict=counts(conflicts),
                languages={lang: counts([r for r in rows if r["lang"] == lang]) for lang in ("cs", "en")},
                subsets={f"{lang}_{axis}_{status}": counts([r for r in rows if (r["lang"], r["axis"], r["expected"])
                                                           == (lang, axis, status)])
                         for lang in ("cs", "en") for axis in ("direct", *AXES)
                         for status in ("answer", "conflict")},
                addresses={name: addresses[name] for name in REFERENCES},
                paired={a: contrast(answers, a) for a in AXES})


def select(cases, details, axis):
    candidates = []
    for pos, reader in enumerate(RECEIPTS):
        for row in details[reader]:
            if row["axis"] != axis or not row["primary"]:
                continue
            uid = row["request"]
            address = cases[uid]["coordinates"][row["target"]]
            candidates.append((*address, row["lang"], pos, reader, uid))
    if not candidates:
        return None
    *_, reader, uid = min(candidates)
    return dict(reader=reader, request=uid)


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
            item, metrics, weak = examine(cases[uid], text)
            totals[reader].update(metrics)
            diagnostics[reader][uid] = sorted(weak)
            rows.append(item)
        details[reader] = rows
    out = dict(schema="veritas-beroun-576-v1", pins_sha256=PINS,
               results={reader: summarize(rows) for reader, rows in details.items()},
               primary_examples={axis: select(cases, details, axis) for axis in AXES})
    return out, details, totals, diagnostics


if __name__ == "__main__":
    result = analyze()[0]
    for name, run in result["results"].items():
        print(name, run["all"], run["paired"])
    print("Independent summary SHA-256", sha(canon(result) + b"\n"))
