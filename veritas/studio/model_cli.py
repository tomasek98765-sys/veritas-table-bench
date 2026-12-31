"""Explicit model collection with durable, exclusive files and a no-network replay path."""

from __future__ import annotations

from contextlib import ExitStack
from importlib.metadata import PackageNotFoundError
import json
import os
from pathlib import Path
import re
import sys

from veritas.world.trial_cli import deliver, private_file

from . import __version__, sessions
from .contracts import CASE, Invalid, canonical, check, digest, fields, read
from .kit import file_bytes
from .reports import exit_code, files, share
from .table_cli import data
from .transports import GGUFChat, HTTPChat

PLAN = "veritas-measure-v1"
COMMANDS = ("measure", "verify-session", "verify-run")


def register(sub):
    cmd = sub.add_parser("measure", help="explicitly run a local model or an approved API", allow_abbrev=False)
    cmd.add_argument("task", type=Path, nargs="?", help="local case file, omit with --catalog")
    cmd.add_argument("--catalog", help="known development case ID with fixed simulator controls")
    cmd.add_argument("--engine", choices=sessions.ENGINES[:-1], required=True)
    cmd.add_argument("--model", help="exact HTTP model name")
    cmd.add_argument("--revision", help="exact revision if known, otherwise omit")
    cmd.add_argument("--runtime", help="observed server or adapter name and version for HTTP")
    cmd.add_argument("--port", type=int, help="Ollama or LM Studio loopback port")
    cmd.add_argument("--timeout", type=int, default=120, help="HTTP timeout in seconds")
    cmd.add_argument("--weights", type=Path, help="already installed ChatML GGUF for llama-cpp")
    cmd.add_argument("--sha256", help="required GGUF digest")
    cmd.add_argument("--threads", type=int, default=3)
    cmd.add_argument("--context", type=int, default=4096)
    cmd.add_argument("--temperature", default="0")
    cmd.add_argument("--seed", type=int, default=19)
    cmd.add_argument("--max-tokens", type=int, default=192)
    cmd.add_argument("--max-turns", type=int, default=6)
    cmd.add_argument("--json-mode", action="store_true", help="request object-constrained decoding")
    cmd.add_argument("--instruction-file", type=Path, help="additional trusted instruction for a prompt trial")
    cmd.add_argument("--repeats", type=int, default=1, help="number of fresh attempts from the same initial state")
    cmd.add_argument("--fail-tool", type=int, action="append", default=[], help="simulate a tool failure at this call")
    cmd.add_argument("--clarification", help="ID supplied after the agent asks for disambiguation")
    cmd.add_argument("--endpoint", help="full HTTPS chat-completions endpoint for the custom engine only")
    cmd.add_argument("--send-to", help="explicit hostname confirmation for custom API data transfer and charges")
    cmd.add_argument("--key-env", help="custom only, name of the environment variable containing the API token")
    cmd.add_argument("--out", type=Path, required=True, help="new PRIVATE measurement directory")
    for command in ("verify-session", "verify-run"):
        verify = sub.add_parser(command, help="recompute recorded model evidence without calling a model",
                                allow_abbrev=False)
        if command == "verify-session":
            verify.add_argument("task", type=Path)
            verify.add_argument("sessions", type=Path, nargs="+")
        else:
            verify.add_argument("run", type=Path)
        verify.add_argument("--out", type=Path, help="new directory for shareable reports")


def _adapter(args, close):
    kw = dict(temperature=args.temperature, seed=args.seed, max_tokens=args.max_tokens,
              max_turns=args.max_turns, json_mode=args.json_mode)
    if args.instruction_file:
        kw["instruction"] = data(args.instruction_file).decode("utf-8-sig").removesuffix("\n")
    if args.engine == "llama-cpp":
        check(all(v is None for v in (args.model, args.runtime, args.revision, args.port, args.endpoint,
                                      args.send_to, args.key_env)) and args.weights and args.sha256,
              "GGUF mode requires local --weights and --sha256, without HTTP settings")
        try:
            name = GGUFChat.runtime_name(args.threads, args.context)
        except PackageNotFoundError as exc:
            raise Invalid("llama-cpp-python is not installed") from exc
        config = sessions.settings(args.engine, args.weights.name, name, revision="sha256="+args.sha256, **kw)
        request = close.enter_context(GGUFChat(args.weights, sha256_pin=args.sha256, threads=args.threads,
                                                context=args.context))
    else:
        check(args.weights is None and args.sha256 is None and args.model and args.runtime,
              "HTTP mode requires --model and --runtime, without GGUF paths")
        config = sessions.settings(args.engine, args.model, args.runtime, revision=args.revision, **kw)
        token = None
        if args.key_env is not None:
            check(args.engine == "custom" and args.send_to and args.endpoint and
                  re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]{0,127}", args.key_env),
                  "a key variable is supported only with an explicitly approved custom endpoint")
            token = os.environ.get(args.key_env)
            check(bool(token), "custom API key variable is missing")
        request = HTTPChat(args.engine, endpoint=args.endpoint, approve_host=args.send_to, token=token,
                           port=args.port, timeout=args.timeout)
    return config, request


