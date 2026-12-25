"""Measure how many agreements fail the exact reference check. Run after tools.agreement."""

from __future__ import annotations

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas.cli import _new_output
from veritas.data import load_suite
from veritas.packets import _inventory
from veritas.protocol import Study, digest, encoded, read_file
from veritas.scoring import _decimal
from veritas.study_metrics import score
from veritas.submission import Submission, parse_reply

from . import agreement, review_run

NUMERIC_ERRORS = ("expected_conflict", "expected_unknown", "wrong_measurement", "wrong_row")
LABELS = ("Decision and value", "Same citations", "Row check", "Numeric row", "One ID")


def compare(study, runs, saved=None):
    """Recreate all decisions and, if supplied, require an identical first pass."""
    if len(runs) != 2:
        raise ValueError("agreement requires exactly two submissions in screen order")
    summary, decisions = agreement.screen(study.packet, *runs)
    data = agreement.materialize(summary, decisions)
    if saved is not None:
        _inventory(saved, set(data))
        for name, content in data.items():
            if read_file(saved / name) != content:
                raise ValueError(f"{name} differs from the original screen. Check input files and run order.")
    return summary, decisions, digest(data["screen.json"])


def _error(expected, record):
    if expected["status"] != "answer":
        return "expected_" + expected["status"]
    given, _ = parse_reply(record)
    if (_decimal(expected["value"]) != _decimal(given["value"])
            or expected["unit"].strip() != given["unit"].strip()):
        return "wrong_measurement"
    if set(expected["citations"]) == set(given["citations"]):
        raise ValueError("a failed numeric agreement appears correct")
    return "wrong_row"


def _counts(rows):
    both = sum(all(row["passed"]) for row in rows)
    stats = {"total": len(rows), "both_correct": both, "rules": {}}
    for key in agreement.RULES:
        kept = [row for row in rows if row[key]]
        passed = sum(all(row["passed"]) for row in kept)
        missed = sum(not any(row["passed"]) for row in kept)
        mixed = len(kept) - passed - missed
        if key != "decision_value" and mixed:
            raise ValueError("identical normalized decisions and citations must have equal verdicts")
        stats["rules"][key] = {
            "retained": len(kept), "both_correct": passed, "one_correct": mixed,
            "both_wrong": missed, "review": len(rows) - len(kept), "both_correct_review": both - passed,
        }
        if key in ("numeric_row", "one_id"):
            errors = {name: sum(row["numeric_error"] == name for row in kept) for name in NUMERIC_ERRORS}
            if sum(errors.values()) != missed:
                raise ValueError("numeric errors do not partition the failed agreements")
            stats["rules"][key]["errors"] = errors
    return stats


def analyze(study, runs, cases, screened):
    summary, decisions, pin = screened
    references = {study.ids[slug, ref["id"]]: ref
                  for slug, suite in study.collection.items() for ref in suite.gold}
    verdicts = {(c["run"], c["request"]): c for c in cases}
    if (len(verdicts) != len(cases) or len(verdicts) != len(references) * 2
            or set(verdicts) != {(n, uid) for uid in references for n in (1, 2)}
            or [row["request"] for row in decisions] != sorted(references)):
        raise ValueError("not a one-to-one pairing of screened requests and both complete scores")
    rows = []
    for decision in decisions:
        uid = decision["request"]
        expected = references[uid]
        pair = [verdicts[n, uid] for n in (1, 2)]
        if any(c["lang"] != decision["lang"] or c["case"] != expected["id"]
               or type(c["passed"]) is not bool for c in pair):
            raise ValueError("different request metadata in the exact score")
        passed = [c["passed"] for c in pair]
        error = None
        if decision["numeric_row"] and not any(passed):
            error = _error(expected, runs[0].responses[uid])
        rows.append(dict(decision, expected=expected["status"], passed=passed, numeric_error=error))
    report = {
        "schema": "veritas-agreement-review-v1", "screen": summary, "screen_sha256": pin,
        "references_sha256": study.references_sha256, "counts": _counts(rows),
        "by_language": {lang: _counts([r for r in rows if r["lang"] == lang]) for lang in ("cs", "en")},
        "by_expected": {s: _counts([r for r in rows if r["expected"] == s])
                        for s in ("answer", "conflict", "unknown")},
        "first_numeric_error": next((r["request"] for r in rows if r["numeric_error"]), None),
        "checks_sha256": digest(_lines(rows)),
    }
    return report, rows


