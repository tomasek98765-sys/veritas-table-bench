"""Re-score the original Anchor-72 study offline, without model weights or network access."""
from __future__ import annotations

import argparse
from pathlib import Path

from veritas.cli import _new_output
from veritas.protocol import digest, encoded, read_file
from veritas.world import trial
from .analysis import replay
from .receipts import ARMS, HOME, MODELS, archive, expect, frozen
from .register import lines

RESULTS_SHA256 = "13cfcb05488eb37ff700c23a784d05595d8fd1d48fa58cfee87a7d3df0e16d8c"


def derive(folder=HOME / "original"):
    projects, requests, routing = frozen()
    checksums, outputs = archive(folder, requests)
    return replay(projects, routing, outputs, checksums)


def manifest(files):
    return "".join(f"{digest(blob)}  {path}\n" for path, blob in sorted(files.items())).encode()


def documents(result):
    docs = {"results.json": encoded(result["summary"]) + b"\n",
            "verdicts.jsonl": lines(result["verdicts"])}
    hashes = {"original/" + p: h for p, h in result["checksums"].items()}
    hashes.update({n: digest(data) for n, data in docs.items()})
    docs["SHA256SUMS"] = "".join(f"{h}  {n}\n" for n, h in sorted(hashes.items())).encode()
    return docs


def checked():
    result = derive()
    docs = documents(result)
    expect(digest(docs["results.json"]) == RESULTS_SHA256, "evidence differs from the published results")
    for path, data in docs.items():
        expect(read_file(HOME / path) == data, f"changed evidence or results for {path}")
    return result


def export(result, destination):
    """Provide one browser-ready test per configuration, table and language."""
    docs = documents(result)
    files = {path: docs[path] for path in ("results.json", "verdicts.jsonl")}
    for path, raw in result["sessions"].items():
        plan, runs = trial.restore(raw)
        files[f"{path}/test.json"] = raw
        files[f"{path}/blank.json"] = trial.save(plan, plan.blank())
        for letter, p, run in zip(ARMS, plan.arms, runs, strict=True):
            files[f"{path}/reader/{letter}.jsonl"] = p.requests()
            files[f"{path}/captures/{letter}.jsonl"] = lines(run["replies"])
    files["SHA256SUMS"] = manifest(files)
    with _new_output(destination) as folder:
        for name, blob in files.items():
            dest = folder / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_bytes(blob)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, help="new directory for 30 matched trials, captures and prompts")
    args = parser.parse_args()
    result = checked()
    if args.out:
        export(result, args.out)
    s = result["summary"]
    print(f"Verified 144 prompts and 720 first replies. Results SHA-256 {RESULTS_SHA256}")
    for k in [*MODELS, "total"]:
        b = s["total"] if k == "total" else s["by_model"][k]
        name = s["readers"].get(k, "Combined")
        change = b["changes"]
        print(name, "| exact A, B |", *[f"{b[a]['exact'][0]}/{b['pairs']}" for a in ARMS],
              f"| gains {change['fixed']} losses {change['lost']} new unsafe {change['new_unsafe']}")
    print("Default recommendation met" if s["decision"]["recommend_default"] else "Keep the reminder optional")


if __name__ == "__main__":
    main()
