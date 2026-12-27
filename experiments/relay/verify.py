"""Replay only the original, complete Relay-48 archive without invoking a model."""
from __future__ import annotations

import argparse
from pathlib import Path

from veritas.cli import _new_output
from veritas.protocol import digest, encoded, read_file
from .analysis import replay
from .receipts import HOME, LANGS, LETTERS, archive, expect, frozen
from .register import lines


def derive(folder=HOME / "original"):
    plan, projects, requests = frozen()
    checksums, outputs = archive(folder, plan, requests)
    summary, sessions, verdicts = replay(plan, projects, outputs, checksums)
    return dict(summary=summary, sessions=sessions, verdicts=verdicts, checksums=checksums)


def documents(result):
    return {"results.json": encoded(result["summary"]) + b"\n",
            "verdicts.jsonl": lines(result["verdicts"]),
            "SHA256SUMS": "".join(f"{h}  original/{name}\n" for name, h in result["checksums"].items()).encode()}


def checked():
    result = derive()
    for path, data in documents(result).items():
        expect(read_file(HOME / path) == data, f"changed evidence or results for {path}")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, help="new directory for two read-only copies of the original tests")
    args = parser.parse_args()
    result = checked()
    if args.out:
        with _new_output(args.out) as folder:
            for code in LANGS:
                (folder / f"Relay-48-{code}.json").write_bytes(result["sessions"][code])
            for name in ("results.json", "verdicts.jsonl"):
                (folder / name).write_bytes(documents(result)[name])
    report = result["summary"]
    print(f"Verified 96 prompts, 480 first replies. Results SHA-256 {digest(documents(result)['results.json'])}")
    for letter in LETTERS:
        totals = [report[lang]["models"][letter]["scores"]["exact"] for lang in (*LANGS, "combined")]
        print(letter, report["readers"][letter], "| cs, en, total |", *[f"{a}/{n}" for a, n in totals])


if __name__ == "__main__":
    main()
