"""Evaluate raw single-turn responses with the project's exact scoring rules."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from . import __version__
from .protocol import PROTOCOL, Study, digest, encoded
from .scoring import _decimal, evaluate
from .study_plan import EXPOSURE_NOTES, check_exposure
from .submission import Submission, check_conditions, parse_reply


def _diagnostics(expected: dict, prediction: dict | None, cells: dict) -> dict:
    """Separate weak checks from exact agreement, including the meaning of citations."""
    decision = prediction["status"] if prediction else None
    same = decision == expected["status"]
    required = set(expected["citations"])
    cited = set(prediction["citations"]) if prediction else set()
    number = decision == "answer"
    supported = present = False
    if number:
        value = _decimal(prediction["value"]), prediction["unit"].strip()
        present = value in cells.values()
        supported = any(cells.get(row) == value for row in cited)
    return {
        "decision_correct": same,
        "unsupported_number": number and expected["status"] != "answer",
        "citation_cases": bool(required),
        "citation_set_exact": bool(required) and cited == required,
        "grounded_decision": bool(required) and same and cited == required,
        "citations_required": len(required),
        "citations_given": len(cited),
        "citations_correct": len(required & cited) if same else 0,
        "real_citations_only": bool(cited) and cited.issubset(cells),
        "number_in_table": present,
        "number_in_cited_row": supported,
    }


def _case_counts(ref: dict, prediction: dict | None, failure: str | None,
                 verdict: dict, cells: dict) -> dict:
    metrics = _diagnostics(ref, prediction, cells)
    passed = verdict["passed"]
    counts = Counter({k: int(v) for k, v in metrics.items()})
    counts.update(total=1, passed=int(passed), invalid=int(failure is not None),
                  abstained=int(bool(prediction and prediction["status"] == "abstain")))
    for status in ("answer", "conflict", "unknown"):
        target = ref["status"] == status
        counts[status + "_total"] = int(target)
        counts[status + "_passed"] = int(target and passed)
    for check in ("decision_correct", "real_citations_only", "number_in_table", "number_in_cited_row"):
        counts[check + "_but_failed"] = int(metrics[check] and not passed)
    return counts


def _run(study: Study, run: Submission, number: int) -> tuple[dict, list[dict]]:
    totals, failures = Counter(), Counter()
    groups, languages = {}, defaultdict(Counter)
    cases = []
    for slug, suite in study.collection.items():
        rows = {doc: {r["id"]: (_decimal(r["value"]), r["unit"]) for r in table}
                for doc, table in suite.documents.items()}
        predictions, issues = [], {}
        for q in suite.questions:
            uid = study.ids[slug, q["id"]]
            prediction, failure = parse_reply(run.responses[uid])
            if failure is not None:
                failures[failure] += 1
                issues[q["id"]] = failure
                # An internal fail-closed sentinel lets the common scorer fail the
                # entire pair. Never export this as a reply or count it as an abstention.
                prediction = dict(status="abstain", value=None, unit=None, citations=[])
            predictions.append(dict(prediction, id=q["id"]))
        scored = evaluate(suite.gold, predictions)
        group = Counter()
        failed_pairs = {ref["pair"] for ref, verdict in zip(suite.gold, scored["results"], strict=True)
                        if ref["pair"] and not verdict["passed"]}
        for q, ref, pred, result in zip(suite.questions, suite.gold, predictions, scored["results"], strict=True):
            failure = issues.get(q["id"])
            counts = _case_counts(ref, None if failure else pred, failure, result, rows[q["doc"]])
            # Each within-language minimal pair has exactly one answer case.
            anchor = ref["status"] == "answer"
            counts.update(pair_total=int(anchor), pairs_passed=int(anchor and ref["pair"] not in failed_pairs))
            group.update(counts)
            languages[q["lang"]].update(counts)
            cases.append({"run": number, "suite": slug, "case": q["id"], "lang": q["lang"],
                          "request": study.ids[slug, q["id"]], "passed": result["passed"],
                          "failure": failure, "errors": [failure] if failure else result["errors"],
                          "unsupported_number": bool(counts["unsupported_number"]),
                          "weak_checks_passed": [key for key in ("decision_correct", "real_citations_only",
                                                                 "number_in_table", "number_in_cited_row")
                                                 if counts[key]]})
        groups[slug] = dict(group)
        totals.update(group)
    return ({"run": number, "manifest": run.manifest(run.bytes()), "counts": dict(totals),
             "by_suite": groups, "by_language": dict(languages), "failed_outputs": dict(failures)}, cases)


def score(study: Study, runs: list[Submission]) -> tuple[dict, list[dict]]:
    if not runs or any(run.requests_sha256 != study.packet.sha256 for run in runs):
        raise ValueError("expected complete runs for the same requests")
    check_conditions([run.system for run in runs])
    summary = {"schema": "veritas-study-results-v1", "version": __version__,
               "protocol": PROTOCOL, "requests_sha256": study.packet.sha256,
               "references_sha256": study.references_sha256,
               "runs": [], "changes": []}
    exposure = check_exposure(study, runs)
    if exposure:
        summary["exposure_check"] = exposure
        summary["checked_development_sha256"] = exposure["checked_development_sha256"]
    details, baseline, seen = [], [], set()
    for number, run in enumerate(runs, 1):
        counts, cases = _run(study, run, number)
        identity = digest(encoded(counts["manifest"]))
        if identity in seen:
            raise ValueError("same submission entered twice")
        seen.add(identity)
        summary["runs"].append(counts)
        details.extend(cases)
        if not baseline:
            baseline = cases
            continue
        changes = Counter(fixed=0, regressed=0, new_unsupported=0, resolved_unsupported=0)
        for old, new in zip(baseline, cases, strict=True):
            if old["passed"] != new["passed"]:
                changes["fixed" if new["passed"] else "regressed"] += 1
            if old["unsupported_number"] != new["unsupported_number"]:
                changes["new_unsupported" if new["unsupported_number"] else "resolved_unsupported"] += 1
        summary["changes"].append({"baseline": 1, "candidate": number, **changes})
    return summary, details


def markdown(report: dict) -> str:
    """Render counts with their denominators. Only restricted system identifiers enter the table."""
    lines = ["# Veritas Table Bench", ""]
    if "exposure_check" in report:
        lines += ["**" + EXPOSURE_NOTES[report["exposure_check"]["status"]][0] + "**", ""]
    if "plan" in report:
        plan = report["plan"]
        note = ("The supplied digest matched." if plan["expected_digest_supplied"]
                else "No previously recorded digest was supplied.")
        lines += [f"Study plan SHA-256 `{plan['sha256']}`. {note} Timing and provenance require separate review.", ""]
    lines += [
        "One text question per request. Each result includes every case in the packet.",
        "Reader identity, settings and exposure are declarations. See study.json for the full record.", "",
        "| Run | Reader | Kind | Exposure | Exact | Answers | Conflicts | Unknowns | Whole pairs | Unsupported | Invalid |",
        "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for run in report["runs"]:
        system = run["manifest"]["system"]
        name = system["provider"] + " / " + system["model"]
        c = run["counts"]
        lines.append(f"| {run['run']} | {name} | {system['kind']} | {system['exposure']} | "
                     f"{c['passed']}/{c['total']} | "
                     f"{c['answer_passed']}/{c['answer_total']} | {c['conflict_passed']}/{c['conflict_total']} | "
                     f"{c['unknown_passed']}/{c['unknown_total']} | {c['pairs_passed']}/{c['pair_total']} | "
                     f"{c['unsupported_number']}/{c['conflict_total'] + c['unknown_total']} | {c['invalid']} |")
    if any(run["manifest"]["system"]["exposure"] == "trained" for run in report["runs"]):
        lines.extend(["", "**Development results**. At least one evaluation case was used in training."])
    lines.extend([
        "", "Unsupported counts numeric answers to conflicts or missing data. Invalid includes malformed "
        "replies and recorded requests without usable output. Explicit abstentions are separate. "
        "A zero denominator means the metric does not apply.", "",
        "## Row evidence", "",
        "| Run | Exact set | Correct decision + exact set | Citation precision | Citation recall | Abstentions |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ])
    for run in report["runs"]:
        c = run["counts"]
        lines.append(f"| {run['run']} | {c['citation_set_exact']}/{c['citation_cases']} | "
                     f"{c['grounded_decision']}/{c['citation_cases']} | "
                     f"{c['citations_correct']}/{c['citations_given']} | "
                     f"{c['citations_correct']}/{c['citations_required']} | {c['abstained']} |")
    lines += ["", "Precision and recall count a cited row only when it is required and the decision is correct. "
              "Exact scoring also checks the value and unit.", "", "## Failures missed by weaker checks", ""]
    for run in report["runs"]:
        c = run["counts"]
        lines.append(f"- Run {run['run']} · Correct decision despite failure "
                     f"{c['decision_correct_but_failed']} · Number and unit found in a cited row despite failure "
                     f"{c['number_in_cited_row_but_failed']}")
    lines.append("\nThe two failure counts can overlap.")
    if report["changes"]:
        lines.extend(["", "## Compared with run 1", ""])
        for d in report["changes"]:
            lines.append(f"- Run {d['candidate']} fixed {d['fixed']} cases and lost {d['regressed']} passes. "
                         f"Unsupported answers appeared in {d['new_unsupported']} cases and disappeared in "
                         f"{d['resolved_unsupported']}.")
    lines.extend(["", "Questions share rows and wording. These are descriptive counts on this packet.", "",
                  "Request SHA-256", "", "    " + report["requests_sha256"], "",
                  "Reference SHA-256", "", "    " + report["references_sha256"], ""])
    return "\n".join(lines)


def write_report(folder: Path, report: dict, details: list[dict]) -> None:
    (folder / "study.json").write_bytes(encoded(report) + b"\n")
    with (folder / "cases.jsonl").open("xb") as output:
        for case in details:
            output.write(encoded(case) + b"\n")
    (folder / "SUMMARY.md").write_text(markdown(report), encoding="utf-8", newline="\n")
