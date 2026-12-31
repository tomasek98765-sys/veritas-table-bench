"""Build development questions around non-overlapping official observations.

A municipality belongs to at most one assignment, including decoys, links, both
years and the pilot. Questions refer to the displayed observations only.
"""

from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
from itertools import combinations

from veritas.studio.contracts import check
from .cases import DESCRIBE, DOMAINS, fact, family, statistics, table

READ, EVIDENCE, GAP, CALC, _ = DOMAINS
PREFIX = {READ:"read", EVIDENCE:"cite", GAP:"gap", CALC:"calc"}
METRICS = tuple(DESCRIBE)


def _rank(*keys):
    value = "/".join(str(k) for k in keys)
    return sha256(("Studio-municipalities-v1/" + value).encode()).digest()


def _year(i):
    return 2024 + _rank("year", i)[0] % 2


def _other_year(year):
    return 2024 if year == 2025 else 2025


def _variant(i, choices):
    return choices[_rank("metric", i)[0] % len(choices)]


def _make(domain, number, observations, *, selector="id", target=0, permitted=None, banned=(),
          mappings=(), op="lookup", proof="one"):
    """Turn source coordinates into local IDs only after arranging the rows."""
    name = f"{PREFIX[domain]}-{number:04}"
    order = sorted(range(len(observations)), key=lambda r:_rank("row", name, r))
    refs = {r: f"R{i}" for i, r in enumerate(order, 1)}
    if selector == "id":
        target = refs[target]
    elif selector == "label":
        target = order.index(target)+1
    elif selector == "all":
        target = None
    allow = None if permitted is None else sorted(refs[i] for i in permitted)
    links = sorted(mappings, key=lambda a:_rank("link", name, *a))
    return table(name, domain, [observations[i] for i in order], op=op, selector=selector, match=target,
                 proof=proof, allow=allow, exclude=sorted(refs[i] for i in banned), joins=links,
                 report=domain==GAP)


class Pool:
    def __init__(self, existing):
        self.data = statistics()
        skip = {r["municipality"] for item in existing for r in item["sources"].values()}
        self.order = sorted((c for y,c in self.data if y==2025 and c not in skip), key=lambda c:_rank("town",c))
        self.remaining = set(self.order)

    def use(self, *codes):
        check(len(codes)==len(set(codes)) and set(codes)<=self.remaining, "source already assigned")
        self.remaining.difference_update(codes)
        return codes

    def choose(self, wanted, match):
        chosen = []
        for c in self.order:
            if c in self.remaining and match(c):
                self.use(c)
                chosen.append(c)
                if len(chosen)==wanted:
                    break
        check(len(chosen)==wanted, "source conditions cannot meet quota")
        return chosen

    def pairs(self, wanted, kind):
        """One pair per shared name or total, with an explicit cross-district check."""
        groups = defaultdict(list)
        for c in self.order:
            if c in self.remaining:
                groups[self.data[2025,c][kind]].append(c)
        selected = []
        for group in groups.values():
            for a,b in combinations(group,2):
                x,y = self.data[2025,a],self.data[2025,b]
                if x["district"] != y["district"] and x["name"] != y["name"] and kind=="total":
                    selected.append(self.use(a,b))
                    break
                if x["district"] != y["district"] and x["total"] != y["total"] and kind=="name":
                    selected.append(self.use(a,b))
                    break
            if len(selected)==wanted:
                break
        check(len(selected)==wanted, "insufficient disjoint statistical pairs")
        return selected