def _lines(rows):
    return b"".join(encoded(row) + b"\n" for row in rows)


def markdown(report):
    counts = report["counts"]
    lines = ["# When two readers agree", "",
             f"Both readers were exactly correct on {counts['both_correct']} of {counts['total']} requests.",
             "Each row applies all earlier checks. ‘Review’ means the check withheld a request.",
             "Those requests still count. Their answers have not been corrected.", "",
             "| Check | Kept | Both correct | One correct | Both wrong | Review | Both correct in review |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for rule, label in zip(agreement.RULES, LABELS, strict=True):
        c = counts["rules"][rule]
        lines.append(f"| {label} | {c['retained']} | {c['both_correct']} | {c['one_correct']} | "
                     f"{c['both_wrong']} | {c['review']} | {c['both_correct_review']} |")
    numeric = counts["rules"]["numeric_row"]
    errors = numeric["errors"]
    lines += ["", "## Numbers from the same real row", ""]
    if numeric["retained"]:
        lines += [f"Both were wrong on **{numeric['both_wrong']} of {numeric['retained']}** retained numbers.",
                  f"Expected conflict on {errors['expected_conflict']}, unknown on {errors['expected_unknown']}, "
                  f"wrong value or unit on {errors['wrong_measurement']}, right measurement with the wrong "
                  f"citation on {errors['wrong_row']}."]
    else:
        lines.append("There was no numeric agreement with a matching row. The error rate is undefined.")
    if report["first_numeric_error"]:
        lines += ["", "First shared numeric error in request ID order · `" + report["first_numeric_error"] + "`"]
    if report["screen"]["identical_responses"]:
        lines += ["", "**The recorded response streams are identical. Check their provenance.**"]
    lines += ["", "A matching row proves neither intent nor absence. The one-ID rule also rejects valid exclusions.",
              "The readers may share training data, features and mistakes. These counts apply to this packet only.",
              "", "`agreement.json` contains both language and expected-decision breakdowns. "
              "`checks.jsonl` contains one record per request without prompt or reply text.", ""]
    return "\n".join(lines)


def write(target, study, runs, cases, screened):
    report, rows = analyze(study, runs, cases, screened)
    (target / "agreement.json").write_bytes(encoded(report) + b"\n")
    (target / "checks.jsonl").write_bytes(_lines(rows))
    (target / "AGREEMENT.md").write_bytes(markdown(report).encode())
    return report


def review(task, first, second, screen, out, *, suite=None, packet=None):
    if (task is None and (suite is None or packet is None)) or (task and (suite or packet)):
        raise ValueError("choose a named task or supply both a trusted suite and its packet")
    sources = [first, second, screen] + ([suite, packet] if suite else [])
    paths = [path.resolve() for path in [*sources, out]]
    if any(p.is_relative_to(q) for i, p in enumerate(paths) for j, q in enumerate(paths) if i != j):
        raise ValueError("keep submissions, screen, references and outputs separate")
    with TemporaryDirectory() as tmp:
        if task is None:
            study = Study.create({"custom": load_suite(suite)})
            study.verify(packet)
            if study.packet.sha256 in review_run.REGISTERED_REQUESTS:
                raise ValueError("use the registered --task for this public packet")
        else:
            study = review_run._trusted_task(task, Path(tmp))[0]
        runs = [Submission.load(study.packet, folder) for folder in (first, second)]
        if any(run.system["exposure"] == "unseen" for run in runs):
            raise ValueError("use the verified study plan for withheld runs or the archive replay for originals")
        screened = compare(study, runs, screen)
        _, cases = score(study, runs)
        with _new_output(out) as stage:
            return write(stage, study, runs, cases, screened)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--task", choices=review_run.TASKS)
    source.add_argument("--suite", type=Path)
    parser.add_argument("--packet", type=Path, help="original reader packet for a custom suite")
    for key in ("first", "second", "screen", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--fail-on-shared-error", choices=agreement.RULES[1:],
                        help="exit 1 for any shared error or zero coverage under this check")
    args = vars(parser.parse_args(argv))
    gate = args.pop("fail_on_shared_error")
    try:
        report = review(**args)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(markdown(report))
    if gate:
        rule = report["counts"]["rules"][gate]
        if not rule["retained"]:
            print("No eligible cases under", gate)
        return int(not rule["retained"] or rule["both_wrong"] > 0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
