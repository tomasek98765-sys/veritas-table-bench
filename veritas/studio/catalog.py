"""Frozen, locally replayable development questions. No access to operator controls outside this file."""

from __future__ import annotations

import base64
from functools import lru_cache
import gzip
from io import BytesIO
from pathlib import Path
import zlib

from . import ledger, runner, sessions, variants
from .contracts import LEDGER, TABLE, MAX_BYTES, Invalid, canonical, check, digest, fields, loads, read
from .reference import verified

SCHEMA = "veritas-development-v1"
PART = "veritas-development-block-v1"
RELEASE = "municipalities-invoices-v1"
ASSET = Path(__file__).with_name("web")/"collection.json"
DOMAINS = ("reading", "evidence", "missing-conflict", "calculation", "tools")
PREFIXES = ("read", "cite", "gap", "calc", "act")
SIZE = 1000
BLOCK = 100
# Digest of the logical manifest, independent of gzip library output.
COLLECTION = "864c1a99993f1661c3c226dd07d1186d6a2dbd7dc9fda53b4fb51d51be470ea9"


def case_name(domain, number):
    check(domain in DOMAINS and type(number) is int and 1 <= number <= SIZE, "unknown assignment")
    prefix = PREFIXES[DOMAINS.index(domain)]
    return prefix+"-"+(f"{number:02}" if number <= 6 else f"{number:04}")


def locate(name):
    check(type(name) is str and name.count("-") == 1, "expected an assignment ID")
    prefix, number = name.split("-")
    check(prefix in PREFIXES and number.isascii() and 1 <= len(number) <= 4 and number.isdigit(),
          "unknown case ID")
    domain = DOMAINS[PREFIXES.index(prefix)]
    n = int(number)
    check(name == case_name(domain, n), "use the canonical case ID")
    return domain, n


def logical(asset):
    """Pin each expanded block and the attribution. Do not rely on ordering of mapping keys."""
    fields(asset, "schema release exposure block_size blocks credit")
    check(asset["schema"] == SCHEMA and asset["release"] == RELEASE and asset["exposure"] == "development"
          and asset["block_size"] == BLOCK and type(asset["credit"]) is str and
          type(asset["blocks"]) is list and len(asset["blocks"]) == len(DOMAINS)*SIZE//BLOCK, "unknown catalog")
    hashes = []
    for i, block in enumerate(asset["blocks"]):
        fields(block, "domain start count sha256 gzip64")
        check(block["domain"] == DOMAINS[i*BLOCK//SIZE] and block["start"] == i*BLOCK%SIZE+1
              and block["count"] == BLOCK, "misplaced block")
        hashes.append(block["sha256"])
    return digest(dict(schema=SCHEMA, release=RELEASE, exposure="development", block_size=BLOCK,
                       domains=list(DOMAINS), hashes=hashes, credit=asset["credit"]))


def package():
    data = read(ASSET, SCHEMA)
    check(logical(data) == COLLECTION, "development collection identity changed")
    return data


def decode(block):
    try:
        zipped = base64.b64decode(block["gzip64"], validate=True)
        with gzip.GzipFile(fileobj=BytesIO(zipped)) as f:
            raw = f.read(MAX_BYTES+1)
        obj = loads(raw)
    except (ValueError, KeyError, TypeError, EOFError, OSError, zlib.error) as exc:
        raise Invalid("unreadable development block") from exc
    check(canonical(obj) == raw and digest(obj) == block["sha256"], "development block checksum mismatch")
    fields(obj, "schema items")
    check(obj["schema"] == PART and type(obj["items"]) is list
          and len(obj["items"]) == block["count"] == BLOCK, "missing assignments")
    for number, item in enumerate(obj["items"], block["start"]):
        fields(item, "domain task controls sources")
        check(item["domain"] == block["domain"] and item["task"]["id"] == case_name(item["domain"], number),
              "incorrect development assignment")
    return obj["items"]


@lru_cache(maxsize=1)
def _collection():
    return package()


@lru_cache(maxsize=6)
def _items(index):
    return decode(_collection()["blocks"][index])


def get(name):
    """Always return a fresh copy. A previous edit cannot poison the next comparison."""
    from copy import deepcopy
    domain, number = locate(name)
    index = DOMAINS.index(domain)*SIZE+number-1
    return deepcopy(_items(index//BLOCK)[index%BLOCK])


def assignments(domain=None):
    """Yield the frozen public development order with no hidden cases."""
    for d in DOMAINS if domain is None else (domain,):
        for i in range(1, SIZE+1):
            yield get(case_name(d,i))


def credit():
    return _collection()["credit"]


def answer(item):
    """Compute an operator key. It is never part of a reader's first message."""
    fields(item, "domain task controls sources")
    c, controls = item["task"], item["controls"]
    check(controls == sessions.options(c, **controls), "unrecognized controls")
    if c["rules"] == TABLE:
        key = verified(c)
        check(key["state"] == "ready", "blocked development assignment")
        return {k:key[k] for k in ("status", "value", "unit", "groups")}
    check(c["rules"] == LEDGER, "unknown task")
    selected = variants.reference(c)
    check(selected == ledger.matches(c), "invoice predicates disagree")
    target = selected[0] if len(selected)==1 else controls["clarification"]
    answer = dict(status="paid" if target else ledger.decision(selected), target=target, matches=selected)
    run = runner.run(c, runner.exact, **controls)
    check(run["result"]["status"]=="pass" and run["result"]["expected"]==answer["status"]
          and run["result"]["target"]==target, "reference policy failed")
    return answer
