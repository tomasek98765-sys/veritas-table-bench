"""Apply a small, auditable CI policy to a complete local run. No model or network."""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

from veritas.cli import _new_output
from veritas.data import parse_jsonl
from veritas.protocol import encoded, object_from, read_file
from . import decision, guided, indicators, results, trial
from .engine import MAX_OUTPUT, MAX_SAVE


def _count(s: str) -> int:
    if not re.fullmatch(r"[0-9]{1,9}", s):
        raise argparse.ArgumentTypeError("expected a nonnegative integer")
    return int(s)


def _percent(s: str) -> int:
    n = _count(s)
    if n > 100:
        raise argparse.ArgumentTypeError("use a percentage from 0 to 100")
    return n


def options(sub) -> None:
    gate = sub.add_parser("gate", help="recheck a complete test or workspace against CI limits",
                          description=__doc__, allow_abbrev=False)
    gate.add_argument("session", type=Path, help="private test JSON or workspace.json")
    gate.add_argument("--answers", type=Path, nargs="+", help="one or two JSONL files for a blank workspace")
    gate.add_argument("--requests-sha256", help="expected request digest from a trusted source")
    gate.add_argument("--min-exact", type=_percent, default=100, metavar="PERCENT",
                      help="minimum exact percentage for the last reader, without rounding (default 100)")
    gate.add_argument("--max-invalid", type=_count, default=0, help="maximum invalid replies (default 0)")
    gate.add_argument("--max-unsupported", type=_count, help="maximum numeric answers on conflict or unknown")
    gate.add_argument("--max-new-unsupported", type=_count,
                      help="maximum newly unsupported numbers, including changes between two failures")
    gate.add_argument("--max-visible-unsupported", type=_count,
                      help="also count otherwise valid unsupported numbers with a wrong reply ID")
    gate.add_argument("--max-new-visible-unsupported", type=_count,
                      help="maximum visible unsupported numbers absent from the first reader")
    gate.add_argument("--min-selectors", type=_count,
                      help="minimum distinct questions, collapsing translations and repeated views")
    gate.add_argument("--max-regressions", type=_count, help="maximum passes lost from the first to the last reader")
    gate.add_argument("--max-citation-errors", type=_count, help="maximum replies with missing or bad evidence")
    gate.add_argument("--max-wrong-evidence", type=_count, help="maximum right values and units with wrong citations")
    gate.add_argument("--max-order-flips", type=_count, help="maximum pass changes on row reversal")
    gate.add_argument("--max-wording-flips", type=_count, help="maximum pass changes after rewording")
    gate.add_argument("--out", type=Path, help="new directory for aggregate gate.json and junit.xml")


def recheck(data: bytes, external: list[str] | None = None) -> tuple[str, dict]:
    """Accept only original inputs. Do not mix a completed submission with new files."""
    if len(data) > MAX_SAVE:
        raise ValueError("session too large")
    schema = object_from(data.decode(), "session").get("schema")
    if schema in (guided.SCHEMA, guided.V2, trial.SCHEMA):
        if external is not None:
            raise ValueError("guided test already contains the replies")
        if schema == trial.SCHEMA:
            return "trial", trial.evaluate(data)[1]
        return "guided", guided.evaluate(data)[1]
    project, sources = results.restore(data)
    if external is not None:
        if sources or not 1 <= len(external) <= 2:
            raise ValueError("external replies require a blank workspace and one or two files")
        sources = [{"answers": text} for text in external]
    if not sources:
        raise ValueError("no recorded answers")
    kind = "practice" if sources == results.practice() else "workspace"
    return kind, results.report(project, sources)


