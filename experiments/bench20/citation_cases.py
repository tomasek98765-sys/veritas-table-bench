"""First-attempt supplement to the frozen Studio pilot. Local, synthetic, no pooled scores."""
from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path

from veritas.studio import __version__, comparison, sessions
from veritas.studio.contracts import canonical, check, digest, fields, read, write
from veritas.studio.model_cli import journal, verify_run
from veritas.studio.reference import verified
from veritas.studio.tables import row, task
from veritas.studio.transports import GGUFChat
from .collect import ARMS, PINS, RUNTIME, config

ROOT = Path(__file__).resolve().parents[2]
PLAN = Path(__file__).with_name("citation-plan.json")
RECORDS = ROOT / "veritas/studio/web/citation-pilot.json"
SCHEMA = "veritas-citation-supplement-v1"
PLAN_TYPE = "veritas-citation-plan-v1"
STUDIO = "2.0.0rc1"
DAYS = ("2026-06-01", "2026-06-02")
# Written before collection, independently of the table implementations.
EXPECTED = (("counter-total", "200", ["R1", "R3"]),
            ("pass-01", "90", ["R2"]), ("pass-02", "90", ["R1"]))


def cases():
    total = task([row("R1", "Counter A", "120", "CZK", "counter"),
                  row("R2", "Daily total", "200", "CZK", "summary"),
                  row("R3", "Counter B", "80", "CZK", "counter")],
                 name="counter-total", selector="group", match="counter", op="sum", proof="all")
    fares = [row("R1", "Day pass", "90", "CZK", except_on=DAYS[0]),
             row("R2", "Day pass", "90", "CZK", except_on=DAYS[1])]
    return [total] + [task(fares, name=f"pass-{i:02}", selector="label", match="Day pass",
                           proof="one", as_of=day) for i, day in enumerate(DAYS, 1)]


def plan():
    rows = []
    for c, (name, value, proof) in zip(cases(), EXPECTED, strict=True):
        key = verified(c)
        check(c["id"] == name and key["state"] == "ready" and key["status"] == "answer"
              and key["unit"] == "CZK" and key["value"] == value and key["groups"] == [proof],
              "manually specified proof mismatch")
        prompts = {a: digest(sessions.messages(c, config(a))) for a in ARMS}
        check(prompts["small"] == prompts["large"] != prompts["reminder"], "wrong comparison")
        rows.append(dict(id=name, case_sha256=digest(c), key_sha256=digest(key), initial_sha256=prompts))
    return dict(schema=PLAN_TYPE, exposure="synthetic-development", studio=STUDIO,
                protocol=sessions.PROTOCOL, first_only=True, metric="exact/all",
                families=[["counter-total"], ["pass-01", "pass-02"]], assignments=rows,
                order=list(ARMS), arms={a: config(a) for a in ARMS},
                comparisons=[["small", "large"], ["small", "reminder"]])


def checked_plan():
    actual = read(PLAN, PLAN_TYPE)
    check(canonical(plan()) == canonical(actual), "frozen citation study changed")
    return actual


def replication_plan():
    """Keep the original questions and prompts, but bind new journals to this build."""
    original = checked_plan()
    return dict(original, studio=__version__, replication_of_sha256=digest(original))


def _check(c, record, arm, studio):
    check(record["config"] == config(arm) and record["studio"] == studio and record["repeat"] == 1
          and record["controls"] == sessions.options(c) and len(record["turns"]) == 1,
          "unexpected capture conditions")
    sessions.replay(c, record)
    return record


def _capture(folder, c, arm, studio):
    location = folder / arm / c["id"]
    check(not (folder / arm).is_symlink() and len(verify_run(location)) == 1, "expected one attempt")
    return _check(c, read(location / "attempt-001" / "session.json", sessions.SESSION), arm, studio)


def _prefix(folder, spec):
    check(not folder.is_symlink() and folder.is_dir()
          and canonical(read(folder / "plan.json", PLAN_TYPE)) == canonical(spec),
          "wrong output directory")
    check({d.name for d in folder.iterdir()} <= {"plan.json", *ARMS}, "unexpected pilot contents")
    done = []
    for arm in ARMS:
        sub = folder / arm
        check(not sub.is_symlink(), "invalid arm directory")
        if not sub.exists():
            continue
        check(sub.is_dir() and {d.name for d in sub.iterdir()} <= {c["id"] for c in cases()},
              "unknown assignment")
        for c in cases():
            if (sub / c["id"]).exists() or (sub / c["id"]).is_symlink():
                _capture(folder, c, arm, spec["studio"])
                done.append((arm, c["id"]))
    expected = [(a, c["id"]) for a in ARMS for c in cases()]
    check(done == expected[:len(done)], "out-of-order attempt")
    return len(done)


