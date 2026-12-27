"""Re-score the public first attempts without model weights, an API or a network connection."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta
import json
from pathlib import Path

from experiments.gguf.prepare import FROZEN
from veritas import STUDY_VERSION
from veritas.cli import _new_output
from veritas.protocol import PROTOCOL, Study, digest, encoded, read_file, suites
from veritas.study_metrics import markdown, score
from veritas.study_plan import verify
from veritas.submission import Submission

ROOT = Path(__file__).resolve().parent
ORIGINAL = ROOT / "original"
RESULTS = ROOT / "results"
PLAN = "767d9fb534e872202aef2b37b519a31e348f68a383cf9f1fd64f26b99d8a4a4a"
COMMIT = "820df32f8afb2902f3fb4cd0bef237e74eec95b8"
RUNTIME = "c62fb33c90a3831a9fd5a30f050d58f298c8cdbd2862a476375e83047bfac5dc"
ORDER = ("qwen", "smol")


def chain(task: Study, run: Submission) -> dict:
    """Reconstruct the reader journal in request order. No private workspace is needed."""
    session = dict(schema="veritas-reader-v1", protocol=PROTOCOL, version=STUDY_VERSION,
                   system=run.system, requests_sha256=run.requests_sha256, count=len(task.packet.records))
    previous = digest(encoded(session) + b"\n")
    proof = dict(session_sha256=previous, responses_sha256=digest(run.bytes()),
                 run_sha256=digest(encoded(run.manifest(run.bytes())) + b"\n"))
    for i, request in enumerate(task.packet.records):
        uid = request["id"]
        marker = digest(previous.encode() + encoded([uid, request["prompt_sha256"]]))
        line = encoded(run.responses[uid]) + b"\n"
        previous = digest(marker.encode() + line)
        if i == 0:
            proof["first_file_sha256"] = digest(previous.encode() + line)
    return dict(proof, final_chain_sha256=previous)


def archived_clock(value: str) -> datetime:
    timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if timestamp.utcoffset() != timedelta(0):
        raise ValueError("the clock log requires UTC timestamps")
    return timestamp


def check_record(task: Study, runs: list[Submission], record: dict) -> None:
    pins = json.loads(read_file(ROOT / "planned/pins.json"))
    verify_journals(task, runs, record, pins=pins, plan=PLAN, commit=COMMIT, runtime=RUNTIME, order=ORDER)


def verify_journals(task: Study, runs: list[Submission], record: dict, *, pins: dict, plan: str,
                    commit: str, runtime: str, order: tuple[str, str]) -> None:
    """Reconstruct two journals collected first/first, then remainder/remainder on Signal-48."""
    if (record["plan_commit"] != commit or record["plan_sha256"] != plan or pins["plan"] != plan
            or record["runtime_sha256"] != runtime or record["requests_sha256"] != task.packet.sha256
            or record["packet_sha256"] != digest(read_file(FROZEN / "Signal-48.zip"))
            or set(record["collection"]) != set(order)):
        raise ValueError("unexpected study or runtime in collection record")
    first = [archived_clock(record["plan_verified_utc"])]
    remaining = []
    for key, run in zip(order, runs, strict=True):
        info = record["collection"][key]
        starts = list(map(archived_clock, info["attempt_starts_utc"]))
        if (len(starts) != 48 or starts[0].date().isoformat() != run.system["date"]
                or info["assignment_sha256"] != pins[key] or info["journal"] != chain(task, run)):
            raise ValueError(f"{key} does not match the recorded first attempts")
        first.extend([starts[0], archived_clock(info["first_saved_utc"])])
        remaining.extend([*starts[1:], archived_clock(info["last_saved_utc"])])
    times = first + remaining
    if any(a >= b for a, b in zip(times, times[1:])):
        raise ValueError("collection times do not match the planned execution order")


def case_links(cases: list[dict], runs: list[Submission], *, order: tuple[str, str] = ORDER,
               labels: tuple[str, str] = ("Qwen3-1.7B Q8_0", "SmolLM3-3B Q4_K_M")) -> bytes:
    """Map gold-order identifiers to the shuffled request order in each response file."""
    base = "../../signal48/frozen/suite"
    by_case = {(row["case"], row["run"]): row for row in cases}
    positions = [{obj["id"]: i for i, obj in enumerate(map(json.loads, run.bytes().splitlines()), 1)}
                 for run in runs]
    questions = map(json.loads, read_file(FROZEN / "suite/questions.jsonl").splitlines())
    gold = map(json.loads, read_file(FROZEN / "suite/gold.jsonl").splitlines())
    lines = ["# Signal-48 · First replies", "",
             "The question, table, expected answer and two original outputs are linked for every case. "
             "The response links follow the shuffled request IDs. See [all diagnostics](cases.jsonl) "
             "for overlapping errors and [the study](../README.md) for the protocol.", "",
             f"| Question | Table | Expected | {labels[0]} | {labels[1]} |",
             "| --- | --- | --- | --- | --- |"]
    for i, (q, ref) in enumerate(zip(questions, gold, strict=True), 1):
        if q["id"] != ref["id"]:
            raise ValueError("unexpected reference order")
        detail = (ref["value"] + " " + ref["unit"] if ref["status"] == "answer" else ref["status"])
        if ref["citations"]:
            detail += " · " + ", ".join(ref["citations"])
        cells = [f"[{q['id']} {q['lang'].upper()}]({base}/questions.jsonl#L{i})",
                 f"[{q['doc'].removeprefix('signal-')}]({base}/documents/{q['doc']}.csv)",
                 f"[{detail}]({base}/gold.jsonl#L{i})"]
        for j, key in enumerate(order):
            verdict = by_case[q["id"], j + 1]
            status = "pass" if verdict["passed"] else ", ".join(verdict["errors"])
            line = positions[j][verdict["request"]]
            cells.append(f"[{status}](../original/{key}/responses.jsonl#L{line})")
        lines.append("| " + " | ".join(cells) + " |")
    return ("\n".join(lines) + "\n").encode()


def calculate(original: Path = ORIGINAL) -> tuple[dict, dict[str, bytes]]:
    task = Study.create(suites(str(FROZEN / "suite")))
    task.verify(FROZEN / "Signal-48.zip")
    runs = [Submission.load(task.packet, original / key) for key in ORDER]
    development = [Study.create(suites("all")).references_sha256]
    receipt, checked = verify(ROOT / "planned/plan.json", PLAN, task, development, 2, runs)
    check_record(task, runs, json.loads(read_file(original / "collection.json")))
    report, cases = score(task, runs)
    report.update(plan=receipt, checked_development_sha256=checked)
    results = {"study.json": encoded(report) + b"\n",
               "cases.jsonl": b"".join(encoded(case) + b"\n" for case in cases),
               "SUMMARY.md": markdown(report).encode(), "CASES.md": case_links(cases, runs)}
    return report, results


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, help="optionally save the verified report in a new directory")
    args = parser.parse_args()
    report, files = calculate()
    for name, data in files.items():
        if read_file(RESULTS / name) != data:
            raise SystemExit(f"archived {name} differs from the replay")
    if args.out:
        with _new_output(args.out) as folder:
            for name, data in files.items():
                (folder / name).write_bytes(data)
    for result in report["runs"]:
        counts = result["counts"]
        print(result["manifest"]["system"]["model"], f"{counts['passed']}/{counts['total']} exact",
              f"{counts['invalid']} invalid")
    print("Both journals, the plan, all 96 attempts and all four result files match.")


if __name__ == "__main__":
    main()