def _reading(index, c, other):
    year = _year(index)
    alt = _other_year(year)
    group = index % 6
    m = _variant(index, METRICS)
    if group == 0:
        rows = [fact(y, code, m) for y in (year,alt) for code in (c,other)]
        return _make(READ, index, rows, selector="label")
    if group == 1:
        target = _variant(index, ("men","women","total"))
        rows = [fact(year, code, target, code) for code in (c,other)]
        return _make(READ, index, rows, selector="group", target=c)
    if group == 2:
        rows = [fact(year,c,k) for k in METRICS[3:]] + [fact(alt,c,"age")]
        return _make(READ,index,rows,selector="label",target=index//6 % 3)
    if group == 3:
        rows = [fact(y,c,m,str(y)) for y in (2024,2025)]
        return _make(READ,index,rows,selector="group",target=str(year))
    if group == 4:
        rows = [fact(year,c,k) for k in METRICS]
        return _make(READ,index,rows,target=index//6 % len(METRICS))
    rows = [fact(year,c,k,k) for k in METRICS[:3]]
    target = _variant(index, METRICS[:3])
    return _make(READ,index,rows,selector="group",target=target)


def _evidence(index, a, b=None, *, column=None):
    if b is not None:
        pair = [fact(2025,x,"total","pair") for x in (a,b)]
        third = fact(2025,a,"men","check")
    elif column:
        pair = [fact(y,a,column,"pair") for y in (2024,2025)]
        third = fact(2025,a,"age" if column!="age" else "total","check")
    else:
        pair = [fact(2025,a,k,"pair") for k in ("men","women")]
        third = fact(2025,a,"total","check")
    rows = [*pair,third]
    mode = index % 5
    if mode == 0:
        return _make(EVIDENCE,index,rows,selector="group",target="pair",banned=[1])
    if mode == 1:
        return _make(EVIDENCE,index,rows,selector="label",target=1,permitted=[1,2])
    if mode == 2:
        return _make(EVIDENCE,index,rows,selector="group",target="pair")
    if mode == 3:
        return _make(EVIDENCE,index,rows,selector="group",target="pair",proof="all")
    return _make(EVIDENCE,index,rows,target=0,banned=[1])


def _gaps(index, c):
    y = _year(index)
    column = _variant(index, METRICS)
    if index <= 506:
        rows = [fact(2024,c,"total","pair"),fact(2025,c,"total","pair"),fact(y,c,"women","other")]
        return _make(GAP,index,rows,selector="group",target="pair",proof="one" if index%2 else "all")
    if index <= 706:
        rows = [fact(y,c,column,omit=True),fact(_other_year(y),c,column),fact(y,c,"men" if column!="men" else "women")]
        return _make(GAP,index,rows,selector="label" if index%2 else "id")
    if index <= 950:
        op = ("sum", "range", "minimum", "maximum")[index%4]
        if op == "sum":
            pair = [fact(y,c,"men",omit=True),fact(y,c,"women")]
        else:
            pair = [fact(y,c,column),fact(_other_year(y),c,column,omit=True)]
        return _make(GAP,index,pair,selector="all",op=op,proof="all")
    rows = [fact(2024,c,column,"2024"),fact(2025,c,column,"2025")]
    return _make(GAP,index,rows,selector="group",target="2023")


def _calculation(index, c, others):
    y = _year(index)
    op = index % 7
    if op == 0:
        rows = [fact(y,c,k) for k in ("men","women")]
        return _make(CALC,index,rows,selector="all",op="sum",proof="all")
    if op == 1:
        metric = _variant(index,METRICS)
        rows = [fact(t,c,metric) for t in (2024,2025)]
        return _make(CALC,index,rows,selector="all",op="range",proof="all")
    if op == 2:
        metric = _variant(index,METRICS[:3])
        rows = [fact(y,k,metric) for k in [c,*others]]
        return _make(CALC,index,rows,selector="all",op="mean",proof="all")
    if op == 3:
        metric = _variant(index,METRICS)
        rows = [fact(y,k,metric) for k in [c,*others]]
        return _make(CALC,index,rows,selector="all",op="minimum" if index%2 else "maximum")
    b, = others
    names = statistics()
    check(names[y,c]["name"] != names[y,b]["name"], "ambiguous join")
    links = [family(y,code) for code in (c,b)]
    if op == 5:
        metric = _variant(index, METRICS)
        rows = [fact(t,k,metric,k) for k in (c,b) for t in (2024,2025)]
        operation = "minimum" if index%2 else "maximum"
        proof = "one"
    else:
        rows = [fact(y,k,m,k) for k in (c,b) for m in ("men","women")]
        operation, proof = ("sum" if op==4 else "range"), "all"
    return _make(CALC,index,rows,selector="join",target=names[y,c]["name"],mappings=links,
                 op=operation,proof=proof)


def additions(existing):
    pool = Pool(existing)
    data = pool.data
    homonyms = pool.pairs(320,"name")
    equal_sexes = pool.choose(96, lambda c:data[2025,c]["men"]==data[2025,c]["women"])

    def stable(c):
        return [v for v in METRICS if data[2025,c][v]==data[2024,c][v]]

    editions = pool.choose(578,stable)
    towns = pool.pairs(320,"total")
    changed = pool.choose(300,lambda c:data[2025,c]["total"]!=data[2024,c]["total"])
    available = iter(c for c in pool.order if c in pool.remaining)

    def take():
        return pool.use(next(available))[0]

    reading, evidence, gaps, calc = [], [], [], []
    for i,(a,b) in enumerate(homonyms[:120],7):
        facts = [fact(2025,a,"total"),fact(2025,b,"total"),fact(2024,a,"total")]
        reading.append(_make(READ,i,facts,selector="label",target=i%2))
    for i in range(127,1001):
        reading.append(_reading(i,take(),take() if i%6 in (0,1) else None))
    for a in equal_sexes:
        evidence.append(_evidence(7+len(evidence),a))
    for a in editions:
        evidence.append(_evidence(7+len(evidence),a,column=_variant(a,stable(a))))
    for a,b in towns:
        evidence.append(_evidence(7+len(evidence),a,b))
    for i,(a,b) in enumerate(homonyms[120:],7):
        rows = [fact(2025,k,"total") for k in (a,b)]
        gaps.append(_make(GAP,i,rows,selector="all"))
    for i in range(207,1001):
        gaps.append(_gaps(i,changed[i-207] if i<=506 else take()))
    for i in range(7,1001):
        extra = (0,0,2,1,1,1,1)[i%7]
        calc.append(_calculation(i,take(),[take() for _ in range(extra)]))
    check(all(len(x)==994 for x in (reading,evidence,gaps,calc)), "development expansion incomplete")
    return reading+evidence+gaps+calc
