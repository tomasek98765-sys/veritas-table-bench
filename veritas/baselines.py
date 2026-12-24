"""Small, transparent baselines for a closed-world lookup task. No gold inputs."""

from __future__ import annotations

import re

from .data import Suite, key

_START = re.compile(r"(?<!\w)")
_WORD = re.compile(r"\w")


class _Terms:
    """Probe the row dictionary at whole-term boundaries, once per distinct length."""

    def __init__(self, rows: dict[str, dict]):
        self.rows = rows
        self.lengths = sorted({len(term) for term in rows})

    def find(self, text: str) -> set[str]:
        found = set()
        last_end = {}
        covered = 0
        for match in _START.finditer(text):
            start = match.start()
            longest = None
            for length in self.lengths:
                end = start + length
                if end > len(text):
                    break
                term = text[start:end]
                if term not in self.rows or _WORD.match(text, end):
                    continue
                # Like finditer for each literal, skip self-overlaps even when
                # the previous occurrence was hidden inside a longer term.
                if start >= last_end.get(term, 0):
                    last_end[term] = end
                    longest = term
            # A crossing match extends past the previous span. Keep both.
            if longest is not None and last_end[longest] > covered:
                covered = last_end[longest]
                found.add(longest)
        return found


def _label_matches(text: str, ids: set[str], labels: _Terms) -> set[str]:
    """Treat a clearly delimited label as a whole, including an unseen suffix."""
    text = key(text)
    found = labels.find(text)
    if len(found) > 1:
        return found
    quoted = re.findall(r'„([^“]+)“|“([^”]+)”|"([^"]+)"', text)
    if len(quoted) == 1:
        return {key("".join(quoted[0]))} & labels.rows.keys()
    if len(ids) == 1:
        code = re.escape(key(next(iter(ids))))
        # Compact forms such as "A12 (Start Mini)?" and "A12 Start Ultra?".
        suffix = re.search(r"(?<!\w)" + code + r"\s+(?:\(([^()]+)\)|([\w -]+))\??$", text)
        if suffix:
            return {key(suffix[1] or suffix[2])} & labels.rows.keys()
    return found


def _response(case: dict, status: str, *rows: dict) -> dict:
    answer = rows[0] if status == "answer" else {}
    return {"id": case["id"], "status": status, "value": answer.get("value"),
            "unit": answer.get("unit"), "citations": [row["id"] for row in rows]}


class Lookup:
    """Index one document for repeated predictions on either input track."""

    def __init__(self, rows: list[dict]):
        self._ids = _Terms({r["id"]: r for r in rows})
        self._labels = _Terms({key(r["label"]): r for r in rows})

    def predict(self, case: dict, *, use_label: bool) -> dict:
        if "query" in case:
            ids = {case["query"]["id"]} & self._ids.rows.keys()
            labels = {key(case["query"]["label"])} & self._labels.rows.keys()
        else:
            text = case["question"]
            ids = self._ids.find(text)
            labels = _label_matches(text, ids, self._labels) if use_label else set()
        if len(ids) > 1 or (use_label and len(labels) > 1):
            return _response(case, "abstain")
        if not ids or (use_label and not labels):
            return _response(case, "unknown")
        first = self._ids.rows[next(iter(ids))]
        if use_label:
            second = self._labels.rows[next(iter(labels))]
            if first["id"] != second["id"]:
                return _response(case, "conflict", first, second)
        return _response(case, "answer", first)


def predict(case: dict, rows: list[dict], *, use_label: bool) -> dict:
    """Predict one case. Reuse Lookup(rows) for a batch from the same document."""
    return Lookup(rows).predict(case, use_label=use_label)


def demo_runs(suite: Suite, track: str) -> list[tuple[str, list[dict]]]:
    """Run both local policies on the same packet without loading any gold fields."""
    inputs = suite.inputs(track)
    lookups = {slug: Lookup(rows) for slug, rows in suite.documents.items()}
    return [
        (name, [lookups[q["doc"]].predict(q, use_label=flag) for q in inputs])
        for name, flag in [("Pouze ID", False), ("ID i název", True)]
    ]
