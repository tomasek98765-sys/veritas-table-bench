"""Read a benchmark and validate its internal consistency before scoring."""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

FIELDS = ["id", "label", "value", "unit"]
DECIMAL = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?")
SLUG = re.compile(r"[a-z0-9][a-z0-9-]*")
_WORD = re.compile(r"\w")


def _no_duplicates(fields):
    result = {}
    for key, value in fields:
        if key in result:
            raise ValueError(f"duplicate key {key!r}")
        result[key] = value
    return result


def _not_finite(text):
    raise ValueError(f"non-standard number {text}")


def read_jsonl(path: Path) -> list[dict]:
    """Expect one UTF-8 object per line. Fail closed on ambiguous JSON."""
    with path.open(encoding="utf-8-sig") as file:
        return parse_jsonl(file, str(path))


def parse_jsonl(lines: Iterable[str], origin: str) -> list[dict]:
    records = []
    for i, line in enumerate(lines, 1):
        try:
            obj = json.loads(line, object_pairs_hook=_no_duplicates,
                             parse_constant=_not_finite)
            if type(obj) is not dict:
                raise ValueError("expected a JSON object")
            # Reject escaped lone surrogate code points, even in keys.
            json.dumps(obj, ensure_ascii=False, allow_nan=False).encode("utf-8")
        except (ValueError, RecursionError) as exc:
            raise ValueError(f"{origin}:{i}: {exc}") from exc
        records.append(obj)
    if not records:
        raise ValueError(f"{origin}: empty file")
    return records


def write_jsonl(path: Path, records) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as out:
        for obj in records:
            out.write(json.dumps(obj, ensure_ascii=False, allow_nan=False) + "\n")


def key(text: str) -> str:
    return " ".join(text.casefold().split())


def _text(x) -> bool:
    return isinstance(x, str) and bool(x) and x == x.strip() and x.isprintable()


def read_table(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file, strict=True)
        if next(reader, None) != FIELDS:
            raise ValueError(f"{path}: expected columns {FIELDS}")
        return validate_rows(reader, str(path))


def validate_rows(rows: Iterable[list[str]], origin: str) -> list[dict[str, str]]:
    """Apply one table contract to data rows from either CSV or a worksheet."""
    checked = []
    ids, labels = {}, {}
    for i, cells in enumerate(rows, 2):
        if len(cells) != len(FIELDS) or not all(_text(v) for v in cells):
            raise ValueError(f"{origin}:{i}: malformed row, expected four nonempty fields")
        code, label, value, _ = cells
        if not DECIMAL.fullmatch(value):
            raise ValueError(f"{origin}:{i}: invalid decimal in column value")
        normalized = key(label)
        if code in ids or normalized in labels:
            field, first = ("id", ids[code]) if code in ids else ("label", labels[normalized])
            raise ValueError(f"{origin}:{i}: ambiguous ID or label, {field} repeats row {first}")
        ids[code] = labels[normalized] = i
        checked.append(dict(zip(FIELDS, cells)))
    if not checked:
        raise ValueError(f"{origin}: no rows")
    return checked


def extract_pdf(path: Path) -> list[dict]:
    """Optional adapter. Accept only this suite's one-page, ruled PDF format."""
    try:
        import pdfplumber
    except ImportError as exc:
        raise ValueError("PDF mode requires pdfplumber (see requirements-pdf.txt)") from exc
    try:
        with pdfplumber.open(path) as pdf:
            if len(pdf.pages) != 1:
                raise ValueError("expected a single page")
            tables = pdf.pages[0].extract_tables()
    except Exception as exc:
        raise ValueError(f"{path}: PDF extraction failed: {exc}") from exc
    if len(tables) != 1 or not tables[0] or tables[0][0] != FIELDS:
        raise ValueError(f"{path}: expected one table with header {FIELDS}")
    data = []
    for row in tables[0][1:]:
        if len(row) != 4 or not all(isinstance(s, str) for s in row):
            raise ValueError(f"{path}: invalid PDF cells")
        record = dict(zip(FIELDS, row))
        record["value"] = record["value"].replace("−", "-").replace(",", ".")
        data.append(record)
    return data


@dataclass
class Suite:
    root: Path
    documents: dict[str, list[dict]]
    questions: list[dict]
    gold: list[dict]
    source: str

    def inputs(self, track: str) -> list[dict]:
        """Only expose data allowed on the selected track. Never expose the gold."""
        if track not in ("text", "structured"):
            raise ValueError("expected track text or structured")
        return [{k: v for k, v in q.items() if k != "query" or track == "structured"}
                for q in self.questions]


