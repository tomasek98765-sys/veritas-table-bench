"""Frozen CPU-only first-attempt protocol for the 30-case Studio development pilot."""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import platform
import sys

from veritas.studio import __version__, sessions
from veritas.studio.contracts import canonical, check, digest, read, write
from veritas.studio.model_cli import journal, verify_run
from veritas.studio.transports import GGUFChat
from .cases import DATA, ROOT
from .pilot import audit, cases

FORMAT = "veritas-development-pilot-v1"
ARMS = ("small", "large", "reminder")
PATH = ROOT / "pilot-plan.json"
SMALL = "qwen2.5-0.5b-instruct-q8_0.gguf"
LARGE = "qwen2.5-1.5b-instruct-q8_0.gguf"
PINS = {
    SMALL: "ca59ca7f13d0e15a8cfa77bd17e65d24f6844b554a7b6c12e07a5f89ff76844e",
    LARGE: "d7efb072e7724d25048a4fda0a3e10b04bdef5d06b1403a1c93bd9f1240a63c8",
}
RUNTIME = "llama-cpp-python/0.3.38 cpu chatml-v1 threads=3 ctx=4096 batch=256"
REMINDER = ("Before answering, check the exact filter, permitted evidence and unit. A matching number alone "
            "is insufficient. For ledger tasks search before writing and ask with the ask tool if needed. "
            "Use IDs from the data, never the request ID. Include only the requested JSON fields.")


def config(arm):
    check(arm in ARMS, "unknown arm")
    name = LARGE if arm == "large" else SMALL
    return sessions.settings("llama-cpp", name, RUNTIME, revision="sha256="+PINS[name], seed=2026,
                             temperature="0", max_tokens=144, max_turns=5, json_mode=True,
                             instruction=REMINDER if arm == "reminder" else "")


def plan():
    rows = audit()
    inputs = cases()
    for row, item in zip(rows, inputs):
        row["initial_sha256"] = {a: digest(sessions.messages(item["task"], config(a))) for a in ARMS}
        check(row["initial_sha256"]["small"] == row["initial_sha256"]["large"] !=
              row["initial_sha256"]["reminder"], "unexpected prompt identity")
    return dict(schema=FORMAT, exposure="development", initial_studio="2.0.0a1", protocol=sessions.PROTOCOL,
                data_sha256=DATA, order=list(ARMS), arms={a: config(a) for a in ARMS}, first_only=True,
                metric="exact/all", comparisons=[["small", "large"], ["small", "reminder"]], assignments=rows)


def checked_plan():
    actual = read(PATH, FORMAT)
    check(canonical(plan()) == canonical(actual), "frozen assignment or key changed")
    return actual


def verified_record(folder, item, arm, cfg):
    run_dir = folder / arm / item["task"]["id"]
    check(not (folder / arm).is_symlink(), "invalid arm directory")
    reports = verify_run(run_dir)
    record = read(run_dir / "attempt-001" / "session.json", sessions.SESSION)
    check(len(reports) == 1 and record["case_sha256"] == digest(item["task"])
          and record["studio"] == "2.0.0a1" and canonical(record["config"]) == canonical(cfg)
          and canonical(record["controls"]) == canonical(item["controls"]), "journal differs from pilot")
    return record


def collect(folder, weights, arm):
    """Continue only past fully verified completed cases. Never repeat an attempted case."""
    spec = checked_plan()
    check(__version__ == spec["initial_studio"] and GGUFChat.runtime_name() == RUNTIME, "unexpected tool version")
    check(not folder.is_symlink() and (not folder.exists() or folder.is_dir()), "invalid output")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    spec_file = folder / "plan.json"
    if not spec_file.exists():
        check(not list(folder.iterdir()), "destination is not empty")
        write(spec_file, spec)
    check(canonical(read(spec_file, FORMAT)) == canonical(spec), "wrong destination")
    cfg = spec["arms"][arm]
    tasks = cases()
    target = folder / arm
    check(not target.is_symlink(), "invalid destination")
    target.mkdir(mode=0o700, exist_ok=True)
    finished = {p.name for p in target.iterdir()}
    check(finished == {i["task"]["id"] for i in tasks[:len(finished)]}, "unexpected or out-of-order task")
    for item in tasks[:len(finished)]:
        verified_record(folder, item, arm, cfg)
    if len(finished) == len(tasks):
        print("All requested first attempts already exist and verify.")
        return
    name = cfg["model"]
    print(f"Starting {arm} with {len(finished)} already complete · {platform.machine()} · Python {sys.version.split()[0]}",
          flush=True)
    with GGUFChat(weights / name, sha256_pin=PINS[name]) as adapter:
        for i, item in enumerate(tasks[len(finished):], len(finished)+1):
            t = item["task"]
            journal(t, cfg, adapter, target/t["id"], repeats=1, **item["controls"])
            record = verified_record(folder, item, arm, cfg)
            print(arm, i, t["id"], len(record["turns"]), record["reason"], record["result"]["status"], flush=True)


def records(folder):
    spec = checked_plan()
    check(not folder.is_symlink() and canonical(read(folder / "plan.json", FORMAT)) == canonical(spec),
          "evidence plan mismatch")
    check({d.name for d in folder.iterdir()} == set(ARMS) | {"plan.json"}, "unexpected pilot contents")
    tasks = cases()
    for arm in ARMS:
        check({p.name for p in (folder / arm).iterdir()} == {item["task"]["id"] for item in tasks},
              "missing or additional trial")
    for item in tasks:
        yield item, {a: verified_record(folder, item, a, spec["arms"][a]) for a in ARMS}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("audit", help="verify the frozen assignments without a model")
    run = sub.add_parser("collect", help="start a new journal or verify and continue a complete prefix")
    run.add_argument("--weights", type=Path, required=True)
    run.add_argument("--arm", choices=ARMS, required=True)
    run.add_argument("--out", type=Path, required=True)
    check_cmd = sub.add_parser("verify", help="offline replay of all private journals")
    check_cmd.add_argument("folder", type=Path)
    args = parser.parse_args()
    if args.cmd == "audit":
        print(len(checked_plan()["assignments"]), "cases pinned", sha256(PATH.read_bytes()).hexdigest())
    elif args.cmd == "collect":
        collect(args.out, args.weights, args.arm)
    else:
        results = list(records(args.folder))
        for arm in ARMS:
            print(arm, dict(Counter(r[arm]["result"]["status"] for _, r in results)))


if __name__ == "__main__":
    main()
