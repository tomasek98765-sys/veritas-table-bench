"""Repeat the known development pilot with a current Studio build and fresh local journals."""

from __future__ import annotations

import argparse
from hashlib import sha256
from importlib.metadata import PackageNotFoundError
import json
from pathlib import Path
import platform
import sys

from veritas.studio import __version__, catalog, sessions, webpage
from veritas.studio.contracts import Invalid, canonical, check, digest, fields, read, text
from veritas.studio.kit import file_bytes
from veritas.studio.model_cli import journal, verify_run
from veritas.studio.reports import files
from veritas.studio.transports import GGUFChat
from veritas.world.trial_cli import deliver, inventory
from . import collect as frozen, results as original

PLAN = "veritas-replication-v1"
REPORT = "veritas-replication-report-v1"
ARMS = frozen.ARMS


def code():
    """Pin the execution and grading sources, whether installed or in a checkout."""
    studio = Path(sessions.__file__).parent
    dependencies = ["contracts", "ledger", "sessions", "tables", "model_cli", "reports", "transports", "catalog"]
    paths = {name: studio / (name + ".py") for name in dependencies}
    paths["replica"] = Path(__file__)
    return {name: sha256(path.read_bytes()).hexdigest() for name, path in paths.items()}


def build():
    """Verify every reference observation, input, control and key before any new request."""
    data = read(webpage.WEB / "pilot.json", original.CAPTURE)
    check(digest(data) == webpage.PILOT_SHA256 and data["credit"] == catalog.credit(), "changed reference")
    spec = original.audit(data)
    for row in data["tasks"]:
        item = row["item"]
        check(canonical(catalog.get(item["task"]["id"])) == canonical(item), "catalog assignment differs")
    plan = dict(schema=PLAN, purpose="development-compatibility", studio=__version__, code_sha256=code(),
                reference_sha256=webpage.PILOT_SHA256, catalog_sha256=catalog.COLLECTION,
                protocol_sha256=original.PIN, arms=spec["arms"], order=list(ARMS), attempts=1,
                assignments=spec["assignments"])
    return plan, data


def environment():
    return dict(python=platform.python_version(), machine=platform.machine() or "unknown",
                system=platform.system() or "unknown")


def prepare(root):
    plan, data = build()
    plan["environment"] = environment()
    deliver(root, {"plan.json": file_bytes(plan), "CREDIT.txt": data["credit"].encode()})
    for arm in ARMS:
        (root / arm).mkdir(mode=0o700)
    return digest(plan)


def _members(directory):
    check(directory.is_dir() and not directory.is_symlink(), "expected an existing private directory")
    entries = list(directory.iterdir())
    check(not any(p.is_symlink() for p in entries), "unexpected link in evidence")
    return {p.name for p in entries}


def _check_files(directory, expected, other=()):
    expected = dict(expected, SHA256SUMS=inventory(expected))
    check(_members(directory) == set(expected).union(other), "missing or extra evidence")
    for name, value in expected.items():
        p = directory / name
        check(p.is_file() and p.stat().st_size == len(value) and p.read_bytes() == value,
              "changed journal file " + name)


def _record(root, arm, entry, cfg):
    path = root / arm / entry["id"]
    check(len(verify_run(path)) == 1, "expected exactly one attempt")
    trial = read(path / "attempt-001" / "session.json", sessions.SESSION)
    check(trial["studio"] == __version__ and trial["result"]["origin"] == "model"
          and trial["case_sha256"] == entry["case_sha256"] and trial["repeat"] == 1
          and canonical(trial["config"]) == canonical(cfg)
          and digest(trial["initial"]) == entry["initial_sha256"][arm]
          and digest(trial["controls"]) == entry["controls_sha256"], "trial differs from the replication plan")
    _check_files(path, {p: file_bytes(read(path/p)) for p in ("case.json", "plan.json")},
                 ("attempt-001", "share"))
    _check_files(path / "share", files([trial["result"]]))
    return trial


