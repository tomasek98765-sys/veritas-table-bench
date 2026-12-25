"""Compare two complete Veritas submissions without opening a reference key."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import re
from unicodedata import normalize

from veritas.cli import _new_output
from veritas.protocol import Requests, digest, encoded, unpack
from veritas.scoring import _decimal
from veritas.submission import Submission, check_conditions, parse_reply

RULES = ("decision_value", "same_citations", "row_check", "numeric_row", "one_id")
FILES = ("screen.json", "decisions.jsonl")


def _mentioned(question, rows):
    """Match every distinct visible ID, including overlapping IDs, in the question only."""
    text = normalize("NFC", question)
    return {row for row in rows
            if re.search(r"(?<!\w)" + re.escape(normalize("NFC", row)) + r"(?!\w)", text)}


def _cell(data):
    return _decimal(data["value"]), data["unit"].strip()


def _decision(request, first, second):
    question, rows = unpack(request)
    uid = request["id"]
    left, a = parse_reply(first.responses[uid])
    right, b = parse_reply(second.responses[uid])
    result = {"request": uid, "lang": question["lang"], "failed": [a, b],
              "decision": None, **dict.fromkeys(RULES, False)}
    if a or b:
        return dict(result, reason="unusable_attempt")
    if "abstain" in (left["status"], right["status"]):
        return dict(result, reason="abstention")
    status = left["status"]
    if status != right["status"]:
        return dict(result, reason="different_decision")
    if status == "answer" and _cell(left) != _cell(right):
        return dict(result, reason="different_measurement")
    result.update(decision=status, decision_value=True)
    cited = set(left["citations"])
    if cited != set(right["citations"]):
        return dict(result, reason="different_citations")
    result["same_citations"] = True
    if len(cited) != {"answer": 1, "conflict": 2, "unknown": 0}[status]:
        return dict(result, reason="citation_count")
    cells = {row["id"]: row for row in rows}
    if not cited.issubset(cells):
        return dict(result, reason="nonexistent_row")
    if status == "answer" and _cell(left) != _cell(cells[next(iter(cited))]):
        return dict(result, reason="row_mismatch")
    result["row_check"] = True
    if status != "answer":
        return dict(result, reason="non_numeric")
    result["numeric_row"] = True
    if _mentioned(question["question"], cells) != cited:
        return dict(result, reason="no_unique_matching_id")
    return dict(result, one_id=True, reason=None)


def _identity(run):
    system = run.system
    return tuple(system[k].casefold() for k in ("provider", "model", "revision"))


def screen(packet: Requests, first: Submission, second: Submission):
    """Only for validated in-memory inputs from Requests.load and Submission.load."""
    runs = first, second
    if any(run.requests_sha256 != packet.sha256 for run in runs):
        raise ValueError("the runs must cover the same packet")
    check_conditions([run.system for run in runs], require_known=True)
    if _identity(first) == _identity(second):
        raise ValueError("expected two distinct declared readers, including revision")
    decisions = [_decision(request, first, second) for request in packet.records]
    rows = b"".join(encoded(row) + b"\n" for row in decisions)
    replies = [run.bytes() for run in runs]
    manifests = [digest(encoded(run.manifest(data)) + b"\n") for run, data in zip(runs, replies, strict=True)]
    summary = {"schema": "veritas-agreement-screen-v1", "requests_sha256": packet.sha256,
               "run_sha256": manifests, "responses_sha256": [digest(data) for data in replies],
               "identical_responses": replies[0] == replies[1], "decisions_sha256": digest(rows),
               "total": len(decisions), "retained": {k: sum(row[k] for row in decisions) for k in RULES},
               "reasons": dict(Counter(row["reason"] or "all_checks" for row in decisions))}
    return summary, decisions


def materialize(summary, decisions):
    data = b"".join(encoded(row) + b"\n" for row in decisions)
    if digest(data) != summary["decisions_sha256"]:
        raise ValueError("the recorded decisions have changed")
    return {"screen.json": encoded(summary) + b"\n", "decisions.jsonl": data}


def run(packet: Path, first: Path, second: Path, out: Path):
    if any(out.resolve().is_relative_to(p.resolve()) for p in (packet, first, second)):
        raise ValueError("keep the screen outside the assignment and submissions")
    assignment = Requests.load(packet)
    result = screen(assignment, Submission.load(assignment, first), Submission.load(assignment, second))
    with _new_output(out) as stage:
        for name, data in materialize(*result).items():
            (stage / name).write_bytes(data)
    return result[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ("packet", "first", "second", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        summary = run(**vars(args))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print("No reference key used. Counts measure agreement only.")
    if summary["identical_responses"]:
        print("Warning: identical response streams. Check the provenance of both runs.")
    print("Questions", summary["total"])
    for rule in RULES:
        print(rule, summary["retained"][rule])


if __name__ == "__main__":
    main()
