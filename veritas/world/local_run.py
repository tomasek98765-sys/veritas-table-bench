"""One local model, one blank test and a write-ahead record for each first reply."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import sys

from veritas.batches import is_link
from veritas.protocol import digest, encoded, object_from, read_file
from . import guided, trial, trial_cli
from .engine import MAX_SAVE
from .local import Endpoint, LocalError, MAX_REPLY, PORTS

SCHEMA = "veritas-local-run-v1"


def options(sub):
    cmd = sub.add_parser("run-local", help="send a blank test or A/B trial to one loopback model",
                         description=__doc__, allow_abbrev=False)
    cmd.add_argument("session", type=Path, help="empty private test.json or regression set")
    cmd.add_argument("--engine", choices=PORTS, required=True)
    cmd.add_argument("--model", required=True, help="installed local ID, as listed by the server")
    cmd.add_argument("--port", type=int, help="127.0.0.1 only, default 11434 or 1234")
    cmd.add_argument("--timeout", type=int, default=180, help="socket timeout in seconds (1–3600)")
    cmd.add_argument("--max-tokens", type=int, default=512, help="generated token cap (1–4096)")
    cmd.add_argument("--requests-sha256", help="trusted request or trial digest")
    cmd.add_argument("--limit", type=int, help="stop cleanly after this many additional calls")
    cmd.add_argument("--resume", action="store_true", help="only continue an intact journal with the same settings")
    cmd.add_argument("--out", type=Path, required=True, help="private run directory")


def _stamp():
    return datetime.now(timezone.utc).isoformat()


def _write(path, payload):
    with path.open("xb") as stream:
        stream.write(encoded(payload) + b"\n")
        stream.flush()
        os.fsync(stream.fileno())


def _read(path):
    raw = read_file(path, 8 * MAX_REPLY)
    obj = object_from(raw.decode(), "local journal")
    if raw != encoded(obj) + b"\n":
        raise LocalError("Changed journal record. No additional call made.")
    return obj


def _start(n, side, req, previous):
    return dict(number=n, side="AB"[side], id=req["id"], prompt_sha256=req["prompt_sha256"],
                previous=previous)


def _paths(folder, n):
    return (folder / f"{n:04d}.begin.json", folder / f"{n:04d}.end.json")


def _recover(folder, tasks, runs, previous):
    if is_link(folder) or not folder.is_dir():
        raise ValueError("invalid log directory")
    entries = set(folder.iterdir())
    progress = 0
    for i, (side, request) in enumerate(tasks, 1):
        a, b = _paths(folder, i)
        if a not in entries:
            break
        if b not in entries:
            raise LocalError("Unresolved attempt. No retries. Keep this journal for inspection.")
        start, end = _read(a), _read(b)
        if (type(start.get("at")) is not str or type(end.get("at")) is not str
                or start != dict(_start(i, side, request, previous), at=start["at"])
                or end.keys() != {"at", "reply", "begin_sha256", "sha256"}
                or end["begin_sha256"] != digest(encoded(start))):
            raise ValueError("unexpected record")
        previous = end.pop("sha256")
        if previous != digest(encoded(end)):
            raise ValueError("changed reply")
        runs[side]["replies"].append(end["reply"])
        entries.difference_update((a, b))
        progress = i
    if entries:
        raise ValueError("unexpected files or gaps in local run")
    return progress, previous


def _order(arms):
    # Alternate which side is first for each successive case.
    for i in range(len(arms[0].cases)):
        order = [0] if len(arms) == 1 else [i % 2, 1 - i % 2]
        for side in order:
            yield side, arms[side].packet.records[i]


def run(args):
    input_data = read_file(args.session, MAX_SAVE)
    if trial.is_trial(input_data):
        plan, runs = trial.restore(input_data)
        arms, pin = plan.arms, plan.pin

        def snapshot():
            return trial.save(plan, runs)
    else:
        p, mode, runs = guided.restore(input_data)
        arms, pin = [p], p.packet.sha256

        def snapshot():
            return guided.save(p, mode, runs)
    if len(runs) != len(arms) or any(r["replies"] for r in runs):
        raise LocalError("Use a blank single-reader test or a blank prompt trial.")
    if args.requests_sha256 is not None and args.requests_sha256 != pin:
        raise LocalError("The trusted request digest differs. No calls made.")
    if args.limit is not None and args.limit < 1:
        raise LocalError("Choose a positive limit.")
    out = args.out
    logs, result, header = out / "journal", out / "result", out / "run.json"
    if is_link(out) or is_link(result) or result.exists() or out.exists() != args.resume:
        raise LocalError("Choose a new directory or resume an incomplete run.")
    endpoint = Endpoint(args.engine, args.model, PORTS[args.engine] if args.port is None else args.port,
                        args.timeout, args.max_tokens)
    settings = endpoint.identify()
    for r in runs:
        r["name"] = settings["model"] if len(settings["model"]) <= 60 else args.engine
    tasks = list(_order(arms))
    manifest = dict(schema=SCHEMA, settings=settings, test_sha256=digest(input_data), requests_sha256=pin,
                    schedule="alternating-v1", count=len(tasks), arms=[a.packet.sha256 for a in arms])
    previous = digest(encoded(manifest))
    if args.resume:
        if read_file(header, 16384) != encoded(manifest) + b"\n":
            raise LocalError("Resume requires the original test, local model and settings.")
        offset, previous = _recover(logs, tasks, runs, previous)
        snapshot()  # Validate every restored envelope before making another generation.
    else:
        out.mkdir(mode=0o700, parents=True, exist_ok=False)
        logs.mkdir(mode=0o700)
        _write(header, manifest)
        offset = 0
    for i, (side, req) in enumerate(tasks[offset:], offset + 1):
        if args.limit and i > offset + args.limit:
            print(f"Paused after {i - 1}/{len(tasks)} attempts. Continue with --resume.")
            return 0
        if endpoint.identify() != settings:
            raise LocalError("Local model changed. Stopped before the next prompt.")
        begin = dict(_start(i, side, req, previous), at=_stamp())
        a, b = _paths(logs, i)
        # Exclusive create prevents even concurrent resume commands from repeating a call.
        _write(a, begin)
        response = endpoint.call(req["prompt"])
        reply = dict(response, id=req["id"], prompt_sha256=req["prompt_sha256"])
        end = dict(at=_stamp(), reply=reply, begin_sha256=digest(encoded(begin)))
        previous = digest(encoded(end))
        _write(b, dict(end, sha256=previous))
        runs[side]["replies"].append(reply)
        print(f'{i}/{len(tasks)} | {"AB"[side]} | {response["outcome"]}', flush=True)
        if response["outcome"] in ("timeout", "transport_error") and i < len(tasks):
            raise LocalError("Failed attempt retained. Check the server. --resume starts at the next question.")
    if endpoint.identify() != settings:
        raise LocalError("Local model identity changed during collection. Inspect the journal.")
    parts = trial_cli.files(snapshot())
    parts["receipt.json"] = encoded(dict(manifest, journal_sha256=previous,
                                         result_sha256=digest(parts["test.json"]))) + b"\n"
    trial_cli.deliver(result, parts)
    trial_cli.show(parts)
    return 0


def main(args):
    try:
        return run(args)
    except LocalError as exc:
        print("Veritas | " + str(exc), file=sys.stderr)
    except (ValueError, OSError, RecursionError, TypeError, OverflowError):
        print("Veritas | Check the private test and output directory. Preserve any pending attempt.",
              file=sys.stderr)
    return 2
