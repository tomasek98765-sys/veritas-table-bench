"""Run a local reduction explicitly or verify a completed search offline."""
from __future__ import annotations

import json
from pathlib import Path
import sys

from . import sessions, shrink
from .contracts import CASE, check, read
from .transports import GGUFChat, HTTPChat


def register(sub):
    cmd = sub.add_parser("shrink", help="repeat a local model failure after removing rows", allow_abbrev=False)
    cmd.add_argument("task", type=Path)
    cmd.add_argument("session", type=Path)
    cmd.add_argument("--engine", choices=("llama-cpp", "ollama", "lm-studio"), required=True)
    cmd.add_argument("--weights", type=Path)
    cmd.add_argument("--sha256")
    cmd.add_argument("--threads", type=int, default=3)
    cmd.add_argument("--context", type=int, default=4096)
    cmd.add_argument("--port", type=int)
    cmd.add_argument("--timeout", type=int, default=120)
    cmd.add_argument("--limit", type=int, default=48)
    cmd.add_argument("--repeats", type=int, default=3)
    cmd.add_argument("--min-hits", type=int)
    cmd.add_argument("--out", type=Path, required=True, help="new PRIVATE reduction directory")
    cmd = sub.add_parser("verify-reduction", help="replay all candidate checks offline", allow_abbrev=False)
    cmd.add_argument("directory", type=Path)


def handle(args):
    if args.command == "verify-reduction":
        result = shrink.verify(args.directory)
    else:
        case, origin = read(args.task, CASE), read(args.session, sessions.SESSION)
        kw = dict(limit=args.limit, repeats=args.repeats, min_hits=args.min_hits)
        shrink.plan(case, origin, **kw)
        config = origin["config"]
        check(args.engine == config["engine"], "use the recorded local engine")
        check(not args.out.exists() and not args.out.is_symlink(), "new output directory required")

        def progress(i, run):
            print(f"{run['case_sha256'][:12]} | saved {i}/{args.repeats} | {run['reason']}",
                  file=sys.stderr, flush=True)

        kw["progress"] = progress
        if args.engine == "llama-cpp":
            check(args.weights and args.sha256 and args.port is None and
                  "sha256="+args.sha256 == config["revision"], "provide the original weights and pin")
            with GGUFChat(args.weights, sha256_pin=args.sha256, threads=args.threads, context=args.context) as adapter:
                result = shrink.reduce(case, origin, adapter, args.out, **kw)
        else:
            check(not args.weights and not args.sha256, "HTTP mode does not load weights")
            http = HTTPChat(args.engine, port=args.port, timeout=args.timeout)
            result = shrink.reduce(case, origin, http, args.out, **kw)
        check(result == shrink.verify(args.out), "reduction replay failed")
    brief = {k: result[k] for k in ("reproduced", "smaller", "runs", "before", "after", "budget_hit")}
    brief["counts"] = [[r["hits"], r["total"]] for r in result["log"]]
    print(json.dumps(brief))
    return 0 if brief["reproduced"] and not brief["budget_hit"] else 3
