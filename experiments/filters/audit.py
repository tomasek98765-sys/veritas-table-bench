"""Independent recount of the four pinned Filters transcripts, using the visible prompts."""

from __future__ import annotations

from collections import defaultdict
import json

from experiments.signal48.audit import verdict
from .audit_inputs import ROOT, canon, check, read_csv, registration, sha

OUTPUTS = {
    "window": "db1d966ba6855cfaf069520fb9de8af0894b356d30919bd54c4e3df5f786c2d1",
    "gru": "21f84418f56e8ed817b9769ec85ca95566711d1288b93b8ab92c2ace22846997",
    "id": "afe342d29140d5da44d5701cb555b391a5c6192d30794f7ed184c0caa028a54b",
    "both": "8fc0ee205a77545e1c9c7717f3ce9f4e4afff485e43ece0f3f505b40c807778d",
}
RECEIPTS = {
    "window": "e8a6525b9be267992bb601df3b11a27b52520fc72d50789f7024c702068e6989",
    "gru": "a6d5f878601571cff813e51252cb346a1c030e97449231c9cf26eac01fc4f34f",
}
RULES = {
    "id": "9dcf9ca601c1c41fa87e974a53a80ba79714519eed0a7d987a224f0a6e8bbd9d",
    "both": "037089da2728304aefdac852c1763bc91af4a83745243cc996e35dca3404f09e",
}


def original(reader, cases, materials):
    plan, _ = registration(ROOT / "frozen")
    return transcript(reader, cases, materials, ROOT / "original", plan, OUTPUTS, RECEIPTS, RULES)


def transcript(reader, cases, materials, root, plan, outputs, receipts, rules):
    raw = (root / reader / "responses.jsonl").read_bytes()
    check(sha(raw) == outputs[reader], "different first responses")
    manifest = (root / reader / "run.json").read_bytes()
    if reader in receipts:
        stored = (root / f"{reader}-receipt.json").read_bytes()
        check(sha(stored) == receipts[reader], "different session receipt")
        receipt = json.loads(stored)
        system = plan["systems"][list(receipts).index(reader)]
        base = dict(count=len(cases), protocol=plan["protocol"], requests_sha256=plan["requests_sha256"],
                    system=dict(system, date="2026-12-25"))
        session = dict(base, version=plan["version"], schema="veritas-reader-v1")
        previous = sha(canon(session) + b"\n")
        check(receipt["session"] == session and receipt["initial"] == previous, "session mismatch")
        check(receipt["inputs"] == materials, "different staged reader files")
        check(manifest == canon(dict(base, schema="veritas-submission-v1", responses_sha256=sha(raw))) + b"\n",
              "changed system description")
    else:
        check(sha(manifest) == rules[reader], "different rule description")
    results = {}
    for uid, line in zip(sorted(cases), raw.splitlines(keepends=True), strict=True):
        entry = json.loads(line)
        check(line == canon(entry) + b"\n" and entry["id"] == uid and entry["outcome"] == "response"
              and entry["prompt_sha256"] == cases[uid]["prompt_hash"], "wrong original request")
        if reader in receipts:
            start = sha(previous.encode() + canon([uid, entry["prompt_sha256"]]))
            previous = sha(start.encode() + line)
        results[uid] = entry["output"]
    if reader in receipts:
        check((start, previous, len(cases)) == (receipt["last_start"], receipt["last_reply"], receipt["attempts"]),
              "attempt chain differs")
    return results


def examine(case, raw):
    # The Signal check parses the original JSON separately from the benchmark.
    # This study has no exclusion phrase, so no excluded ID is given to the check.
    metric, extra, weak = verdict(dict(case, excluded=None), raw)
    p = json.loads(raw)
    repeated = extra["repeated_citation"] and p["status"] == "conflict" and len(p["citations"]) == 2
    check(repeated == metric["invalid"] and (not repeated or p["unit"] is p["value"] is None),
          "unexpected invalidity in the pinned archive")
    fields = ("passed", "invalid", "abstained", "unsupported_number", "decision_correct")
    obs = dict(request=case["request"], repeated_conflict=repeated, **{k: metric[k] for k in fields})
    return obs, weak


