"""Necessary conditions for a strict Veritas answer. No question annotations or reference answers."""

from __future__ import annotations

from collections import Counter

from veritas.data import _mentions, key
from veritas.protocol import Requests, digest, encoded, unpack
from veritas.scoring import _decimal
from veritas.submission import Submission, parse_reply

STAGES = ("unusable", "abstain", "row", "question", "unresolved")
LANGS = ("cs", "en")
REASONS = {
    "unusable": ("timeout", "refusal", "context_limit", "transport_error", "wrong_id", "empty", "invalid_format"),
    "abstain": ("abstention",),
    "row": ("citation_count", "absent_row", "wrong_number", "wrong_unit", "wrong_number_and_unit"),
    "question": ("id_absent", "name_absent", "both_absent", "no_conflict_orientation"),
    "unresolved": ("unknown", "possible_answer", "possible_conflict"),
}
REASON_STAGE = {reason: stage for stage, group in REASONS.items() for reason in group}


def _word(c):
    return c.isalnum() or c == "_"


def label_present(text, label):
    """Match normalized names with word boundaries measured on the original raw text.

    The hidden query can use different case and spacing. A case fold can expand one
    letter into two characters. Neither end of a mention may lie inside an expansion.
    Use the fast literal check first, then map only legal original offsets.
    """
    if any(_mentions(text, label)):
        return True
    normalized, target = key(text), key(label)
    pos = normalized.find(target)
    if pos < 0 or not target:
        return False
    # Public protocol fields are nonempty, stripped and printable.
    edges = bytearray(len(normalized) + 1)
    offset = 0
    for i, char in enumerate(text):
        if char.isspace():
            if i and not text[i - 1].isspace():
                offset += 1
            continue
        if not i or not _word(text[i - 1]):
            edges[offset] |= 1
        offset += len(char.casefold())
        if i == len(text) - 1 or not _word(text[i + 1]):
            edges[offset] |= 2
    if offset != len(normalized):
        raise ValueError("unexpected label normalization")
    while pos >= 0:
        if edges[pos] & 1 and edges[pos + len(target)] & 2:
            return True
        pos = normalized.find(target, pos + 1)
    return False


def reason(text, table, answer):
    """The first failed constraint determines the category. A surviving reply is still unresolved."""
    status = answer["status"]
    if status == "abstain":
        return "abstention"
    if status == "unknown":
        return "unknown"
    numeric = status == "answer"
    ids = answer["citations"]
    if len(ids) != (1 if numeric else 2):
        return "citation_count"
    if any(code not in table for code in ids):
        return "absent_row"
    if numeric:
        row = table[ids[0]]
        number = _decimal(row["value"]) == _decimal(answer["value"])
        unit = row["unit"].strip() == answer["unit"].strip()
        if not number:
            return "wrong_number" if unit else "wrong_number_and_unit"
        if not unit:
            return "wrong_unit"
        code_present = any(_mentions(text, row["id"]))
        name_present = label_present(text, row["label"])
        if not code_present:
            return "id_absent" if name_present else "both_absent"
        return "possible_answer" if name_present else "name_absent"
    a, b = ids
    for code, other in ((a, b), (b, a)):
        if any(_mentions(text, code)) and label_present(text, table[other]["label"]):
            return "possible_conflict"
    return "no_conflict_orientation"


def inspect(request, response):
    question, rows = unpack(request)
    if response["id"] != request["id"] or response["prompt_sha256"] != request["prompt_sha256"]:
        raise ValueError("response does not match the visible request")
    parsed, failure = parse_reply(response)
    code = failure or reason(question["question"], {r["id"]: r for r in rows}, parsed)
    return dict(request=request["id"], lang=question["lang"], decision=parsed["status"] if parsed else None,
                stage=REASON_STAGE[code], reason=code)


def count(rows):
    reasons = Counter(r["reason"] for r in rows)
    stages = Counter(r["stage"] for r in rows)
    unknown = stages["unresolved"]
    return dict(total=len(rows), minimum_failures=len(rows) - unknown, unresolved=unknown,
                stages={k: stages[k] for k in STAGES}, reasons={k: reasons[k] for k in REASON_STAGE})


def screen(packet: Requests, run: Submission):
    """Only packet and run data are used. Recheck even in-memory inputs and retain every first attempt."""
    ordered = Requests.create(packet.records)
    if (ordered != packet or run.requests_sha256 != packet.sha256
            or run != Submission.create(packet, run.system, list(run.responses.values()))):
        raise ValueError("inconsistent packet or response mapping")
    rows = [inspect(item, run.responses[item["id"]]) for item in ordered.records]
    detail = b"".join(encoded(row) + b"\n" for row in rows)
    blob = run.bytes()
    summary = dict(schema="veritas-visible-evidence-v1", requests_sha256=packet.sha256,
                   responses_sha256=digest(blob), manifest_sha256=digest(encoded(run.manifest(blob)) + b"\n"),
                   details_sha256=digest(detail), reference_used=False, review_required=True,
                   totals=count(rows), languages={lang: count([r for r in rows if r["lang"] == lang]) for lang in LANGS})
    return summary, detail


def receipt(summary):
    return digest(encoded(summary) + b"\n")
