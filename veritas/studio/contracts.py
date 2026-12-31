"""Portable, bounded interchange for the Studio. No permissive JSON coercions."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from typing import Any

CASE = "veritas-case-v1"
TRACE = "veritas-trace-v1"
RESULT = "veritas-result-v1"
PACKET = "veritas-reader-v1"
ENVELOPE = "veritas-file-v1"
LEDGER = "invoice-v1"
TABLE = "table-v1"
MAX_BYTES = 4 * 1024 * 1024
MAX_ROWS = 256
MAX_STEPS = 128
ORIGINS = ("scripted", "manual", "recorded", "model")
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
_TEXT = re.compile(r"[^\x00-\x1f\x7f-\x9f\ud800-\udfff]+")
_AMOUNT = re.compile(r"(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,2})?")


class Invalid(ValueError):
    """The input is outside the contract. Do not assign a model score."""


def check(ok: object, message: str) -> None:
    if not ok:
        raise Invalid(message)


def fields(obj: object, names: str) -> None:
    check(type(obj) is dict and obj.keys() == set(names.split()), "expected exactly " + names)


def text(value: object, label: str = "text", limit: int = 256) -> str:
    check(type(value) is str and 0 < len(value) <= limit and value == value.strip(" ")
          and _TEXT.fullmatch(value), "invalid " + label)
    return value


def ident(value: object) -> str:
    check(type(value) is str and _ID.fullmatch(value), "invalid identifier")
    return value


def ids(values: object, limit: int = MAX_ROWS) -> list:
    check(type(values) is list and len(values) <= limit, "expected a bounded list of identifiers")
    check(len(set(map(ident, values))) == len(values), "duplicate identifier")
    return values


def amount(value: object) -> int:
    """Parse invoice units into integer hundredths. Never use binary floats."""
    check(type(value) is str and _AMOUNT.fullmatch(value), "expected an unsigned decimal string")
    whole, _, part = value.partition(".")
    return 100 * int(whole) + int(part.ljust(2, "0"))


def _pairs(items: list) -> dict:
    checked = dict(items)
    check(len(checked) == len(items), "duplicate object key")
    return checked


def _non_integer(_: str):
    raise Invalid("only integer JSON numbers are allowed")


def _tree(value: Any, depth: int = 0) -> None:
    check(depth <= 24, "input exceeds depth limit")
    if type(value) is dict:
        for key, child in value.items():
            check(type(key) is str and key.isascii() and _TEXT.fullmatch(key), "expected ASCII field names")
            _tree(child, depth + 1)
    elif type(value) is list:
        for child in value:
            _tree(child, depth + 1)
    elif type(value) is str:
        check(not re.search(r"[\ud800-\udfff]", value), "invalid Unicode")
    elif type(value) is int:
        check(0 <= value <= 2147483647, "number outside portable range")
    else:
        check(value is None or type(value) is bool, "unsupported JSON value")


def canonical(value: Any) -> bytes:
    _tree(value)
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    check(len(raw) <= MAX_BYTES, "input exceeds size limit")
    return raw


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def loads(raw: str | bytes) -> dict:
    try:
        check(type(raw) in (str, bytes) and len(raw) <= MAX_BYTES, "expected bounded UTF-8 data")
        if type(raw) is bytes:
            raw = raw.decode("utf-8")
        check(len(raw.encode()) <= MAX_BYTES, "input exceeds size limit")
        value = json.loads(raw, object_pairs_hook=_pairs, parse_float=_non_integer, parse_constant=_non_integer)
        check(type(value) is dict, "expected an object")
        _tree(value)
        return value
    except Invalid:
        raise
    except (ValueError, RecursionError, UnicodeError) as exc:
        raise Invalid("invalid UTF-8 JSON") from exc


def seal(value: dict) -> dict:
    check(type(value) is dict, "expected an object")
    return dict(schema=ENVELOPE, sha256=digest(value), content=value)


def unseal(envelope: dict, schema: str | None = None) -> dict:
    fields(envelope, "schema sha256 content")
    check(envelope["schema"] == ENVELOPE and type(envelope["content"]) is dict, "invalid envelope")
    value = envelope["content"]
    check(envelope["sha256"] == digest(value), "content checksum mismatch")
    check(schema is None or value.get("schema") == schema, "unsupported content schema")
    return value


def read(path: Path, schema: str | None = None) -> dict:
    check(not path.is_symlink() and path.is_file(), "expected a regular file")
    with path.open("rb") as stream:
        return unseal(loads(stream.read(MAX_BYTES + 1)), schema)


def write(path: Path, value: dict) -> None:
    data = canonical(seal(value))
    check(len(data) < MAX_BYTES, "file exceeds size limit")
    with path.open("xb") as stream:
        stream.write(data + b"\n")
