"""Build the developer exercise and the two public local-reader reports from different sources."""

from __future__ import annotations

import json

from experiments.values import verify
from veritas.protocol import read_file
from . import collection, value_inspect, value_probe
from .audit_citations import require


def payload(folder):
    raw = read_file(folder / "Inspect.html")
    prefix = b'<script type="application/json" id="payload">'
    require(raw.count(prefix) == 1, "missing inspection data")
    data = json.loads(raw.split(prefix)[1].split(b"</script>")[0])
    require(value_inspect.render(data, "en") == raw, "different inspection source")
    return data


def append(files, tmp):
    work = tmp / "values"
    receipt = verify.reproduce(work)
    audit = work / "report"
    practice = tmp / "practice"
    fixture = value_probe.demo(practice, inspect_language="en", fixture_date="2026-12-26")
    require([r["strict_passed"] for r in fixture["readers"]] == [96,80] and
            fixture["readers"][1]["all"]["follows_excluded"] == 8,
            "the demonstration does not reproduce the controlled defect")
    measured, rules = payload(audit), payload(practice / "report")
    require(measured["practice"] is False and rules["practice"] is True and
            measured["requests_sha256"] == rules["requests_sha256"] and
            measured["questions"] == rules["questions"], "the controls and the local models need identical inputs")
    require(sum(c["would_pass"] for c in receipt["counts"].values()) == 60 and
            all(c["answer"] == 32 and c["unknown"] == 0 and c["unsupported"] == 32
                for c in receipt["counts"].values()), "different measured example")
    collection.put(files, "values", {"audit.json": read_file(work / "audit.json"),
                                      "observations.json": read_file(audit / "observations.json"),
                                      "value-check.json": read_file(audit / "value-check.json"),
                                      "exercise.json": read_file(practice / "report/value-check.json")})
    for name, dataset in (("Values-96",measured), ("Practice",rules)):
        for lang, suffix in (("en",""),("cs",".cs")):
            key = "explore/" + name + suffix + ".html"
            require(key not in files, "repeated inspection file")
            files[key] = value_inspect.render(dataset,lang)
