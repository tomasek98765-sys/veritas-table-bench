"""Verify the frozen design or an operator's local first-reply records. Never run inference."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

from veritas.protocol import digest, encoded
from veritas.world import review, trial_cli

from . import analysis, collect, evidence, register


def documents(batch):
    result = analysis.derive(batch)
    parts = {"results.json": encoded(result["summary"]) + b"\n",
             "verdicts.jsonl": b"".join(encoded(row) + b"\n" for row in result["verdicts"])}
    parts.update({f"original/{k}": data for k, data in batch.files.items()})
    parts.update({f"tests/{k}/test.json": data for k, data in result["sessions"].items()})
    parts.update({f"diagnostics/{k}": data for k, data in review.parts(result["review"]).items()})
    return parts


def main(args=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--readers", type=Path, help="directory with the three issued reader folders")
    action = cli.add_mutually_exclusive_group()
    action.add_argument("--observe", metavar="COMMIT", help="record an independently checked public revision once")
    action.add_argument("--out", type=Path, help="new directory for complete evidence and paired scores")
    cli.add_argument("--plan", help="independently checked public plan SHA-256, required with --observe")
    opts = cli.parse_args(args)
    if (opts.observe is None) != (opts.plan is None):
        cli.error("--observe and --plan must be used together")
    if opts.readers is None and (opts.observe is not None or opts.out):
        cli.error("--readers is required for this action")
    try:
        if opts.readers is None:
            packet = register.check()
            positions = analysis.schedule_map(packet)
            print("Design only · no scores ·", len(positions), "prompts per configuration · plan SHA-256",
                  digest(packet["plan.json"]))
            return 0
        if opts.observe is not None:
            evidence.record(opts.readers, opts.observe, opts.plan)
            print("Local observation saved. This statement does not authenticate the public revision.")
            return 0
        batch = evidence.inventory(opts.readers)
        status = batch.status()
        print(encoded(status).decode())
        if not batch.ready:
            if batch.pending:
                print("Unresolved start. Preserve all records and stop. No primary result.", file=sys.stderr)
            else:
                print("Incomplete inventory. No primary result.", file=sys.stderr)
            return 1
        if opts.out:
            parts = documents(batch)
            trial_cli.deliver(opts.out, parts)
            print("Rechecked", len(evidence.CODES) * collect.N, "first replies. Results SHA-256",
                  digest(parts["results.json"]))
        return 0
    except (ValueError, KeyError, TypeError, IndexError, OSError, RecursionError, OverflowError):
        print("Places | Check the exact inputs, receipts, timestamps, schedule and new output path. "
              "Retain the original evidence. Never retry a pending start.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
