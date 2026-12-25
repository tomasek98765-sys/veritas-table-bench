"""Recompute one public contribution from two data files in a trusted checkout."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas import __version__, wordings
from veritas.cli import _new_output
from veritas.data import load_suite
from veritas.protocol import Study, digest, encoded, suites
from veritas.study import example
from veritas.study_metrics import score, write_report
from veritas.submission import Submission
from . import holdout, registered_tables, table_results, territories, territory_metrics, wording

ARCHIVE = Path(__file__).resolve().parents[1] / "examples" / "study" / "depots"
TASKS = ("public-500", "depots-864", "wordings-5184", "tables-576", "territories-80")
PILOT_OUTPUTS = {
    "bayes": "5097bcc20c9c07a3292ae6f8495abcc79880ef59ef7cb4899c5718edfe28a448",
    "tree": "853d7c218237aeade2a32162d5634b3db1655c8adeaa9bc4409df1bfadbfc322",
}
PUBLIC_REQUESTS = "ded007fe5c9e39127c08908213d554937d39b9f20ac76ef34fb0c80a20d477f5"
PUBLIC_REFERENCES = "1a4fdce6b2d995b633240c7c8a4a962d703b1f0ddabd72e79fdc5aa9e18e2102"
WORDING_REQUESTS = "0f89342783508c563b5bec89c039522c9173818857aa1aab77a622641a4fb552"
WORDING_REFERENCES = "fd7b49605ba2ad2212bf8d302b130af7d6a55502090b4eaab7951b63c4143d61"


def _trusted_task(task: str, work: Path) -> tuple[Study, list[str], dict[str, str]]:
    """Only the reviewer's own checkout supplies the questions, references and comparison digests."""
    public = Study.create(suites("all"))
    if (public.packet.sha256, public.references_sha256) != (PUBLIC_REQUESTS, PUBLIC_REFERENCES):
        raise ValueError("the public development set differs from the registered task")
    if task == "public-500":
        baselines = {method: digest(example(public.packet, method).bytes()) for method in ("id", "both")}
        return public, [], baselines
    if task == "tables-576":
        study, _ = registered_tables.prepare(work / "draw")
        return study, [public.references_sha256], dict(registered_tables.OUTPUTS)
    if task == "territories-80":
        study = territories.prepare(work / "draw")
        return study, [public.references_sha256], dict(PILOT_OUTPUTS)
    if task == "wordings-5184":
        record = wording.RECORD
        draw = json.loads((record / "draw.json").read_bytes())
        if wording.prepare(work / "draw") != draw:
            raise ValueError("the wording reconstruction differs from the registered task")
        study = Study.create({"custom": load_suite(work / "draw" / "suite")})
        if (study.packet.sha256, study.references_sha256) != (WORDING_REQUESTS, WORDING_REFERENCES):
            raise ValueError("the six wordings differ from the registered task")
    elif task == "depots-864":
        record = ARCHIVE
        draw = json.loads((record / "draw.json").read_bytes())
        if holdout.generate(work / "draw", draw["seed"]) != draw:
            raise ValueError("the depot reconstruction differs from the registered task")
        study = holdout.audit(work / "draw" / "suite")
    else:
        raise ValueError("unrecognized public study task")
    known = {name: digest((record / name / "responses.jsonl").read_bytes()) for name in ("bayes", "tree")}
    return study, [public.references_sha256], known


