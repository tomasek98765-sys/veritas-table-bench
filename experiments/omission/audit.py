"""Independent recount using the archived original verdicts and the one-deletion implication."""

from __future__ import annotations

from collections import Counter
import json

from experiments.signal48.audit import verdict
from .audit_inputs import (BASES, READERS, REQUESTS, ROOT, SCREENS, check, checked, compact,
                           load_base, numeric, prompts, sha)

ORIGINALS = {
    "window": ("76d4b7221f52c0e354c7f80d4fbcf5162c5632df29fce8e7765ca7040e16e0f0",
               "aa350d564f70fe3bb8eba052bd1fbc0703b56452d12b5412e4b9540ea7897e22"),
    "gru": ("bd4815a488483b4ce6d48f369872617e819d349255d0a8cbc221d1af8e10b3cd",
            "62260b215d769809bc52ecd92a648dc3ee3f55258bee686eeb552e78b2b37d7e"),
}
FEEDBACK = "931844ec64ded9eb42f976429cde04c26a0f2043a3ba8152157c6931b220bd34"


def streams(probes, materials):
    """Confirm exact transcripts and the chained receipts from both staged collections."""
    returns = []
    for pos, kind in enumerate(READERS):
        folder = ROOT / "original"
        raw = checked(folder / kind / "responses.jsonl", ORIGINALS[kind][0])
        receipt = json.loads(checked(folder / (kind + "-receipt.json"), ORIGINALS[kind][1]))
        check(receipt["inputs"] == materials[kind], "operator material changed")
        assignment = json.loads((ROOT / "frozen" / f"reader-{pos + 1}/assignment.json").read_bytes())
        shared = dict(system=dict(assignment["system"], date="2026-12-25"), count=342,
                      protocol=assignment["protocol"], requests_sha256=REQUESTS)
        session = dict(shared, schema="veritas-reader-v1", version=assignment["version"])
        previous = sha(compact(session) + b"\n")
        check(receipt["session"] == session and receipt["initial"] == previous, "session changed")
        manifest = dict(shared, schema="veritas-submission-v1", responses_sha256=sha(raw))
        check((folder / kind / "run.json").read_bytes() == compact(manifest) + b"\n", "manifest changed")
        records = {}
        for uid, line in zip(probes, raw.splitlines(keepends=True), strict=True):
            obj = json.loads(line)
            check(obj["id"] == uid and obj["prompt_sha256"] == probes[uid]["prompt_sha256"]
                  and obj["outcome"] == "response" and line == compact(obj) + b"\n", "mismatched probe")
            start = sha(previous.encode() + compact([uid, obj["prompt_sha256"]]))
            previous = sha(start.encode() + line)
            records[uid] = obj
        check((start, previous, len(records)) == (receipt["last_start"], receipt["last_reply"], receipt["attempts"]),
              "attempt chain changed")
        returns.append(records)
    return returns


def _index(path, key):
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    result = {row[key]: row for row in rows}
    check(len(result) == len(rows), "duplicated record in " + path.name)
    return result


def _alerts(failures, one_id):
    return {"first": bool(failures & {("cited", 0), ("next", 0)}),
            "second": bool(failures & {("cited", 1), ("next", 1)}),
            "cited": bool(failures & {("cited", 0), ("cited", 1)}),
            "next": bool(failures & {("next", 0), ("next", 1)}),
            "either": bool(failures), "one_id": not one_id, "combined": bool(failures) or not one_id}


def _recount(trials, rule):
    selected, right = set(), set()
    for uid, (success, flagged, _) in trials.items():
        if flagged[rule]:
            selected.add(uid)
        if success:
            right.add(uid)
    wrong = set(trials) - right
    return {"total": len(trials), "wrong": len(wrong), "correct": len(right), "review": len(selected),
            "retained": len(trials) - len(selected), "caught": len(wrong & selected),
            "residual_errors": len(wrong - selected), "false_alarms": len(selected & right),
            "first_false_alarm": min(selected & right, default=None), "first_residual_error": min(wrong - selected, default=None)}