def _write(path, value):
    with private_file(path) as stream:
        stream.write(file_bytes(value))
        stream.flush()
        os.fsync(stream.fileno())


def journal(case, cfg, request, out, *, repeats=1, failures=(), clarification=None, observer=None):
    """No automatic retries, continuation or overwrite of an interrupted attempt."""
    check(type(repeats) is int and 1 <= repeats <= 100, "choose 1–100 repetitions")
    controls = sessions.options(case, failures=failures, clarification=clarification)
    initial = sessions.messages(case, cfg)
    plan = dict(schema=PLAN, studio=__version__, protocol=sessions.PROTOCOL, case_sha256=digest(case),
                first_request_sha256=digest(initial), config=cfg, controls=controls, repeats=repeats)
    deliver(out, {"case.json": file_bytes(case), "plan.json": file_bytes(plan)})
    results = []
    for i in range(1, repeats+1):
        folder = out/f"attempt-{i:03d}"
        folder.mkdir(mode=0o700)
        calls = 0

        def recorded(frames, settings, seed):
            nonlocal calls
            calls += 1
            _write(folder/f"request-{calls:02d}.json", dict(schema="veritas-dispatch-v1", repeat=i, seed=seed,
                                                           turn=calls, messages_sha256=digest(frames)))
            output = request(frames, settings, seed)
            sessions.validate_completion(output)
            _write(folder/f"reply-{calls:02d}.json", dict(schema="veritas-capture-v1", output=output))
            return output

        saved = sessions.collect(case, cfg, recorded, repeat=i, **controls)
        _write(folder/"session.json", saved)
        sessions.replay(case, saved)
        results.append(saved["result"])
        if observer:
            observer(i, saved)
    deliver(out/"share", files(results))
    return results


def _read_dir(path):
    check(not path.is_symlink() and path.is_dir(), "expected an existing private run directory")
    return path


def verify_run(folder):
    folder = _read_dir(folder)
    c = read(folder/"case.json", CASE)
    plan = read(folder/"plan.json", PLAN)
    fields(plan, "schema studio protocol case_sha256 first_request_sha256 config controls repeats")
    n = plan["repeats"]
    check(type(n) is int and 1 <= n <= 100 and plan["protocol"] == sessions.PROTOCOL and
          plan["case_sha256"] == digest(c) and plan["first_request_sha256"] == digest(sessions.messages(c, plan["config"])),
          "run plan does not match the case or settings")
    observed = {p.name for p in folder.iterdir() if p.name.startswith("attempt-")}
    check(observed == {f"attempt-{i:03d}" for i in range(1, n+1)}, "missing or extra attempt directory")
    results = []
    for i in range(1, n+1):
        part = _read_dir(folder/f"attempt-{i:03d}")
        run = read(part/"session.json", sessions.SESSION)
        result = sessions.replay(c, run)
        check(run["repeat"] == i and run["studio"] == plan["studio"] and
              canonical(run["controls"]) == canonical(plan["controls"]) and
              canonical(run["config"]) == canonical(plan["config"]), "changed condition or repetition")
        expected = {"session.json"}
        for step in run["turns"]:
            j = step["index"]
            dispatch = dict(schema="veritas-dispatch-v1", repeat=i, seed=run["seed"], turn=j,
                            messages_sha256=step["messages_sha256"])
            captured = dict(schema="veritas-capture-v1", output=step["output"])
            for stem, obj in (("request", dispatch), ("reply", captured)):
                name = f"{stem}-{j:02d}.json"
                expected.add(name)
                check(canonical(read(part/name)) == canonical(obj), "captured turn differs from session")
        check({p.name for p in part.iterdir()} == expected, "unresolved or extra output in journal")
        results.append(result)
    return results


def handle(args):
    if args.command == "measure":
        check((args.task is None) != (args.catalog is None), "give one case file or --catalog ID")
        if args.catalog is not None:
            from .catalog import get
            check(args.clarification is None and not args.fail_tool, "catalog tool conditions are fixed")
            item = get(args.catalog)
            case = item["task"]
            controls = item["controls"]
        else:
            case = read(args.task, CASE)
            controls = sessions.options(case, failures=args.fail_tool, clarification=args.clarification)
        check(1 <= args.repeats <= 100 and not args.out.exists() and not args.out.is_symlink(),
              "use 1–100 repetitions and a new private destination")

        def progress(i, run):
            print(f"Saved {i}/{args.repeats} | {run['reason']} | {run['result']['status']}",
                  file=sys.stderr, flush=True)

        with ExitStack() as stack:
            config, adapter = _adapter(args, stack)
            results = journal(case, config, adapter, args.out, repeats=args.repeats, observer=progress,
                              **controls)
    else:
        if args.command == "verify-run":
            results = verify_run(args.run)
        else:
            case = read(args.task, CASE)
            check(len(args.sessions) <= 100, "provide 1–100 saved sessions")
            results = [sessions.replay(case, read(p, sessions.SESSION)) for p in args.sessions]
        if args.out:
            deliver(args.out, files(results))
    summary = share(results)
    print(json.dumps(summary))
    return exit_code(summary)
