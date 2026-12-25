"""Turn human-written question patterns into audited, table-grounded minimal pairs."""

from __future__ import annotations

import csv
import hashlib
import json
import re
from collections.abc import Iterator
from pathlib import Path

from .data import Suite, _text, key, write_jsonl
from .datasets import write_generated
from .ingest import DELIMITERS

COLUMNS = ["table", "lang", "question", "id", "label", "change_id", "change_label"]
_SLOT = re.compile(r"\{(id|label)\}")


def _rows(path: Path) -> Iterator[tuple[int, list[str]]]:
    """The recipe has its own strict UTF-8 header, independent of the source tables."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        first = stream.readline()
        for delimiter in DELIMITERS.values():
            try:
                header = next(csv.reader([first], delimiter=delimiter, strict=True))
            except csv.Error:
                continue
            if header == COLUMNS:
                break
        else:
            raise ValueError(f"{path}: expected UTF-8 CSV with header {','.join(COLUMNS)}")
        reader = csv.reader(stream, delimiter=delimiter, strict=True)
        try:
            for number, row in enumerate(reader, 2):
                if len(row) != len(COLUMNS) or any(not _text(v) for v in row[:5]) or any(
                    v and not _text(v) for v in row[5:]
                ):
                    raise ValueError(f"{path}:{number}: expected seven fields, only changes may be empty")
                yield number, row
        except csv.Error as exc:
            raise ValueError(f"{path}:{reader.line_num+1}: {exc}") from exc


def _render(pattern: str, query: dict, origin: str) -> str:
    matches = list(_SLOT.finditer(pattern))
    if (sorted(m[1] for m in matches) != ["id", "label"]
            or re.search(r"[{}]", _SLOT.sub("", pattern))):
        raise ValueError(f"{origin}: question must contain exactly one {{id}} and one {{label}}")
    # Substitute both at once. Braces and replacement escapes inside cells are data.
    text = _SLOT.sub(lambda m: query[m[1]], pattern)
    shift = 0
    for m in matches:
        start = m.start() + shift
        end = start + len(query[m[1]])
        if (start and re.match(r"\w", text[start-1])) or re.match(r"\w", text[end:end+1]):
            raise ValueError(f"{origin}: separate the {{{m[1]}}} slot from surrounding words")
        shift += len(query[m[1]]) - len(m[0])
    return text


def _compile(cells: list[str], tables: dict, indexes: dict, origin: str) -> list[tuple[dict, dict]]:
    number, lang, pattern, code, label, change_id, change_label = cells
    if number not in tables:
        raise ValueError(f"{origin}: table must be a number from 1 to {len(tables)}")
    if lang not in ("cs", "en"):
        raise ValueError(f"{origin}: lang must be cs or en")
    if change_id and change_label:
        raise ValueError(f"{origin}: change exactly one selector for a pair")
    doc = tables[number]
    ids, labels = indexes[doc]
    a, b = ids.get(code), labels.get(key(label))

    def question(active_id, active_label):
        query = {"id": active_id, "label": active_label}
        return {"doc": doc, "lang": lang, "question": _render(pattern, query, origin), "query": query}

    initial = question(code, label)
    if not (change_id or change_label):
        if a is not None and b is not None:
            raise ValueError(f"{origin}: an unpaired case needs at least one absent ID or label")
        return [(initial, {"status": "unknown", "value": None, "unit": None, "citations": [], "pair": None})]

    if a is None or b is not a:
        raise ValueError(f"{origin}: original ID and label must select the same row for a pair")
    other = ids.get(change_id) if change_id else labels.get(key(change_label))
    if other is None or other is a:
        raise ValueError(f"{origin}: changed selector must identify a different row in the same table")
    altered = question(change_id or code, change_label or label)
    pair = "p" + _order(initial)[:20]
    return [
        (initial, {"status": "answer", "value": a["value"], "unit": a["unit"],
                   "citations": [a["id"]], "pair": pair}),
        (altered, {"status": "conflict", "value": None, "unit": None,
                   "citations": [a["id"], other["id"]], "pair": pair}),
    ]


def _order(question: dict) -> str:
    return hashlib.sha256((question["doc"] + "\n" + question["question"]).encode()).hexdigest()


def create_authored(folder: Path, documents: dict[str, list[dict]], path: Path) -> None:
    """Derive evidence from canonical cells, then recheck it with the ordinary loader."""
    tables = {str(n): doc for n, doc in enumerate(documents, 1)}
    indexes = {doc: ({r["id"]: r for r in rows}, {key(r["label"]): r for r in rows})
               for doc, rows in documents.items()}
    records, used = {}, set()
    for number, cells in _rows(path):
        origin = f"{path}:{number}"
        for question, gold in _compile(cells, tables, indexes, origin):
            order = _order(question)
            if order in records:
                raise ValueError(f"{origin}: duplicate question from row {records[order][2]} in the same table")
            records[order] = (question, gold, number)
            used.add(question["doc"])
    if not records:
        raise ValueError(f"{path}: no question rows")
    if used != documents.keys():
        missing = [num for num, doc in tables.items() if doc not in used]
        raise ValueError(f"{path}: no questions for table {', '.join(missing)}")

    ordered = [records[k] for k in sorted(records)]
    canonical = json.dumps([documents, [q for q, _, _ in ordered]],
                           sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    tag = hashlib.sha256(canonical.encode()).hexdigest()[:16]
    questions, references, mapping = [], [], []
    for i, (q, g, number) in enumerate(ordered, 1):
        uid = f"w{tag}-{i:04d}"
        questions.append(dict(id=uid, **q))
        references.append(dict(id=uid, **g))
        mapping.append({"row": number, "id": uid, "status": g["status"]})
    write_generated(Suite(folder, documents, questions, references, "csv"))
    write_jsonl(folder / "case-map.jsonl", sorted(mapping, key=lambda x: (x["row"], x["status"])))
