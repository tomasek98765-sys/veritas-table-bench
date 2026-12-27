"""Replay only the original, complete Relay-48 archive without invoking a model."""
from __future__ import annotations

import argparse
from pathlib import Path

from veritas.cli import _new_output
from veritas.protocol import digest, encoded, read_file
from veritas.world import guided
from .analysis import replay
from .receipts import HOME, LANGS, LETTERS, archive, expect, frozen
from .register import lines

RESULTS_SHA256 = "ef95e313b670cdb8cad9201f367ebc3cd60136bea89abe9f56c28083afd9f91a"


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
    docs = documents(result)
    expect(digest(docs["results.json"]) == RESULTS_SHA256, "evidence differs from the published results")
    for path, data in docs.items():
        expect(read_file(HOME / path) == data, f"changed evidence or results for {path}")
    return result


def export(result, destination):
    """Keep inputs, captures and inspectable tests in separate locations in a fresh directory."""
    docs = documents(result)
    files = {name: docs[name] for name in ("results.json", "verdicts.jsonl")}
    for code in LANGS:
        raw = result["sessions"][code]
        project, mode, runs = guided.restore(raw)
        expect(mode == "stress-all" and list(project.codes) == [code], "unexpected session")
        files[f"Relay-48-{code}.json"] = raw
        files[f"{code}/reader/requests.jsonl"] = project.requests()
        for letter, run in zip(LETTERS, runs, strict=True):
            files[f"{code}/captures/{letter}.jsonl"] = lines(run["replies"])
    files["SHA256SUMS"] = "".join(f"{digest(blob)}  {path}\n" for path, blob in sorted(files.items())).encode()
    with _new_output(destination) as folder:
        for name, blob in files.items():
            path = folder / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(blob)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, help="new directory for reader prompts, first replies, results and two browser tests")
    args = parser.parse_args()
    result = checked()
    if args.out:
        export(result, args.out)
    report = result["summary"]
    print(f"Verified 96 prompts, 480 first replies. Results SHA-256 {digest(documents(result)['results.json'])}")
    for letter in LETTERS:
        totals = [report[lang]["models"][letter]["scores"]["exact"] for lang in (*LANGS, "combined")]
        print(letter, report["readers"][letter], "| cs, en, total |", *[f"{a}/{n}" for a, n in totals])


if __name__ == "__main__":
    main()
