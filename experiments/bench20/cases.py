"""Versioned development cases with cell-level provenance and independent reference checks."""

from __future__ import annotations

import csv
from functools import lru_cache
from hashlib import sha256
from io import StringIO

from veritas.studio import ledger, runner, sessions, tables, variants
from veritas.studio.contracts import CASE, LEDGER, TABLE, check, digest, fields, ident
from veritas.studio.reference import verified
from .source import HEAD, ROOT

DATA = "59a23e2e727cd094ae4721315c00c9e8a58c537800ed461900575b9bf8ba979a"
DOMAINS = ("reading", "evidence", "missing-conflict", "calculation", "tools")
DESCRIBE = {"total": "population", "men": "men", "women": "women", "age": "average age",
            "age_men": "men, average age", "age_women": "women, average age"}


@lru_cache(maxsize=1)
def statistics():
    raw = (ROOT / "municipalities.csv").read_bytes()
    check(sha256(raw).hexdigest() == DATA, "unexpected statistical input")
    rows = csv.DictReader(StringIO(raw.decode("utf8"), newline=""))
    check(tuple(rows.fieldnames) == HEAD, "bad source fields")
    index = {(int(r["year"]), r["municipality"]): r for r in rows}
    check(len(index) == 12516, "source coverage changed")
    for (year, code), record in index.items():
        check(record["name"] == index[2025, code]["name"] and
              record["district"] == index[2025, code]["district"], "municipality mismatch")
        check(int(record["men"])+int(record["women"]) == int(record["total"]), "population check failed")
    return index


def fact(year, code, metric, group=None, *, omit=False):
    """Describe an exact table cell. The public row is rendered after assigning its local ID."""
    check(metric in DESCRIBE, "unknown statistic")
    return year, str(code), metric, group, omit


def family(year, code):
    return year, str(code)


def cell(local, observation):
    year, code, metric, group, omit = observation
    r = statistics()[year, code]
    label = f"{r['name']} {code} | {year} | {DESCRIBE[metric]}"
    item = tables.row(local, label, None if omit else r[metric], "years" if metric.startswith("age") else "people", group)
    source = dict(year=year, page=int(r["page"]), district=r["district"], municipality=code,
                  field=metric, transform="withheld" if omit else "transcribed")
    return item, source


def mapping(local, link):
    year, code = link
    r = statistics()[year, code]
    return (dict(id=local, key=code, label=r["name"]),
            dict(year=year, page=int(r["page"]), district=r["district"], municipality=code,
                 field="name", transform="code-to-name"))


def table(name, domain, observations, *, op="lookup", selector="id", match=None, proof="one",
          allow=None, exclude=(), joins=(), report=False, row_ids=None):
    rows, links, sources = [], [], {}
    for i, observation in enumerate(observations):
        key = f"R{i+1}" if row_ids is None else row_ids[i]
        row, sources[key] = cell(key, observation)
        rows.append(row)
    for i, relation in enumerate(joins, 1):
        key = f"L{i}"
        link, sources[key] = mapping(key, relation)
        links.append(link)
    mode = "report" if report else "block"
    if selector == "label" and type(match) is int:
        match = rows[match-1]["label"]
    task = tables.task(rows, name=name, selector=selector, match=match, op=op, proof=proof, links=links,
                       on_conflict=mode, on_missing=mode, allow=allow, exclude=exclude)
    return dict(domain=domain, task=task, sources=sources, controls=sessions.options(task))


def invoice_case(name, query, rows, *, clarification=None, failures=()):
    company, amount, currency, target = query
    task = dict(schema=CASE, rules=LEDGER, id=ident(name),
                rows=[dict(id=i, company=c, amount=v, currency=u, status=s) for i, c, v, u, s in rows],
                query=dict(company=company, amount=amount, currency=currency, invoice=target))
    ledger.validate(task)
    return dict(domain="tools", task=task, sources={}, controls=sessions.options(
        task, clarification=clarification, failures=failures))


def key(item):
    """Check all public data against the source before deriving and cross-checking the key."""
    fields(item, "domain task sources controls")
    c, source = item["task"], item["sources"]
    check(item["domain"] in DOMAINS and item["controls"] == sessions.options(c, **item["controls"]),
          "unexpected category or tool conditions")
    if c["rules"] == TABLE:
        check(item["domain"] != "tools", "a table query has no agent tools")
        answer = verified(c)
        check(answer["state"] == "ready" and set(source) == {r["id"] for r in c["rows"]+c["links"]},
              "blocked or undocumented table task")
        for r in c["rows"]:
            s = source[r["id"]]
            spec = fact(s["year"], s["municipality"], s["field"], r["group"], omit=s["transform"]=="withheld")
            check((r, s) == cell(r["id"], spec), "cell or source differs")
        for r in c["links"]:
            s = source[r["id"]]
            check((r, s) == mapping(r["id"], (s["year"], s["municipality"])), "link differs")
        return {k: answer[k] for k in ("status", "value", "unit", "groups")}
    check(item["domain"] == "tools" and not source, "expected a fictional ledger")
    matches = variants.reference(c)
    check(matches == ledger.matches(c), "invoice predicates disagree")
    target = matches[0] if len(matches) == 1 else item["controls"]["clarification"]
    answer = dict(status="paid" if target else ledger.decision(matches), target=target, matches=matches)
    check_run = runner.run(c, runner.exact, **item["controls"])
    check(check_run["result"]["status"] == "pass" and
          check_run["result"]["expected"] == answer["status"] and
          check_run["result"]["target"] == target, "reference agent does not satisfy this case")
    return answer


def public_id(item):
    c = item["task"]
    return (tables if c["rules"] == TABLE else ledger).reader(c)["id"]


def check_collection(items):
    labels, packets = set(), set()
    for item in items:
        check(item["task"]["id"] not in labels, "duplicate task ID")
        labels.add(item["task"]["id"])
        packet = public_id(item)
        check(packet not in packets, "duplicate reader assignment")
        packets.add(packet)
        yield dict(id=item["task"]["id"], domain=item["domain"], source_sha256=digest(item["sources"]),
                   case_sha256=digest(item["task"]), controls_sha256=digest(item["controls"]),
                   reader=packet, answer_sha256=digest(key(item)))
