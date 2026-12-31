"""Restore a private Studio workspace. Never take a saved verdict on trust."""
from __future__ import annotations

from copy import deepcopy

from . import ledger, tables
from .contracts import Invalid, canonical, check, fields, ids, loads
from .reference import verified
from .table_variants import validate_variant

TABLE_PROJECT = "veritas-table-project-v1"
MAPPED_PROJECT = "veritas-table-project-v2"
LEDGER_PROJECT = "veritas-ledger-project-v1"


def manual(raw):
    check(type(raw) in (str, bytes), "expected a JSON response")
    data = raw.encode() if type(raw) is str else raw
    check(len(data) <= 65536, "manual answer exceeds 64 KiB")
    try:
        return loads(data)
    except Invalid:
        return {}


def project(case, responses=(), *, mapping=None, parent=None, variant=None, mapping_exclude=()):
    """Store unused mapping bans in the private project only, never on a detached task."""
    check(type(mapping_exclude) in (tuple, list), "expected mapping exclusions")
    item = dict(schema=TABLE_PROJECT, task=case, mapping=case["links"] if mapping is None else mapping,
                records=[dict(response=r, raw=None) for r in responses], parent=parent, variant=variant)
    if mapping_exclude:
        item.update(schema=MAPPED_PROJECT, mapping_exclude=list(mapping_exclude))
    restore(item)
    return deepcopy(item)


def restore(data):
    """Return a fresh case copy and a list of recomputed scores."""
    canonical(data)
    check(type(data) is dict, "malformed workspace")
    if data.get("schema") == LEDGER_PROJECT:
        fields(data, "schema task trace")
        return deepcopy(data["task"]), [ledger.evaluate(data["task"], data["trace"])]
    detached = data.get("schema") == MAPPED_PROJECT
    fields(data, "schema task mapping records parent variant" + (" mapping_exclude" if detached else ""))
    check(data["schema"] == TABLE_PROJECT or detached, "unknown workspace format")
    case, mapping, records = data["task"], data["mapping"], data["records"]
    verified(case)
    check(type(mapping) is list and type(records) is list and len(records) <= 32, "invalid project data")
    if case["links"]:
        check(mapping == case["links"], "unexpected mapping")
    elif mapping:
        tables.validate(dict(case, links=mapping, query=dict(case["query"], selector="join", match="check")))
    if detached:
        excluded = ids(data["mapping_exclude"])
        check(not case["links"] and excluded and set(excluded) <= {r["id"] for r in mapping},
              "expected private exclusions for detached mapping rows only")
    if data["variant"] is not None:
        check(validate_variant(data["parent"], data["variant"]) == case, "unexpected variant")
    else:
        check(data["parent"] is None, "unexpected parent")
    results = []
    for entry in records:
        fields(entry, "response raw")
        r = entry["response"]
        check(len(canonical(r)) <= 69632, "large response")
        results.append(tables.score(case, r))
        if entry["raw"] is not None:
            check(r["origin"] == "manual" and canonical(r["answer"]) == canonical(manual(entry["raw"])),
                  "manual capture does not match the saved response")
    return deepcopy(case), results
