"""Export Veritas verdicts to JUnit XML without embedding benchmark data."""

import xml.etree.ElementTree as ET
from pathlib import Path


def write_junit(path: Path, payload: dict, *, regression: bool = False,
                new_unsafe: bool = False, errors: bool = False, anonymous: bool = False,
                languages: dict | None = None, new_language_only: bool = False) -> None:
    """Report all failures unless only comparison gates are active."""
    compare = (regression or new_unsafe) and not errors
    runs = payload["runs"][1:] if compare else payload["runs"]
    if languages is not None and not (compare or errors):
        runs = []
    root = ET.Element("testsuites", errors="0", skipped="0")
    total = failed = 0
    for index, run in enumerate(runs):
        # build_report lists changes in candidate order, all against run zero.
        criteria = {}
        if compare:
            change = payload["changes"][index]
            criteria["new_unsafe"] = set(change["new_unsafe"])
            if regression:
                criteria["regressed"] = set(change["regressed"])

        name, items = run["name"], run["items"]
        if anonymous:
            name = f"run-{index + (2 if compare else 1)}"
        suite = ET.SubElement(root, "testsuite", name=name, tests=str(len(items)),
                              errors="0", skipped="0")
        failures = 0
        for number, (uid, item) in enumerate(items.items(), 1):
            case_name = f"case-{number:05d}" if anonymous else uid
            case = ET.SubElement(suite, "testcase", classname=name, name=case_name)
            reasons = [code for code, ids in criteria.items() if uid in ids]
            if reasons or (not compare and not item["passed"]):
                codes = reasons + item["errors"]
                ET.SubElement(case, "failure", type=codes[0], message=", ".join(codes))
                failures += 1
        suite.set("failures", str(failures))
        total += len(items)
        failed += failures

    if languages is not None:
        for index, run in enumerate(languages["runs"], 1):
            if new_language_only and index == 1:
                continue
            if new_language_only:
                transitions = languages["changes"][index - 2]["transitions"]
                new_ids = {p["cs"] for p in transitions if p["after"]}
            name = f"run-{index}" if anonymous else run["name"]
            label = f"CS/EN · {name}"
            suite = ET.SubElement(root, "testsuite", name=label, tests=str(len(run["pairs"])),
                                  errors="0", skipped="0")
            failures = 0
            for number, pair in enumerate(run["pairs"], 1):
                title = f"pair-{number:05d}" if anonymous else f"{pair['cs']} / {pair['en']}"
                case = ET.SubElement(suite, "testcase", classname=label, name=title)
                if pair["differences"] and (not new_language_only or pair["cs"] in new_ids):
                    code = "new_language_difference" if new_language_only else "language_difference"
                    ET.SubElement(case, "failure", type=code, message=", ".join(pair["differences"]))
                    failures += 1
            suite.set("failures", str(failures))
            total += len(run["pairs"])
            failed += failures

    root.set("tests", str(total))
    root.set("failures", str(failed))
    ET.indent(root)
    path.write_bytes(ET.tostring(root, encoding="utf-8", xml_declaration=True))
