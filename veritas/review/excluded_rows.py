"""Inspect extra citation risks under a declared exclusion convention. No answer keys or predicted passes."""

from __future__ import annotations

from veritas.submission import parse_reply

from . import visible_rules as visible


def inspect(question, rows, attempt, prior, position):
    """Preserve every prior finding. Never treat a reference to the removed row alone as an error."""
    reply, issue = parse_reply(attempt)
    scoped = position.row is not None
    cited = bool(scoped and not issue and rows[position.row]["id"] in reply["citations"])
    code = None
    if cited and prior["stage"] == "unresolved":
        text = position.keep(question["question"])
        reason = visible.reason(text, {r["id"]: r for r in rows}, reply)
        stage = visible.REASON_STAGE[reason]
        if stage == "question":
            code = reason
        elif stage != "unresolved":
            raise ValueError("the exclusion cannot change an earlier nontext finding")
    return dict(request=question["id"], lang=question["lang"], position=position.kind, cites_row=cited,
                previous=prior["stage"], original_reason=prior["reason"], additional=code)