def count(observations):
    fields = ("passed", "invalid", "abstained", "unsupported_number", "decision_correct", "repeated_conflict")
    return dict(total=len(observations), **{key: sum(item[key] for item in observations) for key in fields})


def recount(cases, values, language=None):
    rows, selected = defaultdict(dict), []
    for uid, case in cases.items():
        if language and case["lang"] != language:
            continue
        selected.append(values[uid])
        meta = case["factors"]
        key = (case["lang"], meta["group"], meta["target"])
        rows[key][meta["contrast"], meta["second"]] = values[uid]
    names, codes, targets = set(), set(), set()
    for key, row in rows.items():
        if key[-1] is not None:
            targets.add(key)
            if row["name", True]["unsupported_number"]:
                names.add(key)
            if row["code", True]["unsupported_number"]:
                codes.add(key)
    primary = dict(total=len(targets), name_only=len(names - codes), code_only=len(codes - names),
                   both=len(names & codes), neither=len(targets - names - codes), difference=len(names) - len(codes))
    views = {}
    for label in ("control", "both", "code", "name"):
        a = {k: v[label, False] for k, v in rows.items() if (label, False) in v}
        b = {k: v[label, True] for k, v in rows.items() if (label, True) in v}
        check(a.keys() == b.keys(), "missing second view")
        first = {k for k in a if a[k]["passed"]}
        second = {k for k in b if b[k]["passed"]}
        views[label] = dict(first=count(a.values()), second=count(b.values()), both=len(first & second),
                            loss=len(first - second), gain=len(second - first), neither=len(a.keys() - first - second))
    return dict(counts=count(selected), by_contrast=views, missing_numbers=primary)


def verify(cases, reader, inputs, scored, analysis, paired):
    raw = original(reader, cases, inputs)
    by_uid = {r["request"]: r for r in scored}
    check(len(scored) == len(by_uid) == len(cases) and by_uid.keys() == cases.keys(), "missing scored case")
    values = {}
    for uid, c in cases.items():
        obs, weak = examine(c, raw[uid])
        saved = by_uid[uid]
        check(saved["case"] == c["case"] and saved["lang"] == c["lang"] and set(saved["weak_checks_passed"]) == weak
              and saved["passed"] == obs["passed"] and saved["unsupported_number"] == obs["unsupported_number"]
              and saved["failure"] == ("invalid_format" if obs["invalid"] else None), "different verdict " + uid)
        values[uid] = obs
    check(analysis["all"] == recount(cases, values), "total or paired counts differ")
    for lang in ("cs", "en"):
        check(analysis["by_language"][lang] == recount(cases, values, lang), "different language results")
    seen = set()
    for row in paired:
        for i, side in enumerate(("first", "second")):
            uid = row[side]["request"]
            item = cases[uid]
            point = item["factors"]
            check(uid not in seen and row[side] == values[uid] and item["lang"] == row["lang"]
                  and all(row[k] == point[k] for k in ("group", "target", "contrast"))
                  and point["second"] == bool(i), "different matched pair")
            seen.add(uid)
    check(seen == set(cases), "incomplete matched pairs")
    return values


def choose(cases, values):
    codes = [r["id"] for r in read_csv(ROOT / "municipalities.csv")]
    candidates = []
    for uid, c in cases.items():
        f = c["factors"]
        if f["contrast"] == "name" and f["second"]:
            errors = sum(values[r][uid]["unsupported_number"] for r in RECEIPTS)
            candidates.append((-errors, codes.index(f["target"]), c["lang"], uid))
    check(len(candidates) == 108, "unexpected size of selection pool")
    return min(candidates)[-1]