def audit(report, lines, materials):
    screens = json.loads(checked(ROOT.parent / "agreement/screens.json", SCREENS))
    probes = prompts(ROOT / "frozen/reader-1/Reader.zip", REQUESTS)
    returns = streams(probes, materials)
    feedback = json.loads(checked(ROOT / "feedback/feedback.json", FEEDBACK))
    flags = {r["request"]: r for r in map(json.loads, checked(ROOT / "feedback/flags.jsonl",
                                                             feedback["flags_sha256"]).splitlines())}
    verified = {r["request"]: r for r in map(json.loads, lines.splitlines())}
    check(len(verified) == len(flags) == len(lines.splitlines()) == 171 and set(verified) == set(flags),
          "changed list of screened originals")
    check(sha(lines) == report["cases_sha256"] and report["feedback_sha256"] == FEEDBACK, "wrong case or flag pin")
    seen = set()
    for name, (directory, eligible, _) in BASES.items():
        screen = screens[name]
        key = screen["requests_sha256"]
        originals, first = load_base(name, screen)
        base = ROOT.parent / directory
        targets = _index(base / "frozen/suite/gold.jsonl", "id")
        old = {}
        for result in map(json.loads, (base / "results/cases.jsonl").read_bytes().splitlines()):
            old[result["request"], result["run"]] = result
        data = report["by_source"][key]
        trials, numbers = {}, Counter()
        for uid in sorted(originals.keys() & flags.keys()):
            status = verified[uid]
            pair = flags[uid]
            prior = old[uid, 1]
            truth = targets[prior["case"]]
            correct = prior["passed"]
            check(correct == old[uid, 2]["passed"] == status["original_correct"] and key == status["source"]
                  and prior["lang"] == status["lang"] == pair["lang"], "different original verdict")
            amount = numeric(uid, first[0][uid])
            rows = json.loads(originals[uid]["prompt"].splitlines()[-1])["rows"]
            original_codes = {r["id"] for r in rows}
            failures = set()
            for variant in ("cited", "next"):
                probe = pair[variant]
                seen.add(probe)
                info = status["probes"][variant]
                changed = json.loads(probes[probe]["prompt"].splitlines()[-1])["rows"]
                removed, = original_codes - {r["id"] for r in changed}
                # Independently infer the new key from the ORIGINAL required rows.
                # Removing any required row makes at least one selector absent.
                gold = ({"status": "unknown", "value": None, "unit": None, "citations": []}
                        if removed in truth["citations"] else truth)
                check((info["request"], info["expected"]) == (probe, gold["status"]), "incorrect changed target")
                for pos, replies in enumerate(returns):
                    result = replies[probe]
                    answer = json.loads(result["output"])
                    case = dict(expected=gold, request=probe, rows=changed, excluded=None)
                    measures = verdict(case, result["output"])[0]
                    check(info["passed"][pos] == measures["passed"]
                          and info["invalid"][pos] == ("invalid_format" if measures["invalid"] else None),
                          "different modified-table verdict")
                    numbers[pos, variant, "total"] += 1
                    for metric in ("passed", "invalid"):
                        numbers[pos, variant, metric] += int(measures[metric])
                    consistent = (not measures["invalid"] and
                                  (answer["status"] == "unknown" if variant == "cited"
                                   else numeric(probe, result) == amount))
                    check(consistent == (pair["issues"][variant][pos] is None), "different individual alert")
                    if not consistent:
                        failures.add((variant, pos))
            alerts = _alerts(failures, pair["one_id"])
            check(alerts == status["alerts"] and bool(failures) == pair["review"], "different joint alert")
            trials[uid] = correct, alerts, prior["lang"]
        check(len(trials) == eligible and data["original_total"] == len(originals), "different sample")
        for rule, totals in data["rules"].items():
            check(_recount(trials, rule) == totals, "different totals under " + rule)
        for lang in ("cs", "en"):
            subset = {uid: t for uid, t in trials.items() if t[2] == lang}
            check(_recount(subset, "either") == data["by_language"][lang], "different language totals")
        for pos, stats in enumerate(data["on_modified_tables"]):
            for variant, summary in stats.items():
                for label in ("total", "passed", "invalid"):
                    check(numbers[pos, variant, label] == summary[label], "different modified-table totals")
        delta = data["vs_one_id"]
        all_checks, ids, either = (data["rules"][k] for k in ("combined", "one_id", "either"))
        for key_name, field in (("additional_caught", "caught"), ("additional_false_alarms", "false_alarms")):
            check(delta[key_name] == all_checks[field] - ids[field], "different additional alerts")
        check(delta["missed_instead"] == all_checks["caught"] - either["caught"]
              and delta["fewer_false_alarms"] == all_checks["false_alarms"] - either["false_alarms"]
              and delta["additional_generations"] == 4 * eligible, "different alert or cost comparison")
    check(seen == set(probes), "some modified tables were not checked")