def _visible(data, kind, report, external):
    """Use only previously validated captures. Match the routing ID, never the ID in the reply."""
    obj = object_from(data.decode(), "session")
    cases = report["cases"]
    visible = []
    for i, run in enumerate(report["runs"]):
        if kind in ("trial", "guided"):
            replies = obj["runs"][i]["replies"]
        elif run["kind"] == "raw":
            text = external[i] if external else obj["sources"][i]["answers"]
            lines = re.split(r"\r\n?|\n", text.removeprefix("\ufeff"), maxsplit=len(cases) + 1)
            by_id = {r["id"]: r for r in parse_jsonl(lines[:len(cases)], "answers")}
            replies = [by_id[c["id"]] for c in cases]
        else:
            # Validated predictions and deterministic controls have no raw reply or wrong-ID failure.
            replies = [{}] * len(cases)
        visible.append({c["id"] for c, reply in zip(cases, replies, strict=True)
                        if decision.observe(c, run["items"][c["id"]], reply).visible})
    return visible


def assess(data: bytes, *, external: list[str] | None = None, expected: str | None = None,
           min_exact: int = 100, max_invalid: int = 0, max_unsupported: int | None = None,
           max_regressions: int | None = None, max_order_flips: int | None = None,
           max_wording_flips: int | None = None, max_citation_errors: int | None = None,
           max_wrong_evidence: int | None = None, max_new_unsupported: int | None = None,
           max_visible_unsupported: int | None = None, max_new_visible_unsupported: int | None = None,
           min_selectors: int | None = None) -> dict:
    kind, report = recheck(data, external)
    packet = report["project"]["requests_sha256"]
    if expected is not None and (kind == "practice" or packet != expected):
        raise ValueError("expected recorded answers for the pinned requests")
    runs = report["runs"]
    limits = (max_unsupported, max_regressions, max_order_flips, max_wording_flips,
              max_citation_errors, max_wrong_evidence, max_new_unsupported, max_visible_unsupported,
              max_new_visible_unsupported, min_selectors)
    paired = (max_regressions, max_new_unsupported, max_new_visible_unsupported)
    if ((len(runs) < 2 and any(v is not None for v in paired))
            or type(min_exact) is not int or not 0 <= min_exact <= 100
            or type(max_invalid) is not int or max_invalid < 0
            or any(v is not None and (type(v) is not int or v < 0) for v in limits)):
        raise ValueError("invalid limits or missing baseline")
    # Keep the actual counts in all outputs. A rounded 66.7% must not pass a 67% floor.
    candidate = runs[-1]["summary"]
    total, passed = candidate["total"], candidate["passed"]
    checks = [
        dict(metric="exact_percent", count=passed, total=total, minimum=min_exact,
             ok=passed * 100 >= min_exact * total),
        dict(metric="invalid", count=candidate["invalid"], maximum=max_invalid,
             ok=candidate["invalid"] <= max_invalid),
    ]
    if min_selectors is not None:
        n = len({c.get("selector", c["group"]) for c in report["cases"]})
        checks.append(dict(metric="selectors", count=n, minimum=min_selectors, ok=n >= min_selectors))
    if max_visible_unsupported is not None or max_new_visible_unsupported is not None:
        visible = _visible(data, kind, report, external)
        for key, limit, n in (
            ("visible_unsupported", max_visible_unsupported, len(visible[-1])),
            ("new_visible_unsupported", max_new_visible_unsupported, len(visible[-1] - visible[0])),
        ):
            if limit is not None:
                checks.append(dict(metric=key, count=n, maximum=limit, ok=n <= limit))
    if max_unsupported is not None:
        n = candidate["unsafe_answers"]
        checks.append(dict(metric="unsupported", count=n, maximum=max_unsupported, ok=n <= max_unsupported))
    if max_citation_errors is not None or max_wrong_evidence is not None:
        score = indicators.measures(runs[-1])
        for key, name, limit in (("citationsOff", "citation_errors", max_citation_errors),
                                 ("rightNumber", "wrong_evidence", max_wrong_evidence)):
            if limit is not None:
                n = score[key][0]
                checks.append(dict(metric=name, count=n, maximum=limit, ok=n <= limit))
    stability = runs[-1].get("stability")
    for axis, limit in (("order", max_order_flips), ("wording", max_wording_flips)):
        if limit is None:
            continue
        if not stability:
            raise ValueError("expected a stability test")
        n = stability[axis]["gains"] + stability[axis]["losses"]
        checks.append(dict(metric=axis + "_flips", count=n, maximum=limit, ok=n <= limit))
    changes = None
    if len(runs) >= 2:
        a, b = runs[0]["items"], runs[-1]["items"]
        if a.keys() != b.keys():
            raise ValueError("mismatched requests")
        lost = sum(a[k]["passed"] and not b[k]["passed"] for k in a)
        gained = sum(b[k]["passed"] and not a[k]["passed"] for k in a)
        changes = dict(regressions=lost, improvements=gained)
        if max_new_unsupported is not None:
            def unsafe(items, uid):
                return (items[uid]["prediction"] or {}).get("status") == "answer"

            count = sum(unsafe(b, c["id"]) and not unsafe(a, c["id"])
                        for c in report["cases"] if c["gold"]["status"] != "answer")
            checks.append(dict(metric="new_unsupported", count=count, maximum=max_new_unsupported,
                               ok=count <= max_new_unsupported))
        if max_regressions is not None:
            checks.append(dict(metric="regressions", count=lost, maximum=max_regressions, ok=lost <= max_regressions))
    return dict(schema="veritas-gate-v1", source=kind, requests_sha256=packet,
                candidate="ABCDE"[len(runs) - 1], runs=[dict(kind=r["kind"], counts=r["summary"]) for r in runs],
                changes=changes, checks=checks, passed=all(c["ok"] for c in checks))