def inspect(root, *, collecting=False):
    """Accept only a gapless, replayable prefix in the original order, across all arms."""
    check(root.is_dir() and not root.is_symlink(), "invalid evidence directory")
    spec, data = build()
    recorded = read(root / "plan.json", PLAN)
    env = recorded.get("environment")
    fields(env, "python machine system")
    for value in env.values():
        text(value)
    check(not collecting or env == environment(), "changed collection environment")
    spec["environment"] = env
    check(canonical(recorded) == canonical(spec), "wrong tool version, code or allocation")
    _check_files(root, {"plan.json": file_bytes(spec), "CREDIT.txt": data["credit"].encode()}, ARMS)
    captures = {a: [] for a in ARMS}
    complete_prefix = True
    for arm in ARMS:
        names = _members(root / arm)
        count = len(names)
        entries = spec["assignments"][:count]
        check((not count or complete_prefix) and names == {e["id"] for e in entries},
              "out-of-order, missing or additional attempt")
        complete_prefix = count == len(spec["assignments"])
        captures[arm] = [_record(root, arm, e, spec["arms"][arm]) for e in entries]
    return spec, data, captures


def collect(root, arm, weights):
    check(arm in ARMS, "unknown arm")
    spec, data, captures = inspect(root, collecting=True)
    total = len(spec["assignments"])
    done = len(captures[arm])
    if done == total:
        print(arm, "already complete and verified")
        return
    check(all(len(captures[a]) == total for a in ARMS[:ARMS.index(arm)]), "finish previous arms first")
    check(GGUFChat.runtime_name() == frozen.RUNTIME, "unexpected local runtime")
    cfg = spec["arms"][arm]
    name = cfg["model"]
    with GGUFChat(weights / name, sha256_pin=frozen.PINS[name]) as adapter:
        for i in range(done, total):
            entry = spec["assignments"][i]
            item = data["tasks"][i]["item"]
            journal(item["task"], cfg, adapter, root / arm / entry["id"], repeats=1, **item["controls"])
            trial = _record(root, arm, entry, cfg)
            print(arm, i+1, entry["id"], len(trial["turns"]), trial["reason"], trial["result"]["status"],
                  flush=True)


def difference(before, after):
    """One comparison per assignment. Keep malformed output, whitespace and every turn."""
    def selected(run):
        turns = run["turns"]
        return dict(requests=[t["messages_sha256"] for t in turns],
                    replies=[t["output"]["content"] for t in turns],
                    stops=[t["output"]["finish"] for t in turns],
                    tools=[t["tool"] for t in turns], state=run["observed_state"], result=run["result"])
    lhs, rhs = selected(before), selected(after)
    return [k for k in lhs if canonical(lhs[k]) != canonical(rhs[k])]


def verify(root):
    spec, data, captures = inspect(root)
    rows = data["tasks"]
    check(all(len(ts) == len(rows) for ts in captures.values()), "replication is incomplete")
    answers = [original.key(r["item"]) for r in rows]
    fresh = {"tasks": [dict(item=row["item"], runs={arm: captures[arm][i] for arm in ARMS})
                       for i, row in enumerate(rows)]}
    arms = {}
    for arm, runs in captures.items():
        changes = {}
        for row, run in zip(rows, runs, strict=True):
            diff = difference(row["runs"][arm], run)
            if diff:
                changes[row["item"]["task"]["id"]] = diff
        arms[arm] = dict(metrics=original.metrics(fresh, arm, answers), changed=changes,
                         identical_replies=len(rows)-sum("replies" in diff for diff in changes.values()),
                         identical_results=len(rows)-sum("result" in diff for diff in changes.values()),
                         sessions_sha256=digest([digest(t) for t in runs]))
    return dict(schema=REPORT, purpose=spec["purpose"], studio=spec["studio"], environment=spec["environment"],
                plan_sha256=digest(spec), reference_sha256=spec["reference_sha256"],
                unique_known_cases=len(rows), attempts=len(rows)*len(arms), arms=arms)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)
    for action in ("prepare", "collect", "verify"):
        command = sub.add_parser(action, allow_abbrev=False)
        command.add_argument("folder", type=Path)
        if action == "collect":
            command.add_argument("--arm", choices=ARMS, required=True)
            command.add_argument("--weights", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            print(prepare(args.folder))
        elif args.command == "collect":
            collect(args.folder, args.arm, args.weights)
        else:
            print(json.dumps(verify(args.folder), ensure_ascii=False, indent=2, sort_keys=True))
    except (Invalid, OSError, PackageNotFoundError) as error:
        sys.exit("Replication stopped. Keep any existing attempts. " + str(error))


if __name__ == "__main__":
    main()
