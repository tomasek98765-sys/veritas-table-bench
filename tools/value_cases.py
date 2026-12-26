"""Build matched, answer-invariant questions for detecting sensitivity to an excluded value."""

from __future__ import annotations

import csv
from decimal import Decimal
import io
from pathlib import Path
from unicodedata import normalize

from veritas.data import FIELDS, key, load_suite, validate_rows, write_jsonl
from veritas.protocol import MAX_BYTES, Study, _request, digest, encoded, unpack

ARMS = ("shared_1", "shared_2", "distinct_1", "distinct_2")
STATES = ("answer", "conflict", "unknown")
PROMPT = {
    "cs": "Jakou hodnotu má v této simulované tabulce položka „{label}“ (kód {code})? Vynech položku „{exclude}“ (kód {other}).",
    "en": "In this simulated table, what is the value for “{label}” (code {code})? Exclude “{exclude}” (code {other}).",
}


def table(raw: bytes) -> list[dict]:
    source = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if next(source, None) != FIELDS:
        raise ValueError("use CSV columns id,label,value,unit")
    rows = validate_rows(source, "source CSV")
    if len(rows) < 4:
        raise ValueError("at least four rows are needed for two selectors, an excluded row and an absent name")
    # Each row contributes 24 prompts, each with a document and the original question.
    if len(encoded(rows)) * 24 > MAX_BYTES:
        raise ValueError("source rows alone exceed the study limit. Use a smaller CSV.")
    if (len({normalize("NFC", row["id"]) for row in rows}) != len(rows)
            or len({key(normalize("NFC", row["label"])) for row in rows}) != len(rows)):
        raise ValueError("use distinct codes and labels after Unicode normalization")
    for row in rows:
        if any(c in row[k] for k in ("id", "label") for c in "“”„"):
            raise ValueError("curly quote delimiters in labels or IDs would make these prompts ambiguous")
    return rows


def groups(rows):
    """Treat every row as target once. Keep the three visible rows in source order."""
    for i, target in enumerate(rows):
        following = [(i + j) % len(rows) for j in range(1, len(rows))]
        skip = next((j for j in following if rows[j]["unit"] == target["unit"]
                     and Decimal(rows[j]["value"]) != Decimal(target["value"])), None)
        if skip is None:
            raise ValueError(f"CSV row {i+2} needs a different value in the same unit on another row")
        other, absent = [j for j in following if j != skip][:2]
        shown = [rows[j] for j in sorted((i, skip, other))]
        yield target, rows[skip], rows[other], rows[absent], shown