def collect(folder, weights):
    """Continue only after a fully verified prefix. No retry after an interrupted request."""
    spec = replication_plan()
    check(GGUFChat.runtime_name() == RUNTIME, "unexpected tool version")
    if not folder.exists():
        folder.mkdir(parents=True, mode=0o700)
        write(folder / "plan.json", spec)
    done = _prefix(folder, spec)
    for arm in ARMS:
        cfg = spec["arms"][arm]
        name = cfg["model"]
        tasks = cases()
        remaining, done = tasks[done:], max(0, done - len(tasks))
        if not remaining:
            continue
        target = folder / arm
        target.mkdir(mode=0o700, exist_ok=True)
        with GGUFChat(weights / name, sha256_pin=PINS[name]) as adapter:
            for c in remaining:
                journal(c, cfg, adapter, target / c["id"], repeats=1)
                r = _capture(folder, c, arm, spec["studio"])
                print(arm, c["id"], r["reason"], r["result"]["status"], flush=True)


def audit(obj, *, replication=False):
    spec = replication_plan() if replication else checked_plan()
    fields(obj, "schema plan_sha256 tasks")
    check(obj["schema"] == SCHEMA and obj["plan_sha256"] == digest(spec) and
          type(obj["tasks"]) is list and len(obj["tasks"]) == len(EXPECTED), "supplement identity mismatch")
    for item, c in zip(obj["tasks"], cases(), strict=True):
        fields(item, "task runs")
        fields(item["runs"], " ".join(ARMS))
        check(canonical(item["task"]) == canonical(c), "altered assignment")
        for a in ARMS:
            _check(c, item["runs"][a], a, spec["studio"])
    for a, b in spec["comparisons"]:
        comparison.bundle(comparison.pair(x["task"], [x["runs"][a]], [x["runs"][b]]) for x in obj["tasks"])
    return obj


def recordings(folder):
    """Reassemble a complete original journal or a replication, never a mixture."""
    check(not folder.is_symlink() and folder.is_dir(), "wrong output directory")
    spec = checked_plan()
    replica = canonical(read(folder / "plan.json", PLAN_TYPE)) != canonical(spec)
    if replica:
        spec = replication_plan()
    check(_prefix(folder, spec) == len(ARMS)*len(EXPECTED), "missing first attempts")
    rows = [dict(task=c, runs={a: _capture(folder, c, a, spec["studio"]) for a in ARMS}) for c in cases()]
    return audit(dict(schema=SCHEMA, plan_sha256=digest(spec), tasks=rows), replication=replica)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    run = sub.add_parser("collect", allow_abbrev=False)
    run.add_argument("--weights", type=Path, required=True)
    run.add_argument("--out", type=Path, required=True)
    assemble = sub.add_parser("assemble", allow_abbrev=False)
    assemble.add_argument("folder", type=Path)
    assemble.add_argument("--out", type=Path, required=True)
    replay = sub.add_parser("audit", allow_abbrev=False)
    replay.add_argument("file", type=Path, nargs="?", help="external original or replication to check")
    args = parser.parse_args()
    if args.cmd == "plan":
        print(len(checked_plan()["assignments"]), "assignments", sha256(PLAN.read_bytes()).hexdigest())
    elif args.cmd == "collect":
        collect(args.out, args.weights)
    elif args.cmd == "assemble":
        obj = recordings(args.folder)
        write(args.out, obj)
        print(digest(obj))
    else:
        obj = read(args.file or RECORDS, SCHEMA)
        replica = args.file is not None and obj.get("plan_sha256") == digest(replication_plan())
        study = audit(obj, replication=replica)
        print("replication" if replica else "original", study["plan_sha256"])
        for t in study["tasks"]:
            for a in ARMS:
                r = t["runs"][a]["result"]
                print(t["task"]["id"], a, r["status"], r["first"]["code"] if r["first"] else "-")
        print(digest(study))


if __name__ == "__main__":
    main()
