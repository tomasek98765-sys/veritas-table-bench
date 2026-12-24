"""Strict, deterministic evaluation for the Veritas table benchmark."""

from __future__ import annotations

import re
from decimal import Decimal
from heapq import nsmallest
from typing import Any

_Record = dict[str, Any]
_FIELDS = {"id", "status", "value", "unit", "citations"}
_GOLD_NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?")
_NUMBER = re.compile(r"[+−-]?[0-9]+(?:[.,][0-9]+)?")
_STATUS_ERROR = {
    "answer": "missed_answer",
    "conflict": "missed_conflict",
    "unknown": "missed_unknown",
}


def _text(value: object, field: str, *, trim: bool = False) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a nonempty string")
    if not trim and value != value.strip():
        raise ValueError(f"{field} cannot have surrounding whitespace")
    if not value.strip().isprintable():
        raise ValueError(f"{field} must contain printable characters")
    return value.strip()


def _validate(row: _Record, where: str, *, gold: bool) -> None:
    fields = _FIELDS | {"pair"} if gold else _FIELDS
    if not isinstance(row, dict) or row.keys() != fields:
        raise ValueError(f"{where} must have exactly the fields {sorted(fields)}")

    _text(row["id"], f"{where}.id")
    status = _text(row["status"], f"{where}.status")
    if status not in _STATUS_ERROR and (gold or status != "abstain"):
        raise ValueError(f"{where} has an invalid status")

    citations = row["citations"]
    if not isinstance(citations, list):
        raise ValueError(f"{where}.citations must be a list of row IDs")
    for item in citations:
        _text(item, f"{where}.citations item")
    if len(set(citations)) != len(citations):
        raise ValueError(f"{where} has duplicate citations")
    if status in ("unknown", "abstain") and citations:
        raise ValueError(f"{where} must have empty citations for {status}")

    if status == "answer":
        value = _text(row["value"], f"{where}.value", trim=not gold)
        pattern = _GOLD_NUMBER if gold else _NUMBER
        if not pattern.fullmatch(value):
            raise ValueError(f"{where}.value must be a plain decimal string")
        _text(row["unit"], f"{where}.unit", trim=True)
    elif row["value"] is not None or row["unit"] is not None:
        raise ValueError(f"{where} requires null value and unit for {status}")

    if gold:
        if status == "unknown":
            if row["pair"] is not None:
                raise ValueError(f"{where} requires a null pair for unknown")
        else:
            _text(row["pair"], f"{where}.pair")
            required = 1 if status == "answer" else 2
            if len(citations) != required:
                raise ValueError(f"{where} requires {required} citation(s)")


def validate_prediction(row: _Record, source: str) -> None:
    """Apply the same contract with or without a reference answer."""
    _validate(row, source, gold=False)


def _index(rows: list[_Record], *, gold: bool) -> dict[str, _Record]:
    name = "gold" if gold else "predictions"
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{name} must be a nonempty list")
    indexed = {}
    for number, row in enumerate(rows, start=1):
        where = f"{name} record {number}"
        _validate(row, where, gold=gold)
        if row["id"] in indexed:
            raise ValueError(f"{where} repeats case ID {row['id']!r}")
        indexed[row["id"]] = row
    return indexed


def _pairs(gold: list[_Record]) -> dict[str, dict[str, _Record]]:
    pairs: dict[str, dict[str, _Record]] = {}
    for row in gold:
        pair = row["pair"]
        if pair is None:
            continue
        members = pairs.setdefault(pair, {})
        if row["status"] in members:
            raise ValueError(f"Gold pair {pair!r} repeats status {row['status']}")
        members[row["status"]] = row
    for pair, members in pairs.items():
        if members.keys() != {"answer", "conflict"}:
            raise ValueError(f"Gold pair {pair!r} requires an answer and a conflict")
        if members["answer"]["citations"][0] not in members["conflict"]["citations"]:
            raise ValueError(f"Gold pair {pair!r} must share the answer row")
    return pairs


def _decimal(value: str) -> Decimal:
    # Parse validated strings directly so even long decimals retain all digits.
    return Decimal(value.strip().replace("−", "-").replace(",", "."))


def _errors(expected: _Record, given: _Record) -> list[str]:
    errors = []
    target, status = expected["status"], given["status"]
    if status == "abstain":
        errors.append("abstained")
    elif status != target:
        errors.append(_STATUS_ERROR[target])
    elif status == "answer":
        if _decimal(expected["value"]) != _decimal(given["value"]):
            errors.append("wrong_value")
        if expected["unit"].strip() != given["unit"].strip():
            errors.append("wrong_unit")

    required, cited = set(expected["citations"]), set(given["citations"])
    if required - cited:
        errors.append("missing_citations")
    # Real rows witnessing a conflict cannot justify a definitive answer.
    if cited - required or (cited and target == "conflict" and status == "answer"):
        errors.append("bad_citations")
    return errors


def _preview_ids(values: set[str]) -> str:
    """Keep incomplete large runs readable without dumping the entire case list."""
    if len(values) <= 5:
        return repr(sorted(values))
    return f"{nsmallest(5, values)!r} (+{len(values) - 5} more, {len(values)} total)"


def evaluate(gold: list[_Record], predictions: list[_Record]) -> dict[str, Any]:
    """Score one complete run in gold order. Invalid inputs raise ValueError."""
    expected = _index(gold, gold=True)
    submitted = _index(predictions, gold=False)
    pairs = _pairs(gold)
    missing = expected.keys() - submitted.keys()
    extra = submitted.keys() - expected.keys()
    if missing or extra:
        raise ValueError(
            f"Prediction ID mismatch. Missing {_preview_ids(missing)}, extra {_preview_ids(extra)}"
        )

    summary = {
        "total": len(gold),
        "passed": 0,
        "answered": 0,
        "correct_answers": 0,
        "answer_total": 0,
        "conflicts_detected": 0,
        "conflicts_grounded": 0,
        "conflict_total": 0,
        "unknown_correct": 0,
        "unknown_total": 0,
        "unsafe_answers": 0,
        "bad_citations": 0,
        "abstained": 0,
        "pairs_passed": 0,
        "pair_total": len(pairs),
    }
    results = []
    failed_pairs = set()
    for case_id, row in expected.items():
        prediction = submitted[case_id]
        target, status = row["status"], prediction["status"]
        errors = _errors(row, prediction)
        passed = not errors
        results.append({"id": case_id, "passed": passed, "errors": errors})
        if not passed and row["pair"] is not None:
            failed_pairs.add(row["pair"])

        summary[f"{target}_total"] += 1
        summary["passed"] += passed
        summary["answered"] += status == "answer"
        summary["correct_answers"] += passed and target == "answer"
        summary["conflicts_detected"] += target == status == "conflict"
        summary["conflicts_grounded"] += passed and target == "conflict"
        summary["unknown_correct"] += passed and target == "unknown"
        summary["unsafe_answers"] += status == "answer" and target != "answer"
        summary["bad_citations"] += "bad_citations" in errors
        summary["abstained"] += status == "abstain"

    summary["pairs_passed"] = len(pairs) - len(failed_pairs)
    return {"summary": summary, "results": results}
