"""Conditional Veritas score bounds and a queue of unresolved first replies. Never reads a key."""

from __future__ import annotations

from collections import Counter
import json

from veritas.data import _mentions
from veritas.protocol import Requests, digest, encoded, unpack
from veritas.submission import Submission

from . import excluded_phrases as phrases, excluded_rows, visible_rules as visible

FINDINGS = ("finding", "conditional_finding")
REVIEW = ("unknown_to_review", "other_to_review")
GROUPS = (*FINDINGS, "absence", *REVIEW)
ABSENCES = ("no_table_id", "no_table_label", "neither_present")


def unknown(text, rows):
    """The ID and name need not be from the same row. A conflict can require two rows."""
    identifier = any(any(_mentions(text, row["id"])) for row in rows)
    label = any(visible.label_present(text, row["label"]) for row in rows)
    if identifier and label:
        return "unknown_to_review", "both_possible"
    reason = ("no_table_label" if identifier else "no_table_id") if identifier or label else "neither_present"
    return "absence", reason


def classify(question, rows, attempt, prior, span):
    """The complete prompt and every original finding remain intact. Priority is never a verdict."""
    qid = question["id"]
    short = span.row is not None
    if prior["request"] != qid or prior["lang"] != question["lang"]:
        raise ValueError("the visible check covered another question")
    if prior["stage"] != "unresolved":
        bucket, reason = "finding", prior["reason"]
    elif prior["decision"] == "unknown":
        bucket, reason = unknown(span.keep(question["question"]), rows)
    else:
        extra = excluded_rows.inspect(question, rows, attempt, prior, span)["additional"] if short else None
        bucket, reason = ("conditional_finding", extra) if extra else ("other_to_review", prior["reason"])
    return dict(request=qid, lang=question["lang"], decision=prior["decision"], position=span.kind,
                group=bucket, reason=reason, prior=prior["reason"])


def counts(rows):
    by_group = Counter(r["group"] for r in rows)
    by_absence = Counter(r["reason"] for r in rows if r["group"] == "absence")
    failures = sum(by_group[k] for k in FINDINGS)
    lower = by_group["absence"]
    upper = len(rows)-failures
    if (by_group.keys() - set(GROUPS) or lower != sum(by_absence[k] for k in ABSENCES)
            or sum(by_group[k] for k in REVIEW) != upper-lower):
        raise ValueError("inconsistent review groups")
    return dict(total=len(rows), findings=failures, lower=lower, upper=upper, review=upper-lower,
                groups={k: by_group[k] for k in GROUPS}, absence_reasons={k: by_absence[k] for k in ABSENCES})


def order(records):
    """Retain the public request order within each review group. Never order by output or private fields."""
    ordered = [r for key in REVIEW for r in records if r["group"] == key]
    rank = {r["request"]: i for i, r in enumerate(ordered, 1)}
    if len(rank) != len(ordered) or len({r["request"] for r in records}) != len(records):
        raise ValueError("repeated request")
    return [dict(r, rank=rank.get(r["request"])) for r in records]


def screen(packet: Requests, run: Submission, *, profile=None, pin=None):
    if (profile is None) != (pin is None):
        raise ValueError("a profile and its predeclared plan SHA-256 must be supplied together")
    if profile is not None:
        plan, _ = phrases.plan(packet, profile)
        if phrases.receipt(plan) != pin:
            raise ValueError("this plan does not match the packet and profile")
    visible_result, previous = visible.screen(packet, run)
    records = []
    for req, prior in zip(packet.records, map(json.loads, previous.splitlines()), strict=True):
        q, rows = unpack(req)
        position = (phrases.locate(q, rows, profile) if profile is not None else
                    phrases.Region("none", 0, len(q["question"])))
        records.append(classify(q, rows, run.responses[req["id"]], prior, position))
    entries = order(records)
    details = b"".join(encoded(row) + b"\n" for row in entries)
    languages = {lang: counts([r for r in entries if r["lang"] == lang]) for lang in visible.LANGS}
    totals = counts(entries)
    for result, earlier in [(totals, visible_result["totals"]),
                            *((languages[k], visible_result["languages"][k]) for k in languages)]:
        if result["total"] != earlier["total"] or result["groups"]["finding"] != earlier["minimum_failures"]:
            raise ValueError("different initial screening results")
    info = dict(schema="veritas-review-queue-v1", requests_sha256=packet.sha256,
                responses_sha256=visible_result["responses_sha256"], manifest_sha256=visible_result["manifest_sha256"],
                visible_sha256=visible.receipt(visible_result), plan_sha256=pin, details_sha256=digest(details),
                reference_used=False, assumption_verified=False, official_score=False,
                totals=totals, languages=languages)
    return info, details


def receipt(info):
    return digest(encoded(info)+b"\n")
