"""Reproduce the published Places-72 comparison offline, with no model or network access."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys
import tempfile

from veritas.batches import is_link
from veritas.protocol import digest, encoded, read_file
from veritas.world import review, trial_cli
from . import analysis, collect, evidence, register
from .evidence import require

REGISTRATION = "1ef91848098c0920121eec59910e65022a78c294"
PLAN = "f995240ff017c9b43e65c5d3ef32bbf53f030a83ba5d9057fac9b2f1446d059b"
# GitHub Actions run 52692529187. The local observation and journal times are operator claims.
REGISTERED = datetime(2026, 12, 30, 6, 10, 57, tzinfo=timezone.utc)
RESULTS_SHA256 = "dcadd39fc202bf696c915b7f3abc70ee2f82343635c79f19eb4dc6d2fe6048b7"
ORIGINALS = {evidence.MARK, *(f"{code}/{name}" for code in evidence.CODES
                               for name in ("inspection.json", "journal.jsonl"))}


def originals(folder):
    """Only accept the observation and the three original pairs of receipts and journals."""
    require(not is_link(folder) and folder.is_dir(), "missing or linked archive")
    require({p.name for p in folder.iterdir()} == {*evidence.CODES, evidence.MARK},
            "unexpected reader or record")
    for code in evidence.CODES:
        path = folder / code
        require(not is_link(path) and path.is_dir() and
                {p.name for p in path.iterdir()} == {"inspection.json", "journal.jsonl"},
                "unexpected reader contents")
    return {name: read_file(folder / name, evidence.LIMIT) for name in sorted(ORIGINALS)}


def reconstruct(folder):
    """Use exactly the registered path from isolated reader folders to one complete inventory."""
    files = originals(folder)
    with tempfile.TemporaryDirectory() as work:
        root = Path(work) / "readers"
        require(register.prepare(root) == PLAN, "different Places-72 design")
        for name, data in files.items():
            with trial_cli.private_file(root / name) as f:
                f.write(data)
        batch = evidence.inventory(root)
    require(batch.ready and batch.files == files, "incomplete first replies")
    claim = batch.observation
    require(claim["revision"] == REGISTRATION and collect.stamp(claim["observed"]) >= REGISTERED,
            "registration mismatch or invalid timeline")
    return batch


def records(batch, result):
    parts = {f"original/{name}": data for name, data in batch.files.items()}
    parts["results.json"] = encoded(result["summary"]) + b"\n"
    parts["verdicts.jsonl"] = b"".join(collect.line(row) for row in result["verdicts"])
    return parts


def checked(folder=register.HOME, *, out=None):
    batch = reconstruct(folder / "original")
    result = analysis.derive(batch)
    data = records(batch, result)
    require(digest(data["results.json"]) == RESULTS_SHA256, "different Places-72 results or journals")
    for name in ("results.json", "verdicts.jsonl"):
        require(read_file(folder / name) == data[name], "changed " + name)
    require(read_file(folder / "SHA256SUMS") == trial_cli.inventory(data), "different inventory")
    if out is not None:
        # Use the same verified bytes, even if an input changes after validation.
        data.update({f"tests/{k}/test.json": v for k, v in result["sessions"].items()})
        data.update({f"diagnostics/{k}": v for k, v in review.parts(result["review"]).items()})
        trial_cli.deliver(out, data)
    return result


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--out", type=Path, help="new directory for trials, original evidence and reports")
    args = cli.parse_args(argv)
    try:
        result = checked(out=args.out)
    except (ValueError, KeyError, TypeError, IndexError, OSError, RecursionError, OverflowError):
        print("Places-72 | Check the registered files, original replies, inventory and unused output path.",
              file=sys.stderr)
        return 2
    print("Verified 432 first replies and 216 pairs. Results SHA-256", RESULTS_SHA256)
    s = result["summary"]
    for name, value in [*s["groups"]["model"].items(), *s["groups"]["language"].items(), ("All", s["total"])]:
        change = value["changes"]
        print(name, "| exact A, B |", *[f"{value[k]['exact'][0]}/{value['pairs']}" for k in "AB"],
              "| gains", change["fixed"], "losses", change["lost"],
              "new unsupported", change["new_unsafe"], "new visible", change["new_visible_unsafe"])
    print("Registered decision", s["decision"]["next_step"])


if __name__ == "__main__":
    raise SystemExit(main())
