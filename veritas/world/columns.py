"""Opt-in projection for a CSV with unrelated fields. Never include a discarded column in output."""
from __future__ import annotations

import csv
import re
from unicodedata import normalize

from veritas.data import key
from veritas.protocol import read_file
from .engine import MAX_CSV, MAX_ROWS, SAMPLE, checked_rows, CONVERT, parse_csv

SEPARATORS = {"comma": ",", "semicolon": ";", "tab": "\t"}


def _parse(lines: list[str], delim: str) -> tuple[list[str], list[list[str]]]:
    # Validate quotes before csv.reader. A quote inside an unquoted field is otherwise accepted.
    sep = re.escape(delim)
    cell = '(?:"(?:[^"]|"")*"|[^"' + sep + ']*)'
    valid = re.compile(cell + "(?:" + sep + cell + ")*")
    records = []
    for i, line in enumerate(lines, 1):
        if not valid.fullmatch(line):
            raise ValueError(f"line {i}: invalid quoting")
        try:
            row = next(csv.reader([line], delimiter=delim, strict=True))
        except csv.Error as exc:
            raise ValueError(f"line {i}: invalid CSV") from exc
        if not 3 <= len(row) <= 128 or (records and len(row) != len(records[0])):
            raise ValueError(f"line {i}: inconsistent width or outside 3 to 128 columns")
        records.append(row)
    header = records[0]
    if (any(not s or s.strip() != s or not s.isprintable() or len(s) > 160 for s in header)
            or len({normalize("NFC", key(s)) for s in header}) != len(header)):
        raise ValueError("use distinct, printable headers of at most 160 characters")
    return header, records[1:]


def columns(text: str, separator: str = "auto") -> tuple[list[str], list[list[str]]]:
    if len(text.encode()) > MAX_CSV:
        raise ValueError(f"CSV exceeds {MAX_CSV} bytes")
    lines = re.split(r"\r\n?|\n", text.removeprefix("\ufeff"), maxsplit=MAX_ROWS + 2)
    if lines[-1] == "":
        lines.pop()
    if not 3 <= len(lines) <= MAX_ROWS + 1:
        raise ValueError(f"expected a header and 2 to {MAX_ROWS} single-line data rows")
    if separator in SEPARATORS:
        return _parse(lines, SEPARATORS[separator])
    if separator != "auto":
        raise ValueError("unknown separator")
    matches = []
    for delim in SEPARATORS.values():
        try:
            matches.append(_parse(lines, delim))
        except ValueError:
            continue
    if len(matches) != 1:
        raise ValueError("check column names and quoting or choose the separator explicitly")
    return matches[0]


def mapped(text: str, fields: list[str], *, separator: str = "auto",
           fixed_unit: str | None = None, comma: bool = False, qualifier: str | None = None) -> list[dict]:
    """Include a disambiguator only on explicit selection. Never infer one from a private column."""
    header, records = columns(text, separator)
    if (len(fields) != (4 if fixed_unit is None else 3) or len(set(fields)) != len(fields)
            or any(name not in header for name in fields)):
        raise ValueError("select distinct ID, label and value columns plus a unit column or fixed unit")
    indexes = [header.index(name) for name in fields]
    if qualifier is not None and (qualifier not in header or qualifier in fields):
        raise ValueError("choose a separate column to qualify labels")
    extra = None if qualifier is None else header.index(qualifier)
    rows = []
    for i, record in enumerate(records, 2):
        code, name, raw = (record[k] for k in indexes[:3])
        if extra is not None:
            detail = record[extra]
            if not all(x and x.isprintable() and x.strip() == x for x in (name, detail)):
                raise ValueError(f"row {i}: check the label and qualifier")
            name = f"{name} ({detail})"
        value = raw.translate(CONVERT)
        if comma:
            if "." in value:
                raise ValueError(f"row {i}: use decimal commas or turn off comma mode")
            value = value.replace(",", ".")
        unit = fixed_unit if fixed_unit is not None else record[indexes[3]]
        rows.append(dict(id=code, label=name, value=value, unit=unit))
    return checked_rows(rows)


def options(cmd):
    cmd.add_argument("--decimal-comma", action="store_true", help="fractions use a comma")
    cmd.add_argument("--columns", nargs="+", metavar="NAME",
                     help="select ID, label, value, unit headers in order, or three with --fixed-unit")
    cmd.add_argument("--fixed-unit", help="shared unit for a three-column mapping")
    cmd.add_argument("--qualifier", metavar="NAME", help="append a selected field to every label, e.g. city (state)")
    cmd.add_argument("--separator", choices=("auto", *SEPARATORS), default="auto")


def selected(args):
    """Use one CLI projection for table workspaces, guided tests and A/B comparisons."""
    mapped_only = args.fixed_unit is not None or args.qualifier is not None or args.separator != "auto"
    if not args.table:
        if mapped_only or args.columns or args.decimal_comma:
            raise ValueError("use CSV options with --table")
        return parse_csv(SAMPLE)
    text = read_file(args.table, MAX_CSV).decode()
    if args.columns:
        return mapped(text, args.columns, separator=args.separator, fixed_unit=args.fixed_unit,
                      comma=args.decimal_comma, qualifier=args.qualifier)
    if mapped_only:
        raise ValueError("choose --columns to use a qualifier, fixed unit or separator")
    return parse_csv(text, comma=args.decimal_comma)
