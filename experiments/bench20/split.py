"""Source and question family boundaries for the Studio development collection.

This checks the declared taxonomy and observable readers. Licensing, the identity
of a source and semantic copies still need review by a person.
"""

from __future__ import annotations

from veritas.studio import ledger, tables
from veritas.studio.contracts import LEDGER, TABLE, check, digest, ident
from .cases import DOMAINS

PUBLIC = "development"
MUNICIPAL = "czso-municipalities-series"
INVOICES = "veritas-invoice-simulator"
FAMILIES = frozenset({
    "lookup.id", "lookup.label", "lookup.group", "lookup.all",
    "sum.all", "sum.join", "range.all", "range.join", "mean.all",
    "minimum.all", "minimum.join", "maximum.all", "maximum.join",
    "invoice",
})


def family(task):
    """Translations, row order, proof, omission policy and source IDs cannot create a new family."""
    if task["rules"] == LEDGER:
        ledger.validate(task)
        return "invoice"
    check(task["rules"] == TABLE, "unknown family")
    tables.validate(task)
    q = task["query"]
    return q["op"]+"."+q["selector"]


def require_development(item):
    check(item["domain"] in DOMAINS, "unknown domain")
    name = family(item["task"])
    check(name in FAMILIES and (name == "invoice") == (item["domain"] == "tools"),
          "assignment outside the development families")
    return INVOICES if name == "invoice" else MUNICIPAL


def observable(task):
    """Ignore task names, row order, list order and the order-derived public ID."""
    if task["rules"] == LEDGER:
        ledger.validate(task)
        return digest({"query": task["query"], "rows": sorted(task["rows"], key=lambda r: r["id"])})
    obj = tables.reader(task)
    del obj["id"]
    for field in ("rows", "links"):
        obj[field].sort(key=lambda row: row["id"])
    for field in ("allow", "exclude"):
        if obj[field]:
            obj[field].sort()
    return digest(obj)


class Boundary:
    """Reserve source series and whole query families before generating descendants."""

    def __init__(self):
        self._sources = {k: PUBLIC for k in (MUNICIPAL, INVOICES)}
        self._families = {k: PUBLIC for k in FAMILIES}
        self._bindings = {}
        self._seen = set()
        self._locked = False

    def reserve(self, partition, source, families):
        check(not self._locked, "reserve every partition before checking assignments")
        check(ident(partition) != PUBLIC and ident(source) not in self._sources, "shared source series")
        possible = {op+"."+selector for op in tables.OPS for selector in tables.SELECTORS}
        check(isinstance(families, (tuple, list)) and families and set(families) <= possible
              and len(families) == len(set(families)) and not self._families.keys() & set(families),
              "shared or unknown question family")
        self._sources[source] = partition
        self._families.update({k: partition for k in families})

    def add(self, partition, source, task, *, parent_sha256=None):
        self._locked = True
        check(self._sources.get(source) == ident(partition), "wrong source partition")
        group = family(task)
        check(self._families.get(group) == partition, "wrong family partition")
        if parent_sha256 is not None:
            check(self._bindings.get(parent_sha256) == (partition, source, group), "unbound derivative")
        visible = observable(task)
        check(visible not in self._seen, "duplicate or reordered observation")
        self._seen.add(visible)
        sha = digest(task)
        self._bindings[sha] = partition, source, group
        return sha