def review(task: str, submission: Path, out: Path, *, html: bool = False) -> dict:
    """Check integrity and recompute counts. Provider claims still need human review."""
    if out.resolve().is_relative_to(submission.resolve()):
        raise ValueError("place the review outside the submitted files")
    with TemporaryDirectory() as tmp:
        study, development, known = _trusted_task(task, Path(tmp))
        run = Submission.load(study.packet, submission)
        system = run.system
        if system["exposure"] == "unseen":
            raise ValueError("these tasks are public. Review fresh withheld tests under a separate protocol.")
        tables = None
        if task == "tables-576":
            families = json.loads((Path(tmp) / "draw" / "families.json").read_bytes())
            tables, report, cases = table_results.evaluate(study, families, [run])
        else:
            report, cases = score(study, [run])
        report["checked_development_sha256"] = development
        index = analysis = None
        if task == "wordings-5184":
            index = wordings.group_requests(study, required=6)
            analysis = wordings.analyze(study, [run], cases, index)

    record = report["runs"][0]
    counts = record["counts"]
    raw = record["manifest"]["responses_sha256"]
    flags = []
    if system["exposure"] == "trained":
        flags.append("development_only")
    if system["exposure"] == "unknown":
        flags.append("unknown_exposure")
    if system["revision"] is None:
        flags.append("unknown_revision")
    if None in system["parameters"].values():
        flags.append("unknown_parameters")
    if counts["invalid"]:
        flags.append("unusable_attempts")
    matches = [name for name, fingerprint in known.items() if fingerprint == raw]
    if matches:
        flags.append("matching_archived_or_example_output")
    receipt = {
        "schema": "veritas-contribution-review-v1", "version": __version__, "task": task,
        "requests_sha256": study.packet.sha256, "references_sha256": study.references_sha256,
        "run_sha256": digest(encoded(record["manifest"]) + b"\n"), "responses_sha256": raw,
        "exposure": system["exposure"], "total": counts["total"], "passed": counts["passed"],
        "invalid": counts["invalid"], "abstained": counts["abstained"],
        "matches": matches, "flags": flags, "requires_human_review": True,
    }
    with _new_output(out) as folder:
        files = ["study.json", "SUMMARY.md", "cases.jsonl"]
        if tables is not None:
            table_results.write(folder, tables, report, cases)
            receipt["tables"] = tables["runs"][0]["counts"]
            receipt["complete_families"] = tables["runs"][0]["complete_families"]
            files.extend(["tables.json", "TABLES.md"])
        else:
            write_report(folder, report, cases)
        if task == "territories-80":
            pilot = territory_metrics.analyze(study, cases, 1)
            territory_metrics.write(folder, pilot)
            receipt["territories"] = pilot["runs"][0]["counts"]
            files.extend(["territories.json", "TERRITORIES.md"])
        if analysis is not None:
            wordings.write(folder, analysis)
            receipt["wordings"] = analysis["runs"][0]["counts"]
            files.extend(["wordings.json", "WORDINGS.md"])
        if html:
            from veritas.study_review import write_review

            write_review(folder, study, [run], report, cases, index, analysis, table_versions=tables)
            files.append("review.html")
        receipt["files"] = {name: digest((folder / name).read_bytes()) for name in files}
        (folder / "review.json").write_bytes(encoded(receipt) + b"\n")
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", required=True, choices=TASKS)
    parser.add_argument("--submission", required=True, type=Path, help="only run.json and responses.jsonl")
    parser.add_argument("--out", required=True, type=Path, help="new review directory outside the submission")
    parser.add_argument("--html", action="store_true", help="include a local review.html with reference answers")
    parser.add_argument("--fail-on-invalid", action="store_true", help="exit 1 after counting unusable replies")
    args = parser.parse_args()
    try:
        receipt = review(args.task, args.submission, args.out, html=args.html)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(f"{args.task} | {receipt['passed']}/{receipt['total']} exact | "
          f"{receipt['invalid']} unusable | {receipt['abstained']} abstentions")
    if "wordings" in receipt:
        groups = receipt["wordings"]
        print(f"{groups['all_passed']}/{groups['groups']} correct under all six wordings | "
              f"{groups['any_unsupported']}/{groups['non_answer']} groups with an unsupported number")
    if "tables" in receipt:
        groups = receipt["tables"]
        print(f"{groups['all_six']}/{groups['groups']} correct across all six tables | "
              f"{groups['affected']}/{groups['groups']} questions with an unsupported number")
    if "territories" in receipt:
        pilot = receipt["territories"]
        print(f"{pilot['all_four']}/20 complete across dates and measures | "
              f"{pilot['equal_conflicts']}/16 equal-value conflicts")
    if receipt["flags"]:
        print("Review flags: " + ", ".join(receipt["flags"]))
    if receipt["matches"]:
        print("Identical output bytes: " + ", ".join(receipt["matches"]))
    print("Check provenance, settings, prior exposure and redistribution rights before publication.")
    print(args.out / "review.json")
    if args.html:
        print(args.out / "review.html")
    return int(bool(args.fail_on_invalid and receipt["invalid"]))


if __name__ == "__main__":
    raise SystemExit(main())
