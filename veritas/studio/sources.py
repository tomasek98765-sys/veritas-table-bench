"""Strict single-line CSV and column projection for authoring offline cases.

All data is text. Unmapped columns stop at the input boundary. A user who chooses
a generated row ID should freeze the projection before permuting a source table.
"""
from __future__ import annotations

import csv

from .contracts import MAX_BYTES, MAX_ROWS, Invalid, check, fields, ids, text
from .tables import row, units

SEPARATORS = (",", ";", "\t")
MAX_COLS = 128
FIELDS = ("id", "label", "value", "unit", "group")
LINKS = ("id", "key", "label")


def _parse(lines, sep):
    rows = []
    for line in lines:
        # Python's strict CSV mode still accepts quotes inside unquoted fields.
        # Check those against the original tokens, also rejecting partial quotes.
        try:
            values = next(csv.reader([line], delimiter=sep, strict=True))
        except (csv.Error, StopIteration) as exc:
            raise Invalid("unreadable CSV row") from exc
        check(2 <= len(values) <= MAX_COLS and
              (not rows or len(values) == len(rows[0])), "uneven or unsupported column count")
        offset = 0
        for value in values:
            check(len(value) <= 8192, "oversized cell")
            if line[offset:offset+1] == '"':
                token = '"' + value.replace('"', '""') + '"'
                check(line.startswith(token, offset), "invalid quotes")
                offset += len(token)
            else:
                check('"' not in value, "quote inside unquoted field")
                offset += len(value)
            offset += 1
        check(offset == len(line)+1, "invalid field length")
        rows.append(values)
    names = [text(s, "column", 128) for s in rows[0]]
    check(len(set(names)) == len(names), "duplicate column")
    return dict(headers=names, records=rows[1:], separator=sep)


def parse_csv(raw, sep=None):
    if type(raw) is bytes:
        try:
            raw = raw.decode("utf-8")
        except UnicodeError as exc:
            raise Invalid("expected UTF-8 data") from exc
    check(type(raw) is str and len(raw) <= MAX_BYTES, "invalid CSV size")
    try:
        check(len(raw.encode()) <= MAX_BYTES and "\0" not in raw, "invalid CSV data")
    except UnicodeError as exc:
        raise Invalid("invalid CSV text") from exc
    lines = raw.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n").removesuffix("\n").split("\n")
    check(2 <= len(lines) <= MAX_ROWS + 1 and all(lines), "expected a header and 1–256 data rows")
    if sep is not None:
        check(sep in SEPARATORS, "unsupported delimiter")
        return _parse(lines, sep)
    tables = []
    for candidate in SEPARATORS:
        try:
            tables.append(_parse(lines, candidate))
        except Invalid:
            pass
    check(len(tables) == 1, "cannot detect a single separator, set it explicitly")
    return tables[0]


def default_mapping(sheet, *, links=False):
    """Match standard headers first. Leave optional roles empty when in doubt."""
    names = sheet["headers"]
    keys = LINKS if links else FIELDS
    chosen = {key: next((s for s in names if s.isascii() and s.lower() == key), None) for key in keys}
    essential = ("key", "label") if links else ("label", "value")
    available = [s for s in names if s not in chosen.values()]
    # Do not silently include unrelated notes as a grouping column.
    for k in essential:
        if not chosen[k] and available:
            chosen[k] = available.pop(0)
    if not all(chosen[k] for k in essential):
        chosen = {k: None for k in keys}
        for k, s in zip(essential, names):
            chosen[k] = s
    return chosen


def project(sheet, mapping=None, *, fixed_unit=None, comma=False, links=False):
    """Use only the selected cells. Blank values are null, and zero remains zero."""
    mapping = default_mapping(sheet, links=links) if mapping is None else mapping
    keys = LINKS if links else FIELDS
    fields(mapping, " ".join(keys))
    names = sheet["headers"]
    used = [v for v in mapping.values() if v is not None]
    check(all(type(s) is str and s in names for s in used) and len(used) == len(set(used)),
          "columns must be present and distinct")
    check(mapping["label"] and mapping["key" if links else "value"], "required column missing")
    if links:
        check(not comma and fixed_unit is None, "invalid mapping options")
    else:
        check(type(comma) is bool, "invalid decimal option")
        if mapping["unit"] is None:
            text(fixed_unit, "constant unit", 64)
        else:
            check(fixed_unit is None, "choose either a unit column or a fixed unit")
    indexes = {k: names.index(s) for k, s in mapping.items() if s is not None}
    result = []
    for i, record in enumerate(sheet["records"], 2):
        data = {k: record[idx] for k, idx in indexes.items()}
        key = data.get("id", ("m" if links else "r") + str(i))
        label = text(data["label"], "label")
        if links:
            result.append(dict(id=key, key=text(data["key"], "join key"), label=label))
            continue
        value = data["value"] or None
        if value is not None:
            check(not comma or "." not in value, "expected decimal comma")
            value = value.replace(",", ".") if comma else value
            units(value)
        unit = text(data.get("unit", fixed_unit), "unit", 64)
        group = data.get("group") or None
        if group is not None:
            text(group, "group")
        result.append(row(key, label, value, unit, group))
    ids([r["id"] for r in result])
    return result