def junit(result: dict) -> bytes:
    checks = result["checks"]
    root = ET.Element("testsuite", name="Veritas " + result["source"], tests=str(len(checks)),
                      failures=str(sum(not c["ok"] for c in checks)), errors="0", skipped="0")
    for check in checks:
        node = ET.SubElement(root, "testcase", classname="veritas.gate", name=check["metric"])
        if not check["ok"]:
            message = (f'{check["count"]}/{check["total"]} below {check["minimum"]}%'
                       if "total" in check else f'{check["count"]} below {check["minimum"]}'
                       if "minimum" in check else f'{check["count"]} exceeds {check["maximum"]}')
            ET.SubElement(node, "failure", message=message, type="threshold")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


def main(args) -> int:
    try:
        extra = None
        if args.answers:
            if len(args.answers) > 2:
                raise ValueError("too many answer files")
            extra = [read_file(p, MAX_OUTPUT).decode() for p in args.answers]
        result = assess(read_file(args.session, MAX_SAVE), external=extra, expected=args.requests_sha256,
                        min_exact=args.min_exact, max_invalid=args.max_invalid,
                        max_unsupported=args.max_unsupported, max_regressions=args.max_regressions,
                        max_new_unsupported=args.max_new_unsupported, min_selectors=args.min_selectors,
                        max_visible_unsupported=args.max_visible_unsupported,
                        max_new_visible_unsupported=args.max_new_visible_unsupported,
                        max_order_flips=args.max_order_flips, max_wording_flips=args.max_wording_flips,
                        max_citation_errors=args.max_citation_errors, max_wrong_evidence=args.max_wrong_evidence)
        if args.out:
            with _new_output(args.out) as folder:
                (folder / "gate.json").write_bytes(encoded(result) + b"\n")
                (folder / "junit.xml").write_bytes(junit(result))
    except (ValueError, OSError, RecursionError, OverflowError):
        # Even syntax errors in private inputs can reveal table values. Keep CI logs generic.
        print("Veritas | Check the complete input, request digest, limits and unused output path.", file=sys.stderr)
        return 2
    print(encoded(result).decode("ascii"))
    return 0 if result["passed"] else 1
