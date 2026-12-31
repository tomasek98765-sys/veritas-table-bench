"""Comparable first attempts, replayable private records and strictly projected summaries."""
from __future__ import annotations

from copy import deepcopy
import math

from . import ledger, sessions, tables
from .contracts import CASE, LEDGER, TABLE, canonical, check, digest, fields, read
from .reports import share

PAIR = "veritas-comparison-v1"
REPORT = "veritas-comparison-summary-v1"
MAX_CASES = 256
SIDES = ("left", "right")
AXES = ("model", "instruction", "repeat")


def interval(x, count):
    """95% Wilson score interval in basis points for unweighted, assigned cases."""
    check(type(x) is int and type(count) is int and 0 <= x <= count and count > 0, "bad proportion")
    z = 1.959963984540054
    p = x / count
    scale = 1 + z*z/count
    midpoint = (p+z*z/(2*count)) / scale
    half = z*math.sqrt((p*(1-p)+z*z/(4*count))/count) / scale
    return [min(10000, max(0, math.floor(10000*v+0.5))) for v in (midpoint-half, midpoint+half)]


def _axis(left, right):
    changed = {k for k in left if left[k] != right[k]}
    if changed == {"instruction"}:
        return "instruction"
    if not changed:
        return "repeat"
    check(changed <= {"model", "revision"}, "change one model or one instruction, keeping other settings fixed")
    check(left["revision"] != right["revision"] or left["engine"] != "llama-cpp",
          "renaming the same GGUF does not make it a different model")
    return "model"


def _identity(c):
    obj = (tables if c["rules"] == TABLE else ledger).reader(c)
    del obj["id"]
    for field in ("rows", "links"):
        if field in obj:
            obj[field].sort(key=lambda row: row["id"])
    for field in ("allow", "exclude"):
        if obj.get(field):
            obj[field].sort()
    return digest(obj)


def pair(case, left, right):
    """Group all saved repetitions for one exact case. Actual checks run in analyze()."""
    return dict(task=case, left=list(left), right=list(right))


def from_runs(left, right):
    """Verify the original dispatch and reply files before building an offline comparison."""
    from .model_cli import verify_run
    counts = [len(verify_run(p)) for p in (left, right)]
    check(left.resolve() != right.resolve(), "use two separate measurements")
    c = read(left / "case.json", CASE)
    check(canonical(read(right / "case.json", CASE)) == canonical(c), "different task inputs")
    results = [[read(folder / f"attempt-{i:03d}" / "session.json", sessions.SESSION) for i in range(1, count+1)]
               for folder, count in zip((left, right), counts)]
    return pair(c, *results)


def bundle(pairs):
    """Create a bounded private Studio import. No result or comparison is taken on trust."""
    data = deepcopy(dict(schema=PAIR, cases=list(pairs)))
    analyze(data)
    return data


def _replay(c, series, config, controls, studio, n):
    check(type(series) is list and len(series) == n, "use the same number of attempts on both sides")
    verdicts = []
    for i, record in enumerate(series, 1):
        result = sessions.replay(c, record)
        check(record["config"] == config and record["controls"] == controls and record["studio"] == studio,
              "mixed instructions, models, tool controls or Studio versions")
        check(record["repeat"] == i, "each series must include the first attempt, in order")
        check(record["reason"] != "model_mismatch" and all(
            t["output"]["model"] == config["model"] or (
                t["output"]["model"] is None and t["output"]["finish"] in sessions.UNAVAILABLE)
            for t in record["turns"]), "received model name missing or changed")
        verdicts.append(result)
    return verdicts


def analyze(data):
    """Return only share-safe fields, with separate first-attempt and repeat denominators."""
    canonical(data)
    fields(data, "schema cases")
    items = data["cases"]
    check(data["schema"] == PAIR and type(items) is list and 1 <= len(items) <= MAX_CASES,
          "expected 1–256 grouped cases")
    seen, captures = set(), set()
    reports = {s: [] for s in SIDES}
    attempts = {s: [] for s in SIDES}
    configs = {}
    for item in items:
        fields(item, "task left right")
        c = item["task"]
        check(type(c) is dict and c.get("rules") in (TABLE, LEDGER), "unknown case type")
        key = _identity(c)
        check(key not in seen, "do not treat a repeated or reordered task as another case")
        seen.add(key)
        for side in SIDES:
            seq = item[side]
            check(type(seq) is list and 1 <= len(seq) <= 100 and type(seq[0]) is dict,
                  "both sides need a first attempt")
            first = seq[0]
            check({"config", "controls", "studio"} <= first.keys(), "missing settings")
            if side not in configs:
                cfg = first["config"]
                sessions.validate_settings(cfg)
                check(cfg["revision"] is not None, "pin both model revisions before pairing")
                configs[side] = cfg
                if side == "left":
                    studio, count = first["studio"], len(seq)
            series = _replay(c, seq, configs[side], item["left"][0]["controls"], studio, count)
            for capture in seq:
                sha = digest(capture)
                check(sha not in captures, "duplicate recording")
                captures.add(sha)
            reports[side].append(series[0])
            attempts[side].extend(series)
    axis = _axis(**configs)
    result = dict(schema=REPORT, axis=axis, total=len(items), repeats=count)
    cross = dict(both=0, left_only=0, right_only=0, neither=0, ungraded=0)
    for a, b in zip(reports["left"], reports["right"]):
        x, y = a["status"], b["status"]
        if x not in ("pass", "fail") or y not in ("pass", "fail"):
            cross["ungraded"] += 1
        elif x == y:
            cross["both" if x == "pass" else "neither"] += 1
        else:
            cross["left_only" if x == "pass" else "right_only"] += 1
    result["paired"] = cross
    for side in SIDES:
        summary = share(reports[side])
        all_runs = share(attempts[side])
        summary["wilson95_bp"] = interval(summary["counts"]["pass"], summary["total"])
        summary["all_attempts"] = dict(total=all_runs["total"], counts=all_runs["counts"])
        result[side] = summary
    delta = result["right"]["counts"]["pass"] - result["left"]["counts"]["pass"]
    result["difference"] = str(delta)
    return result
