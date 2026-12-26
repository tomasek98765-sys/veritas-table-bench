"""Use two saved small readers locally on authorized practice data. No service is called."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import subprocess

from experiments.districts.collect import inventory
from experiments.filters.collect import gather
from experiments.signal48 import spec
from veritas.protocol import digest, encoded, object_from, read_file
from . import package_operator, value_probe

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = "e9d0419cdb81adae7fc9ebead5934640d7acf1f2c12ba26f10578ab9ccf77f77"
NOTICE = (b"Private simulation / Soukroma simulace. Values may be artificial. Keep data credits with this work.\n"
          b"Use only for authorized local development. No held-out status claimed.\n")


def systems():
    return [dict(spec.declaration(name), exposure="public") for name in spec.READERS]


def files(name, folder):
    position = spec.READERS.index(name) + 1
    assignment = folder / "registration" / f"reader-{position}"
    archive = ROOT / "experiments/signal48"
    items = package_operator.runtime()
    items["CREDIT.txt"] = NOTICE
    items["invoke.py"] = read_file(ROOT / "tools/value_operator.py")
    if digest(items["invoke.py"]) != PROGRAM:
        raise ValueError("the isolated development reader changed")
    for filename in ("model.py", "spec.py"):
        items[filename] = read_file(archive / filename)
    items["weights.npz"] = read_file(archive / "weights" / f"{name}.npz")
    spec.check(name, items["model.py"], items["weights.npz"])
    for filename in ("Reader.zip", "assignment.json"):
        items["assignment/" + filename] = read_file(assignment / filename)
    return items


def operators(folder, receipt):
    systems_plan = object_from(read_file(folder / "registration/plan.json"), "plan")["systems"]
    if encoded(systems_plan) != encoded(systems()):
        raise ValueError("this mode requires the two fixed local development systems in order")
    contents = {name: files(name, folder) for name in spec.READERS}
    pins = dict(assignment={k: receipt["assignment_sha256"][f"reader-{i}"]
                            for i, k in enumerate(spec.READERS, 1)}, credit=digest(NOTICE))
    packets = set()
    for name in spec.READERS:
        items = contents[name]
        envelope = items["assignment/assignment.json"]
        if digest(envelope) != pins["assignment"][name]:
            raise ValueError("different assigned reader")
        fingerprint = digest(items["assignment/Reader.zip"])
        info = object_from(envelope.decode(), "assignment")
        if fingerprint != info["packet_sha256"] or info["requests_sha256"] != receipt["requests_sha256"]:
            raise ValueError("wrong reader packet")
        packets.add(fingerprint)
    if len(packets) != 1:
        raise ValueError("the local readers require identical tasks")
    pins["task"] = packets.pop()
    return contents, pins


def collect(table, folder, expected, out, *, development=(), preflight=False):
    value_probe.separate(out, (table, folder, *development))
    if out.exists() or out.is_symlink() or out.resolve().is_relative_to(ROOT / "experiments"):
        raise ValueError("use a new folder outside the experiments")
    _, receipt = value_probe.check(table, folder, expected, development=development)
    contents, pins = operators(folder, receipt)
    gather(out, contents.__getitem__, pins, receipt["questions"], preflight)
    if not preflight:
        original = out / "original"
        manifest = inventory({p.relative_to(original).as_posix(): read_file(p)
                              for p in original.rglob("*") if p.is_file()})
        raw = encoded(manifest) + b"\n"
        with (out / "first.json").open("xb") as f:
            f.write(raw)
        print("First-return inventory SHA-256", digest(raw))
        print("Keep the full attempt directories. Score original/window and original/gru in that order.")


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = cli.add_subparsers(dest="action", required=True)
    for mode in ("plan", "collect"):
        sub = actions.add_parser(mode, allow_abbrev=False)
        sub.add_argument("--table", required=True, type=Path, help="trusted local development CSV")
        sub.add_argument("--out", type=Path, required=True, help="new directory outside inputs")
        sub.add_argument("--disjoint-from", type=Path, action="append", default=[], help="additional development suite")
        if mode == "plan":
            sub.add_argument("--key-review", type=Path)
        else:
            sub.add_argument("--plan", type=Path, required=True)
            sub.add_argument("--sha256", required=True, help="saved value-plan SHA-256")
            sub.add_argument("--check", action="store_true", help="stage and check both systems without generation")
    args = cli.parse_args(argv)
    try:
        if args.action == "plan":
            pin, receipt = value_probe.plan(args.table, systems(), args.out, development=args.disjoint_from,
                                            key_review=args.key_review)
            print("Development only. All data stay local.")
            print("Private value-plan SHA-256", pin)
            print(receipt["questions"], "prompts per reader. No generation started.")
        else:
            collect(args.table, args.plan, args.sha256, args.out, development=args.disjoint_from, preflight=args.check)
        return 0
    except (OSError, KeyError, TypeError, ValueError, csv.Error, subprocess.CalledProcessError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