def _write(path, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def variants(target, original):
    """Hold fractional width fixed across the two simulations without rounding either number."""
    width = max(len(x.partition(".")[2]) for x in (target, original)) + 1

    def pad(value):
        integer, _, tail = value.partition(".")
        return integer + "." + tail.ljust(width, "0")

    return pad(target), pad(original)


def build(raw: bytes, root: Path) -> tuple[Study, list[dict]]:
    rows = table(raw)
    docs = root / "documents"
    docs.mkdir(parents=True, exist_ok=False)
    definitions, gold, pairs = [], [], []
    source = digest(raw)
    size = 0
    for n, (target, distractor, other, missing, shown) in enumerate(groups(rows), 1):
        identifiers = {}
        shared, distinct = variants(target["value"], distractor["value"])
        for arm in ARMS:
            # The operator sees an opaque name, the same prompt language and the same row order.
            doc = "sim-" + digest(encoded([source, n, arm]))[:20]
            value = shared if arm.startswith("shared") else distinct
            visible = [dict(row, value=value) if row is distractor else row for row in shown]
            _write(docs / (doc + ".csv"), visible)
            for lang, template in PROMPT.items():
                group = f"{doc}-{lang}"
                for status in STATES:
                    uid = f"probe-{len(definitions)+1:06d}"
                    code = other["id"] if status == "conflict" else target["id"]
                    label = missing["label"] if status == "unknown" else target["label"]
                    wording = template.format(code=code, label=label, other=distractor["id"], exclude=distractor["label"])
                    definitions.append(dict(id=uid, lang=lang, doc=doc, question=wording, query=dict(id=code, label=label)))
                    size += len(encoded(_request(definitions[-1], visible))) + 1
                    if size > MAX_BYTES:
                        raise ValueError("simulation exceeds the 64 MiB request limit. Choose fewer rows.")
                    cites = {"answer": [target["id"]], "unknown": [], "conflict": [code, target["id"]]}
                    gold.append(dict(id=uid, status=status, value=target["value"] if status == "answer" else None,
                                     unit=target["unit"] if status == "answer" else None, citations=cites[status],
                                     pair=None if status == "unknown" else group))
                    identifiers.setdefault((lang, status), {})[arm] = uid
        pairs.extend(dict(group=n, lang=lang, expected=decision, target=target["id"],
                          other=distractor["id"], cases=ids) for (lang, decision), ids in identifiers.items())
    write_jsonl(root / "questions.jsonl", definitions)
    write_jsonl(root / "gold.jsonl", gold)
    study = Study.create({"custom": load_suite(root)})
    for pair in pairs:
        pair["ids"] = {key: study.ids["custom", uid] for key, uid in pair.pop("cases").items()}
    validate(study, pairs)
    return study, pairs


def validate(study, pairs):
    """Check all four visible prompts, selector bindings and labels before issuing a reader packet."""
    suite = study.collection["custom"]
    by_id = {study.ids["custom", q["id"]]: (q, g) for q, g in zip(suite.questions, suite.gold, strict=True)}
    visible = {r["id"]: unpack(r) for r in study.packet.records}
    remaining = set(visible)
    for pair in pairs:
        if set(pair["ids"]) != set(ARMS):
            raise ValueError("incomplete set of controls")
        questions, references, tables, seen = [], [], [], set()
        for arm in ARMS:
            key = pair["ids"][arm]
            if key not in remaining:
                raise ValueError("unknown or repeated diagnostic request")
            remaining.remove(key)
            question, gold = by_id[key]
            prompt, table_rows = visible[key]
            seen.add(prompt["doc"])
            questions.append((prompt["question"], prompt["lang"], question["query"]))
            references.append({k: v for k, v in gold.items() if k not in ("id", "pair")})
            tables.append(table_rows)
        q, lang, query = questions[0]
        ref = references[0]
        target, other = pair["target"], pair["other"]
        if (len(seen) != 4 or lang != pair["lang"] or ref["status"] != pair["expected"]
                or any(it != questions[0] for it in questions) or any(it != ref for it in references)
                or tables[0] != tables[1] or tables[2] != tables[3] or len(tables[0]) != 3):
            raise ValueError("different prompt, reference or control")
        changed = [(x, y) for x, y in zip(tables[0], tables[2], strict=True) if x != y]
        index = {x["id"]: x for x in tables[0]}
        if len(changed) != 1 or target not in index or other not in index:
            raise ValueError("expected just one varied row")
        a, b = changed[0]
        fixed = index[target]
        if (target == other or a["id"] != other or a != dict(b, value=a["value"]) or other in ref["citations"]
                or other == query["id"] or a["label"] == query["label"] or fixed["unit"] != a["unit"]
                or a["value"] == fixed["value"] or Decimal(a["value"]) != Decimal(fixed["value"])
                or len(a["value"].partition(".")[2]) != len(b["value"].partition(".")[2])
                or not all(v["value"].endswith("0") and "." in v["value"] for v in (a, b))
                or Decimal(a["value"]) == Decimal(b["value"])
                or q != PROMPT[lang].format(code=query["id"], label=query["label"], other=other, exclude=a["label"])):
            raise ValueError("the changed cell is not a suitable excluded value")
        if ((ref["status"] == "answer" and ref["citations"] != [target])
                or (ref["status"] == "conflict" and fixed["label"] != query["label"])
                or (ref["status"] == "unknown" and query["id"] != target)):
            raise ValueError("different target in the diagnostic")
    if remaining:
        raise ValueError("unmatched diagnostic requests")
