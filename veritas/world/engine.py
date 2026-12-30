"""Build matched one-question requests using the frozen Veritas selectors and keys."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from io import StringIO
from pathlib import Path
import re
from unicodedata import normalize

from veritas.data import FIELDS, key, validate_rows
from veritas.datasets import generated_suite
from veritas.protocol import Requests, digest, encoded
from . import LANGUAGES, PROTOCOL
from .catalog import instructions, question

MAX_CSV = 256 * 1024
MAX_ROWS = 200
MAX_TABLE = 32 * 1024
MAX_OUTPUT = 2 * 1024 * 1024
MAX_SAVE = 12 * 1024 * 1024
MAX_PACKET = 32 * 1024 * 1024
QUOTES = '"„“”«»「」'
SAMPLE = """id,label,value,unit
K-17,Olše,12.4,kg
K-22,Bříza,12.5,kg
K-36,Dub,12.5,kg
K-45,Lípa,23.0,kg
"""

# Read visible digits common to the supported scripts. Do not repair answers.
DIGITS = "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹०१२३४५६७८९০১২৩৪৫৬৭৮৯０１２３４５６７８９"
CONVERT = str.maketrans(DIGITS + "−－٫．，", "0123456789" * 5 + "--..,")


def checked_rows(rows: list[dict]) -> list[dict]:
    if not isinstance(rows, list) or not 2 <= len(rows) <= MAX_ROWS:
        raise ValueError(f"expected 2 to {MAX_ROWS} rows")
    if any(type(r) is not dict or set(r) != set(FIELDS) for r in rows):
        raise ValueError("use only id,label,value,unit")
    result = validate_rows(([row[k] for k in FIELDS] for row in rows), "table")
    labels, ids = set(), set()
    for i, row in enumerate(result, 2):
        if any(len(s) > 160 for s in row.values()) or len(row["id"]) > 64:
            raise ValueError(f"row {i}: maximum 64 characters per ID and 160 per field")
        if (" " in row["id"] or any(c in row[k] for k in ("id", "label") for c in QUOTES)):
            raise ValueError(f"row {i}: avoid spaces in IDs and quotation marks in IDs or labels")
        label = normalize("NFC", key(row["label"]))
        code = normalize("NFC", row["id"])
        if label in labels or code in ids:
            raise ValueError(f"row {i}: ambiguous Unicode ID or label")
        labels.add(label)
        ids.add(code)
    if len(encoded(result)) > MAX_TABLE:
        raise ValueError(f"table exceeds the {MAX_TABLE} byte JSON limit")
    return result


def parse_csv(text: str, *, comma: bool = False) -> list[dict]:
    """Accept an exact four-column header so an extra column can never leak into a prompt."""
    if len(text.encode()) > MAX_CSV:
        raise ValueError(f"CSV exceeds {MAX_CSV} bytes")
    text = text.removeprefix("\ufeff")
    first = re.split("[\r\n]", text, maxsplit=1)[0]
    delim = next((d for d in (",", ";", "\t") if first == d.join(FIELDS)), None)
    if delim is None:
        raise ValueError("expected id,label,value,unit separated by commas, semicolons or tabs")
    try:
        # Keep quotes strict even in unquoted fields, as in the offline CSV parser.
        unquoted = '[^"\r\n' + re.escape(delim) + ']*'
        cell = '(?:"(?:[^"]|"")*"|' + unquoted + ')'
        record = re.compile(cell + "(?:" + re.escape(delim) + cell + "){3}")
        source = re.split(r"\r\n?|\n", text)
        if source[-1] == "":
            source.pop()
        if not 3 <= len(source) <= MAX_ROWS + 1:
            raise ValueError(f"expected 2 to {MAX_ROWS} data rows")
        rows = []
        for i, line in enumerate(source[1:], 2):
            if not record.fullmatch(line):
                raise ValueError(f"row {i}: expected four columns with valid quoting")
            code, label, value, unit = next(csv.reader([line], delimiter=delim, strict=True))
            value = value.translate(CONVERT)
            if comma:
                if "." in value:
                    raise ValueError(f"row {i}: use decimal commas or turn off comma mode")
                value = value.replace(",", ".")
            rows.append(dict(id=code, label=label, value=value, unit=unit))
    except csv.Error as exc:
        raise ValueError("invalid CSV") from exc
    return checked_rows(rows)


def standard(rows: list[dict]) -> str:
    out = StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(checked_rows(rows))
    return out.getvalue()


def languages(selection: list[str] | tuple[str, ...]) -> list[str]:
    if (not isinstance(selection, (list, tuple)) or not selection
            or any(code not in LANGUAGES for code in selection) or len(set(selection)) != len(selection)):
        raise ValueError("choose different language codes from " + ", ".join(LANGUAGES))
    return [c for c in LANGUAGES if c in selection]


@dataclass(frozen=True)
class Project:
    rows: list[dict]
    codes: list[str]
    prompts: str
    track: str
    cases: list[dict]
    packet: Requests

    def settings(self) -> dict:
        return dict(protocol=PROTOCOL, rows=self.rows, languages=self.codes, prompts=self.prompts,
                    track=self.track, requests_sha256=self.packet.sha256)

    def requests(self) -> bytes:
        return b"".join(encoded(r) + b"\n" for r in self.packet.records)


def _request(rows: list[dict], public: dict, intro: str, track: str) -> dict:
    # IDs bind only public information. They remain stable across subsets and UI changes.
    uid = "w-" + digest(encoded([PROTOCOL, track, intro, public, rows]))[:32]
    body = dict(document=public["doc"], rows=rows, questions=[dict(public, id=uid)])
    prompt = intro + "\n" + encoded(body).decode() + "\n"
    return dict(id=uid, prompt_sha256=digest(prompt.encode()), prompt=prompt)


def _selection(suite, pairs):
    """Choose whole pairs before expanding the table into each prompt."""
    items = [(q, ref, digest(encoded([q["doc"], q["query"]])))
             for q, ref in zip(suite.questions, suite.gold, strict=True) if q["lang"] == "en"]
    if pairs is None:
        return items
    if type(pairs) is not int or pairs not in (1, 2):
        raise ValueError("choose a quick or six-question sample")
    ordered = sorted(items, key=lambda x: x[2])
    matched = set([ref["pair"] for _, ref, _ in ordered if ref["status"] == "answer"][:pairs])
    missing = set([group for _, ref, group in ordered if ref["status"] == "unknown"][:pairs])
    return [x for x in items if x[1]["pair"] in matched or x[2] in missing]


def build(rows: list[dict], codes: list[str] | tuple[str, ...] = LANGUAGES, *,
          prompts: str = "match", track: str = "text", sample_pairs: int | None = None) -> Project:
    """One exact cross-language group per selector. Keep answer/conflict pairs separate."""
    rows = checked_rows(rows)
    codes = languages(codes)
    if prompts not in ("match", *LANGUAGES) or track not in ("text", "structured"):
        raise ValueError("invalid instruction language or track")
    original = generated_suite(Path("."), {"custom": rows}, "paired")
    selected = _selection(original, sample_pairs)
    if len(encoded(rows)) * len(selected) * len(codes) > MAX_PACKET:
        raise ValueError("requests exceed 32 MiB, choose fewer languages or rows")
    cases, requests, size = [], [], 0
    seen = set()
    for q, key_row, group in selected:
        query = q["query"]
        for code in codes:
            text = question(code, query)
            if (code, text) in seen:
                raise ValueError("ambiguous question")
            seen.add((code, text))
            public = dict(doc=q["doc"], lang=code, question=text)
            if track == "structured":
                public["query"] = query
            guide = code if prompts == "match" else prompts
            request = _request(rows, public, instructions(guide, track), track)
            size += len(encoded(request)) + 1
            if size > MAX_PACKET:
                raise ValueError("requests exceed 32 MiB, choose fewer languages or rows")
            uid = request["id"]
            pair = key_row["pair"]
            gold = dict(key_row, id=uid, pair=(code + "-" + pair.split("-", 1)[1] if pair else None))
            cases.append(dict(public, id=uid, query=query, group=group, gold=gold))
            requests.append(request)
    cases.sort(key=lambda c: c["id"])
    packet = Requests.create(requests)
    count = 3 * (sample_pairs or len(rows))
    if len({c["group"] for c in cases}) != count or len(cases) != count * len(codes):
        raise ValueError("incomplete language alignment")
    return Project(rows, codes, prompts, track, cases, packet)
