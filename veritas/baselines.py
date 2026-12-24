"""Small, transparent baselines for a closed-world lookup task. No gold inputs."""

from __future__ import annotations

import re
from .data import key


def _find(text: str, vocabulary: list[str]) -> set[str]:
    """Accept whole terms. Suppress a short match inside a longer known term."""
    hits = []
    for token in vocabulary:
        for match in re.finditer(r"(?<!\w)" + re.escape(token) + r"(?!\w)", text):
            hits.append((match.start(), match.end(), token))
    return {token for start, end, token in hits
            if not any(i <= start and j >= end and (i < start or j > end)
                       for i, j, _ in hits)}


def _label_matches(text: str, ids: set[str], labels: dict) -> set[str]:
    """Treat a clearly delimited label as a whole, including an unseen suffix."""
    text = key(text)
    found = _find(text, list(labels))
    if len(found) > 1:
        return found
    quoted = re.findall(r'„([^“]+)“|“([^”]+)”|"([^"]+)"', text)
    if len(quoted) == 1:
        return {key("".join(quoted[0]))} & labels.keys()
    if len(ids) == 1:
        code = re.escape(key(next(iter(ids))))
        # Compact forms such as "A12 (Start Mini)?" and "A12 Start Ultra?".
        suffix = re.search(r"(?<!\w)" + code + r"\s+(?:\(([^()]+)\)|([\w -]+))\??$", text)
        if suffix:
            return {key(suffix[1] or suffix[2])} & labels.keys()
    return found


def _response(case: dict, status: str, *rows: dict) -> dict:
    answer = rows[0] if status == "answer" else {}
    return {"id": case["id"], "status": status, "value": answer.get("value"),
            "unit": answer.get("unit"), "citations": [row["id"] for row in rows]}


def predict(case: dict, rows: list[dict], *, use_label: bool) -> dict:
    """Choose one rule and one input track. Each case sees just its own document."""
    by_id = {r["id"]: r for r in rows}
    by_label = {key(r["label"]): r for r in rows}
    if "query" in case:
        ids = {case["query"]["id"]} & by_id.keys()
        labels = {key(case["query"]["label"])} & by_label.keys()
    else:
        text = case["question"]
        ids = _find(text, list(by_id))
        labels = _label_matches(text, ids, by_label) if use_label else set()
    if len(ids) > 1 or (use_label and len(labels) > 1):
        return _response(case, "abstain")
    if not ids or (use_label and not labels):
        return _response(case, "unknown")
    first = by_id[next(iter(ids))]
    if use_label:
        second = by_label[next(iter(labels))]
        if first["id"] != second["id"]:
            return _response(case, "conflict", first, second)
    return _response(case, "answer", first)
