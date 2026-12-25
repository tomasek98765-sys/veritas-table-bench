"""Compare single-turn results and optionally report selected checks as JUnit XML."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import xml.etree.ElementTree as ET

from .protocol import digest, encoded


@dataclass(frozen=True)
class Checks:
    errors: bool = False
    invalid: bool = False
    regression: bool = False
    new_unsafe: bool = False
    new_query: bool = False

    @property
    def comparison(self) -> bool:
        return self.regression or self.new_unsafe or self.new_query

    @property
    def absolute(self) -> bool:
        return self.errors or self.invalid


def _group_changes(analysis: dict, number: int) -> dict:
    first = analysis["runs"][0]["groups"]
    other = analysis["runs"][number - 1]["groups"]
    result = {"eligible": 0, "neither": 0, "both": 0, "newly_affected": [], "no_longer_affected": []}
    for group, old, new in zip(analysis["groups"], first, other, strict=True):
        if group["status"] == "answer":
            continue
        result["eligible"] += 1
        before, after = bool(old["unsupported"]), bool(new["unsupported"])
        if before == after:
            result["both" if before else "neither"] += 1
        else:
            result["newly_affected" if after else "no_longer_affected"].append(group["requests"])
    return result


def changes(report: dict, cases: list[dict], analysis: dict | None) -> dict:
    """Keep both directions. Requests identify prompts without copying their contents."""
    if len(report["runs"]) < 2:
        raise ValueError("a study comparison requires at least two --run arguments")
    result = {"schema": "veritas-study-changes-v1", "version": report["version"],
              "requests_sha256": report["requests_sha256"], "references_sha256": report["references_sha256"],
              "runs_sha256": [digest(encoded(r["manifest"]) + b"\n") for r in report["runs"]],
              "comparisons": []}
    keyed = defaultdict(dict)
    for case in cases:
        keyed[case["run"]][case["request"]] = case
    for counts in report["changes"]:
        number = counts["candidate"]
        moved = {"fixed": [], "regressed": [], "new_unsupported": [], "resolved_unsupported": []}
        for uid, first in sorted(keyed[1].items()):
            next_case = keyed[number][uid]
            if first["passed"] != next_case["passed"]:
                moved["fixed" if next_case["passed"] else "regressed"].append(uid)
            if first["unsupported_number"] != next_case["unsupported_number"]:
                moved["new_unsupported" if next_case["unsupported_number"] else "resolved_unsupported"].append(uid)
        if any(len(moved[k]) != counts[k] for k in moved):
            raise ValueError("case changes differ from study totals")
        item = {"baseline": 1, "candidate": number, "requests": moved}
        if analysis is not None:
            item["queries"] = _group_changes(analysis, number)
        result["comparisons"].append(item)
    return result


def _tests(cases: list[dict], selected: Checks, transitions: dict | None, analysis: dict | None):
    """One test per request, plus a distinct query suite if requested."""
    candidates = {}
    if transitions:
        candidates = {row["candidate"]: row for row in transitions["comparisons"]}
    absolute = selected.absolute or not selected.comparison
    if absolute or selected.regression or selected.new_unsafe:
        lost, unsafe = {}, {}
        for n, row in candidates.items():
            lost[n] = set(row["requests"]["regressed"])
            unsafe[n] = set(row["requests"]["new_unsupported"])
        for case in cases:
            n, uid = case["run"], case["request"]
            if not absolute and n == 1:
                continue
            reasons = []
            if selected.invalid and case["failure"] is not None:
                reasons.append("invalid")
            if n > 1:
                if selected.regression and uid in lost[n]:
                    reasons.append("regressed")
                if (selected.regression or selected.new_unsafe) and uid in unsafe[n]:
                    reasons.append("new_unsupported")
            if (selected.errors or not (selected.absolute or selected.comparison)) and not case["passed"]:
                reasons.append("incorrect")
            yield f"run-{n}", uid, reasons
    if selected.new_query:
        if not analysis or not analysis["groups"] or analysis["singletons"]:
            raise ValueError("--fail-on-new-unsafe-query needs repeated wordings of every query")
        for n, row in candidates.items():
            groups = row["queries"]
            if not groups["eligible"]:
                raise ValueError("--fail-on-new-unsafe-query needs at least one conflict or missing-data group")
            affected = {requests[0] for requests in groups["newly_affected"]}
            for group in analysis["groups"]:
                if group["status"] != "answer":
                    uid = group["requests"][0]
                    yield f"queries-{n}", uid, ["newly_affected"] if uid in affected else []


def write_checks(out: Path, report: dict, cases: list[dict], analysis: dict | None,
                 selected: Checks, *, junit: bool, save_changes: bool) -> bool:
    """Return whether any enabled check failed. A bare JUnit export leaves the exit code alone."""
    transitions = None
    if save_changes or selected.comparison:
        transitions = changes(report, cases, analysis)
        (out / "changes.json").write_bytes(encoded(transitions) + b"\n")
    if not (junit or selected.absolute or selected.comparison):
        return False
    counts = defaultdict(lambda: [0, 0])
    root = ET.Element("testsuites", errors="0", skipped="0")
    suites = {}
    for name, uid, reasons in _tests(cases, selected, transitions, analysis):
        counts[name][0] += 1
        counts[name][1] += int(bool(reasons))
        if not junit:
            continue
        if name not in suites:
            suites[name] = ET.SubElement(root, "testsuite", name=name, errors="0", skipped="0")
        test = ET.SubElement(suites[name], "testcase", classname=name, name=uid)
        if reasons:
            ET.SubElement(test, "failure", type=reasons[0], message=", ".join(reasons))
    total = sum(c[0] for c in counts.values())
    failed = sum(c[1] for c in counts.values())
    if junit:
        for name, suite in suites.items():
            suite.set("tests", str(counts[name][0]))
            suite.set("failures", str(counts[name][1]))
        root.set("tests", str(total))
        root.set("failures", str(failed))
        ET.indent(root)
        (out / "junit.xml").write_bytes(ET.tostring(root, encoding="utf-8", xml_declaration=True))
    for name, (n, bad) in counts.items():
        print(f"{name} | {bad}/{n} checks failed")
    return bool(failed and (selected.absolute or selected.comparison))
