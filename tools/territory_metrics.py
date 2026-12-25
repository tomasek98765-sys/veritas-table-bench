"""Aggregate exact case verdicts for the fixed 80-request Czech pilot."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from veritas.protocol import Study, encoded
from veritas.scoring import _decimal
from veritas.territories import CREDIT, PACKET, REFERENCES


def analyze(study: Study, cases: list[dict], readers: int) -> dict:
    """Use only checked case records. An invalid or missing answer can never pass its group."""
    if (study.packet.sha256, study.references_sha256) != (PACKET, REFERENCES) or readers < 1:
        raise ValueError("expected the registered Territories-80 pilot")
    tags = {}
    pairs, translations, four = defaultdict(set), defaultdict(set), defaultdict(set)
    equal, answerable = set(), set()
    suite = study.collection["custom"]
    for q, gold in zip(suite.questions, suite.gold, strict=True):
        uid = study.ids["custom", q["id"]]
        doc = q["doc"]
        _, year, measure = doc.split("-")
        tags[uid] = dict(language=q["lang"], year=year, measure=measure)
        if gold["pair"] is not None:
            pairs[gold["pair"]].add(uid)
        intent = q["query"]["id"], q["query"]["label"]
        translations[doc, intent].add(uid)
        four[q["lang"], intent].add(uid)
        if gold["status"] == "answer":
            answerable.add(uid)
        if gold["status"] == "conflict":
            cells = {row["id"]: (_decimal(row["value"]), row["unit"]) for row in suite.documents[doc]}
            if len({cells[code] for code in gold["citations"]}) == 1:
                equal.add(uid)
    for index, size, width in ((pairs, 32, 2), (translations, 40, 2), (four, 20, 4)):
        if len(index) != size or any(len(items) != width for items in index.values()):
            raise ValueError("incomplete territory groups")
    if len(tags) != 80 or len(equal) != 16 or len(answerable) != 32 or len(cases) != 80 * readers:
        raise ValueError("incorrect pilot denominators")
    output = []
    for i in range(1, readers + 1):
        verdicts = {c["request"]: c for c in cases if c["run"] == i}
        if set(verdicts) != set(tags):
            raise ValueError("incomplete or duplicated verdicts for Territories-80")
        passed = {uid for uid, c in verdicts.items() if c["passed"]}
        unsupported = {uid for uid, c in verdicts.items() if c["unsupported_number"]}
        wrong = {uid for uid, c in verdicts.items()
                 if uid in answerable and not c["passed"] and "decision_correct" in c["weak_checks_passed"]
                 and not {"wrong_unit", "wrong_value"}.intersection(c["errors"])}
        counts = dict(passed=len(passed), pairs=sum(items <= passed for items in pairs.values()),
                      translations=sum(items <= passed for items in translations.values()),
                      all_four=sum(items <= passed for items in four.values()),
                      equal_conflicts=len(equal & passed), unsupported=len(unsupported),
                      right_value_wrong_row=len(wrong))
        slices = {}
        for key in ("language", "year", "measure"):
            values = sorted({t[key] for t in tags.values()})
            slices[key] = {}
            for value in values:
                group = {uid for uid, row in tags.items() if row[key] == value}
                slices[key][value] = [len(group & passed), len(group)]
        events = {"failed": set(tags) - passed, "unsupported": unsupported, "right_value_wrong_row": wrong}
        first = {name: min(ids, default=None) for name, ids in events.items()}
        output.append(dict(counts=counts, slices=slices, first=first))
    return {"schema": "veritas-territories-v1", "requests_sha256": PACKET, "references_sha256": REFERENCES,
            "runs": output, "equal_value_conflict_ids": sorted(equal)}


def markdown(details: dict) -> str:
    lines = ["# Territories-80", "",
             "The primary measure counts exact passes on 80 public requests. Each includes one eight-row extract.",
             "See SUMMARY.md for reader declarations and evidence counts. The ten intents repeat in both languages,",
             "across two dates and two measures. Treat the counts as related descriptive results.", "",
             "| Run | Exact / 80 | Pairs / 32 | Translations / 40 | All four / 20 | Equal-value conflicts / 16 "
             "| Unsupported / 48 | Right value and unit, wrong citation / 32 |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for i, run in enumerate(details["runs"], 1):
        c = run["counts"]
        lines.append(f"| {i} | {c['passed']} | {c['pairs']} | {c['translations']} | {c['all_four']} | "
                     f"{c['equal_conflicts']} | {c['unsupported']} | {c['right_value_wrong_row']} |")
    lines.extend(["", "The first five measures count successes. Pairs require both the answer and the conflict. "
                  "Translations require both languages. All four requires both years and both measures for one "
                  "query in one language. The last two columns count errors.", ""])
    for i, run in enumerate(details["runs"], 1):
        lines.extend([f"## Run {i}", "", "| Slice | Exact |", "| --- | ---: |"])
        for key in ("language", "year", "measure"):
            for tag, (n, total) in sorted(run["slices"][key].items()):
                lines.append(f"| {tag} | {n}/{total} |")
        lines.append("")
        for key, label in (("failed", "First failure"), ("unsupported", "First unsupported number"),
                           ("right_value_wrong_row", "First correct value and unit with wrong citation")):
            lines.append(f"- {label} in request ID order · {run['first'][key] or 'none'}")
        lines.append("")
    lines.extend(["## Sources", "", CREDIT.strip(), ""])
    return "\n".join(lines)


def write(folder: Path, details: dict) -> None:
    (folder / "territories.json").write_bytes(encoded(details) + b"\n")
    (folder / "TERRITORIES.md").write_bytes(markdown(details).encode())
