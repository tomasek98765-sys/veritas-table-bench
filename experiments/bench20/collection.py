"""Regenerate all Studio development questions and compare their expanded records to the package."""

from __future__ import annotations

import argparse
import base64
from collections import Counter
import gzip
from io import BytesIO
import json
from pathlib import Path

from veritas.studio import catalog as cat, tables
from veritas.studio.contracts import TABLE, canonical, check, digest, read, write
from . import cases, invoices, observations, pilot, split

SUMMARY = cases.ROOT/"collection-summary.json"
REPORT = "veritas-development-audit-v1"


def generate():
    existing = pilot.cases()
    items = existing + observations.additions(existing) + invoices.additions(existing)
    check(Counter(a["domain"] for a in items) == Counter({d:cat.SIZE for d in cases.DOMAINS}), "coverage")
    return [item for name in cases.DOMAINS for item in items if item["domain"] == name]


def compress(obj):
    stream = BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=stream, compresslevel=9, mtime=0) as writer:
        writer.write(canonical(obj))
    return base64.b64encode(stream.getvalue()).decode("ascii")


def package(items):
    blocks = []
    for i in range(0,len(items),cat.BLOCK):
        part = dict(schema=cat.PART, items=items[i:i+cat.BLOCK])
        block = dict(domain=items[i]["domain"], start=i%cat.SIZE+1, count=cat.BLOCK,
                     sha256=digest(part), gzip64=compress(part))
        check(cat.decode(block)==part["items"], "incomplete packed block")
        blocks.append(block)
    credit = (cases.ROOT/"CREDIT.txt").read_text(encoding="utf-8")
    return dict(schema=cat.SCHEMA,release=cat.RELEASE,exposure="development",
                block_size=cat.BLOCK,blocks=blocks,credit=credit)


def audit(items, asset):
    """Prove disjoint provenance, unique searches, independent answers and full package equality."""
    pilot.audit()
    boundaries = split.Boundary()
    towns, searches, readers = set(), set(), set()
    outcomes = {d:Counter() for d in cases.DOMAINS}
    labels = Counter()
    indicators = Counter()
    proofs = []
    check(cat.DOMAINS == cases.DOMAINS and len(items) == 5000, "coverage")
    check(asset["credit"] == (cases.ROOT/"CREDIT.txt").read_text(encoding="utf8"), "missing credit")
    for start,block in enumerate(asset["blocks"]):
        check(cat.decode(block) == items[start*cat.BLOCK:(start+1)*cat.BLOCK], "changed sealed collection")
    for j,item in enumerate(items):
        c, domain = item["task"], item["domain"]
        check(domain==cat.DOMAINS[j//cat.SIZE] and c["id"]==cat.case_name(domain,j%cat.SIZE+1), "order")
        boundaries.add(split.PUBLIC, split.require_development(item), c)
        code = cases.public_id(item)
        check(code not in readers, "reader repeated")
        readers.add(code)
        outcome = cases.key(item)
        check(outcome == cat.answer(item), "operator answer mismatch")
        proofs.append(digest(outcome))
        outcomes[domain][outcome["status"]] += 1
        labels[split.family(c)] += 1
        if c["rules"] == TABLE:
            ids = {x["municipality"] for x in item["sources"].values()}
            check(ids and not ids & towns, "a municipality occurs in two tasks")
            towns.update(ids)
            indicators["located_rows"] += len(c["rows"])+len(c["links"])
            indicators["withheld_cells"] += sum(r["value"] is None for r in c["rows"])
            indicators["multiple_valid_proofs"] += int(len(outcome["groups"])>1)
            check(len(outcome["groups"]) > 0, "missing proof set")
            if domain=="evidence":
                values = Counter((tables.units(r["value"]),r["unit"]) for r in c["rows"])
                check(values[tables.units(outcome["value"]),outcome["unit"]] >= 2,
                      "expected a real collision")
            if domain=="calculation" and c["query"]["op"]=="sum":
                # Follow the selected proof through a possible join. Do not rely on row position.
                locs = [item["sources"][name] for name in outcome["groups"][0]]
                source_keys = {(loc["year"],loc["municipality"]) for loc in locs}
                check(len(source_keys) == 1 and
                      {loc["field"] for loc in locs} - {"name"} == {"men", "women"},
                      "sum selected a different set of observations")
                check(outcome["value"] == cases.statistics()[source_keys.pop()]["total"],
                      "sum differs from published total")
                indicators["published_sum_checks"] += 1
            if c["links"]:
                indicators["joins"] += 1
                check(all(any(x["id"] in g for x in c["links"]) for g in outcome["groups"]), "missing mapping")
        else:
            profile = invoices.profile(c)
            check(profile not in searches and profile == invoices.observed_profile(c),
                  "same search conditions or inconsistent simulator")
            searches.add(profile)
            indicators["clarification_supplied"] += int(item["controls"]["clarification"] is not None)
            indicators["simulated_failures"] += int(bool(item["controls"]["failures"]))
            indicators["explicit_invoice"] += int(c["query"]["invoice"] is not None)
    return dict(schema=REPORT, development_sha256=cat.logical(asset), key_list_sha256=digest(proofs),
                exposure="development", source_data_sha256=cases.DATA, assignments=len(items),
                included_pilot=30, included_variants=0, unique_readers=len(readers), municipalities=len(towns),
                unique_search_profiles=len(searches), observed_subset_searches=len(searches)*invoices.PROBES,
                by_domain={k:dict(v) for k,v in outcomes.items()}, query_families=dict(labels),
                indicators=dict(indicators))


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--export", type=Path, help="build a new, empty output directory")
    args = parser.parse_args()
    items = generate()
    if args.export:
        expanded = package(items)
        report = audit(items,expanded)
        args.export.mkdir()
        write(args.export/"collection.json", expanded)
        write(args.export/SUMMARY.name, report)
    else:
        report = audit(items,cat.package())
        check(read(SUMMARY,REPORT)==report, "collection report changed")
    print(json.dumps(report,indent=2,sort_keys=True))


if __name__ == "__main__":
    main()