def _index(items: list[dict], origin: str) -> dict[str, dict]:
    index = {}
    for obj in items:
        uid = obj.get("id")
        if not _text(uid) or uid in index:
            raise ValueError(f"{origin}: duplicate or invalid case ID {uid!r}")
        index[uid] = obj
    return index


def _mentions(text: str, term: str) -> Iterator[tuple[int, int]]:
    """Literal spans with Unicode word boundaries, without compiling a pattern per row."""
    if not term:
        return
    offset = 0
    while (start := text.find(term, offset)) != -1:
        end = start + len(term)
        if (start and _WORD.match(text, start - 1)) or _WORD.match(text, end):
            # A rejected candidate may overlap the next valid occurrence.
            offset = start + 1
        else:
            yield start, end
            offset = end


def _audit_question(q: dict) -> None:
    fields = {"id", "doc", "lang", "question", "query"}
    if (set(q) != fields or not all(_text(q[k]) for k in fields - {"query"})
            or not SLUG.fullmatch(q["doc"]) or q["lang"] not in ("cs", "en")
            or type(q["query"]) is not dict or set(q["query"]) != {"id", "label"}
            or not all(_text(v) for v in q["query"].values())):
        raise ValueError(f"invalid question {q.get('id')!r}")
    for field, term in q["query"].items():
        if not any(_mentions(q["question"], term)):
            raise ValueError(f"{q['id']}: missing literal {field} in question")


def _audit_references(suite: Suite) -> None:
    """Check that the published answers have the evidence claimed in the table."""
    from .scoring import evaluate

    # Schema / pair consistency. The independent cell checks below bind gold to data.
    expected = [{k: v for k, v in g.items() if k != "pair"} for g in suite.gold]
    evaluate(suite.gold, expected)
    pairs = defaultdict(list)
    indexes = {
        slug: ({row["id"]: row for row in rows},
               {key(row["label"]): row for row in rows})
        for slug, rows in suite.documents.items()
    }
    for q, g in zip(suite.questions, suite.gold):
        target = q["query"]
        by_id, by_label = indexes[q["doc"]]
        a = by_id.get(target["id"])
        b = by_label.get(key(target["label"]))
        if a is None or b is None:
            ref = ("unknown", None, None, set())
        elif a == b:
            ref = ("answer", a["value"], a["unit"], {a["id"]})
        else:
            ref = ("conflict", None, None, {a["id"], b["id"]})
        if (g["status"], g["value"], g["unit"], set(g["citations"])) != ref:
            raise ValueError(f"{q['id']}: reference inconsistent with document")
        if (g["pair"] is None) != (g["status"] == "unknown"):
            raise ValueError(f"{q['id']}: only unknown cases can be unpaired")
        if g["pair"] is not None:
            pairs[g["pair"]].append(q)
    for name, members in pairs.items():
        if len(members) != 2:
            raise ValueError(f"{name}: expected two cases")
        a, b = members
        changed = [k for k in a["query"] if a["query"][k] != b["query"][k]]
        if a["lang"] != b["lang"] or a["doc"] != b["doc"] or len(changed) != 1:
            raise ValueError(f"{name}: expected one changed selector in the same scope")
        selector = changed[0]
        text = a["question"]
        if not any(text[:start] + b["query"][selector] + text[end:] == b["question"]
                   for start, end in _mentions(text, a["query"][selector])):
            raise ValueError(f"{name}: wording changed outside the target selector")


def load_suite(root: Path, source: str = "csv") -> Suite:
    """Load aligned records. Never fall back to CSV if PDF evidence is missing."""
    root = Path(root)
    if source not in ("csv", "pdf"):
        raise ValueError("expected source csv or pdf")
    questions = read_jsonl(root / "questions.jsonl")
    q_by_id = _index(questions, "questions")
    for q in questions:
        _audit_question(q)
    g_by_id = _index(read_jsonl(root / "gold.jsonl"), "gold")
    if q_by_id.keys() != g_by_id.keys():
        raise ValueError("gold and question IDs differ")
    docs = {}
    for slug in sorted({q["doc"] for q in questions}):
        stem = root / "documents" / slug
        csv_rows = read_table(stem.with_suffix(".csv"))
        if source == "pdf":
            rows = extract_pdf(stem.with_suffix(".pdf"))
            if rows != csv_rows:
                raise ValueError(f"{slug}: PDF and CSV differ, cannot verify references")
            docs[slug] = rows
        else:
            docs[slug] = csv_rows
    suite = Suite(root, docs, questions, [g_by_id[q["id"]] for q in questions], source)
    _audit_references(suite)
    return suite
