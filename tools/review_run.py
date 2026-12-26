"""Recompute one public contribution from two data files in a trusted checkout."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas import __version__, study_plan, wordings
from veritas.territories import PACKET as TERRITORIES_PACKET
from veritas.cli import _new_output
from veritas.data import load_suite
from veritas.protocol import Study, digest, encoded, read_file, suites
from veritas.study import example
from veritas.study_metrics import score, write_report
from veritas.submission import Submission
from . import evidence_checks, filtered_review, holdout, language_pairs, order_review, registered_tables
from . import table_results, territories, territory_metrics, wording

ARCHIVE = Path(__file__).resolve().parents[1] / "examples" / "study" / "depots"
COMPANIONS = {
    "signal-48": ("signal48", "Signal-48.zip",
                  "ca251d8365676b5d5e842ee8fcf6ec9199c73028aa77ae9ba8677b99005e1c96"),
    "districts-576": ("districts", "Districts-576.zip",
                      "8e9fa660832d6ad38162e133795d8015c4db3cc2c39db481af45f9d9c1900e2a"),
    "filters-756": ("filters", "Filters-756.zip",
                    "a95ca693ebe086e70cb0ba8ab862d4addc2dc90e3b593f2ec3ea42966731a490"),
    "order-1512": ("order", "Order-1512.zip",
                   "3cb1cb9546b62fee11b718ae6d2e806cabe4dccda75644e694089b8d6bfec71a"),
    "beroun-576": ("cells", "registration/reader-1/Reader.zip",
                   "e526c3e6bc354a6c9def8e9c6979d59dc3b58d698873aee646287fd740c02d02"),
    "placement-768": ("placement", "window/Reader.zip",
                      "bcc74748eda6a619d5aab4624c14a0ff41c18072e836e56463ae2f8c83a4c08c"),
    "names-240": ("names", "registration/reader-1/Reader.zip",
                  "6482b4c8b4069b81fcd2451144bb7dee0d172185b60a3cf506247eb8abdb49fa"),
}
PAIRED = {"filters-756": filtered_review, "order-1512": order_review}
CONTROLS = {"filters-756": ("id", "both"), "order-1512": ("both",),
            "beroun-576": ("both",), "placement-768": ("both",), "names-240": ("id", "both")}
WORDING_COUNTS = {"wordings-5184": 6, "signal-48": 2, "districts-576": 2,
                  "order-1512": 2, "placement-768": 4}
EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
TASKS = ("public-500", "depots-864", "wordings-5184", "tables-576", "territories-80", *COMPANIONS)
PILOT_OUTPUTS = {
    "bayes": "5097bcc20c9c07a3292ae6f8495abcc79880ef59ef7cb4899c5718edfe28a448",
    "tree": "853d7c218237aeade2a32162d5634b3db1655c8adeaa9bc4409df1bfadbfc322",
}
PUBLIC_REQUESTS = "ded007fe5c9e39127c08908213d554937d39b9f20ac76ef34fb0c80a20d477f5"
PUBLIC_REFERENCES = "1a4fdce6b2d995b633240c7c8a4a962d703b1f0ddabd72e79fdc5aa9e18e2102"
WORDING_REQUESTS = "0f89342783508c563b5bec89c039522c9173818857aa1aab77a622641a4fb552"
WORDING_REFERENCES = "fd7b49605ba2ad2212bf8d302b130af7d6a55502090b4eaab7951b63c4143d61"
REGISTERED_REQUESTS = {
    PUBLIC_REQUESTS: "public-500", WORDING_REQUESTS: "wordings-5184",
    study_plan.FIRST_PACKET: "depots-864", study_plan.TABLES_PACKET: "tables-576",
    TERRITORIES_PACKET: "territories-80",
    "cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f": "signal-48",
    "2c90e7786511d4c7ff10a3f9c084102be0b5e2266798ef3ebb77bef6c013efdf": "districts-576",
    "2bd246f4b35d4b2a2def7d127d07bcf95f032a26b6383bb8500b184d724abee9": "filters-756",
    "1515ad8d2040a10189bef68f6a74d731342026ebf92f0bb7cd78566461ec72cb": "order-1512",
    "a70531b646590278ebc1af09c94d46370fdf57c69f04c78cc597eb724de6aeb5": "beroun-576",
    "92b174e0ba50d4307d7d3cd1230baedac42a76bdc49db66ab88dcffe7b7b2b72": "placement-768",
    "b6915151c7fc131474f808daeb403c5a23ae51e9a646c2ec73643e2becb8a08f": "names-240",
}


def companion_inputs(task):
    """Read only the registered data, never a contributed task or inference code."""
    directory, name, pin = COMPANIONS[task]
    root = EXPERIMENTS / directory
    frozen = root / "frozen"
    raw = read_file(frozen / "pins.json")
    if digest(raw) != pin:
        raise ValueError("the experiment registration changed")
    pins = json.loads(raw)
    plan = read_file(frozen / ("registration/plan.json" if "registration" in pins else "plan.json"))
    if digest(plan) != pins["plan"] or digest(read_file(frozen / name)) != pins["task"]:
        raise ValueError("the saved plan or packet changed")
    if "credit" in pins and digest(read_file(frozen / "CREDIT.txt")) != pins["credit"]:
        raise ValueError("the original data credit changed")
    if task in PAIRED and digest(read_file(frozen / "factors.json")) != pins["factors"]:
        raise ValueError("the paired analysis mapping changed")
    study = Study.create({"custom": load_suite(frozen / "suite")})
    study.verify(frozen / name)
    record = json.loads(plan)
    if (REGISTERED_REQUESTS.get(study.packet.sha256) != task or study.packet.sha256 != record["requests_sha256"]
            or study.references_sha256 != record["references_sha256"]):
        raise ValueError("the references differ from the registered study")
    return study, record["checked_development_sha256"]


def _companion(task):
    study, checked = companion_inputs(task)
    root = EXPERIMENTS / COMPANIONS[task][0]
    readers = ("window", "gru", *CONTROLS.get(task, ()))
    known = {kind: digest(read_file(root / "original" / kind / "responses.jsonl")) for kind in readers}
    return study, checked, known


def _trusted_task(task: str, work: Path) -> tuple[Study, list[str], dict[str, str]]:
    """Only the reviewer's own checkout supplies the questions, references and comparison digests."""
    public = Study.create(suites("all"))
    if (public.packet.sha256, public.references_sha256) != (PUBLIC_REQUESTS, PUBLIC_REFERENCES):
        raise ValueError("the public development set differs from the registered task")
    if task == "public-500":
        baselines = {method: digest(example(public.packet, method).bytes()) for method in ("id", "both")}
        return public, [], baselines
    if task in COMPANIONS:
        return _companion(task)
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


def review(task: str | None, submission: Path, out: Path, *, html: bool = False, evidence: bool = False,
           suite: Path | None = None, packet: Path | None = None, languages: bool = False,
           require_full_pairing: bool = False) -> dict:
    """Check integrity and recompute counts. Provider claims still need human review."""
    if out.resolve().is_relative_to(submission.resolve()):
        raise ValueError("place the review outside the submitted files")
    if ((task is None and (suite is None or packet is None))
            or (task is not None and (suite is not None or packet is not None))):
        raise ValueError("choose a named task or supply both a trusted suite and its packet")
    with TemporaryDirectory() as tmp:
        if task is None:
            for source in (suite, packet):
                if (source.resolve().is_relative_to(submission.resolve())
                        or submission.resolve().is_relative_to(source.resolve())
                        or out.resolve().is_relative_to(source.resolve())):
                    raise ValueError("keep trusted inputs, submitted files and review output separate")
            study = Study.create({"custom": load_suite(suite)})
            study.verify(packet)
            # A local path must not silently disable the archive and credit
            # checks of a known public task.
            if study.packet.sha256 in REGISTERED_REQUESTS:
                raise ValueError("use --task " + REGISTERED_REQUESTS[study.packet.sha256] + " for this public packet")
            task, development, known = "custom", [], {}
        else:
            study, development, known = _trusted_task(task, Path(tmp))
        pairing = None
        if languages or require_full_pairing:
            pairing = language_pairs.align(study, task, draw=Path(tmp) / "draw", complete=require_full_pairing)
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
        if task in WORDING_COUNTS:
            index = wordings.group_requests(study, required=WORDING_COUNTS[task])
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
    if pairing is not None and (pairing["unmatched"] or pairing["ambiguous"]):
        flags.append("incomplete_language_pairing")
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
        if evidence:
            receipt["evidence"] = evidence_checks.write(folder, study, run, cases)
            files.extend(evidence_checks.FILES)
        if pairing is not None:
            paired = language_pairs.analyze(study, run, cases, pairing)
            language_pairs.write(folder, paired)
            receipt["language_pairs"] = {name: paired[name] for name in ("coverage", "counts", "by_status")}
            files.extend(language_pairs.FILES)
        if task in ("districts-576", "beroun-576", "placement-768", "names-240") or task in PAIRED:
            frozen = EXPERIMENTS / COMPANIONS[task][0] / "frozen"
            (folder / "CREDIT.txt").write_bytes(read_file(frozen / "CREDIT.txt"))
            files.append("CREDIT.txt")
            if task in PAIRED:
                paired = PAIRED[task]
                factors = json.loads(read_file(frozen / "factors.json"))
                result = paired.write(folder, study, factors, run, cases)
                files.extend(paired.FILES)
                if paired is filtered_review:
                    receipt["filters"] = result["all"]["missing_numbers"]
                else:
                    receipt["order"] = result["all"]["combined"]
        if task == "names-240":
            from . import names_review
            names = names_review.write(folder, study, run, cases)
            receipt["names"] = names["primary"]
            files.extend(names_review.FILES)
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
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--task", choices=TASKS)
    group.add_argument("--suite", type=Path, help="trusted folder for a custom public task")
    parser.add_argument("--packet", type=Path, help="matching trusted prompt ZIP or folder for --suite")
    parser.add_argument("--submission", required=True, type=Path, help="only run.json and responses.jsonl")
    parser.add_argument("--out", required=True, type=Path, help="new review directory outside the submission")
    parser.add_argument("--html", action="store_true", help="include a local review.html with reference answers")
    parser.add_argument("--fail-on-invalid", action="store_true", help="exit 1 after counting unusable replies")
    parser.add_argument("--evidence", action="store_true", help="measure wrong evidence behind correct answers")
    parser.add_argument("--language-pairs", action="store_true",
                        help="compare matched CS/EN questions and report incomplete coverage")
    parser.add_argument("--require-full-pairing", action="store_true",
                        help="include --language-pairs and reject empty, ambiguous or partial matches")
    parser.add_argument("--fail-on-wrong-evidence", action="store_true",
                        help="include --evidence and exit 1 if a correct answer or conflict cites the wrong rows")
    parser.add_argument("--fail-on-citation-gap", action="store_true",
                        help="include --evidence and exit 1 if ignoring citations would admit any failed reply")
    parser.add_argument("--fail-on-unsupported", action="store_true",
                        help="include --evidence and exit 1 on numbers for conflicts or missing selectors")
    args = parser.parse_args()
    try:
        receipt = review(args.task, args.submission, args.out, html=args.html, suite=args.suite, packet=args.packet,
                         languages=args.language_pairs, require_full_pairing=args.require_full_pairing,
                         evidence=(args.evidence or args.fail_on_wrong_evidence or args.fail_on_unsupported
                                   or args.fail_on_citation_gap))
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(f"{receipt['task']} | {receipt['passed']}/{receipt['total']} exact | "
          f"{receipt['invalid']} unusable | {receipt['abstained']} abstentions")
    if "language_pairs" in receipt:
        c = receipt["language_pairs"]["counts"]
        coverage = receipt["language_pairs"]["coverage"]
        print(f"{c['pairs']} CS/EN pairs | {coverage['unmatched']} unmatched requests | "
              f"{coverage['ambiguous']} ambiguous requests")
        print(f"{c['both']} both correct | {c['cs_only']} CS only | {c['en_only']} EN only | "
              f"{c['neither']} neither | {c['comparable']} comparable replies")
        print(args.out / "LANGUAGE-PAIRS.md")
    if "wordings" in receipt:
        groups = receipt["wordings"]
        labels = {2: "both wordings", 4: "all four wordings", 6: "all six wordings"}[WORDING_COUNTS[args.task]]
        print(f"{groups['all_passed']}/{groups['groups']} correct under {labels} | "
              f"{groups['any_unsupported']}/{groups['non_answer']} groups with an unsupported number")
    if "tables" in receipt:
        groups = receipt["tables"]
        print(f"{groups['all_six']}/{groups['groups']} correct across all six tables | "
              f"{groups['affected']}/{groups['groups']} questions with an unsupported number")
    if "territories" in receipt:
        pilot = receipt["territories"]
        print(f"{pilot['all_four']}/20 complete across dates and measures | "
              f"{pilot['equal_conflicts']}/16 equal-value conflicts")
    if "filters" in receipt:
        c = receipt["filters"]
        print(f"{c['name_only']} only with name missing · {c['code_only']} only with code missing · "
              f"{c['both']} in both · {c['neither']} in neither of {c['total']} matched checks for unsupported numbers")
        print(args.out / "FILTERS.md")
    if "order" in receipt:
        c = receipt["order"]
        print(f"{c['name_only']} passed only with name first · {c['code_only']} only with code first · "
              f"{c['both']} both · {c['neither']} neither")
        print(args.out / "ORDER.md")
    if "names" in receipt:
        c = receipt["names"]
        print(f"{c['persisted']}/{c['n']} correct answers repeated without a full label match · "
              f"{c['local_exact']} initially exact · {c['exact_unknown']} exact unknowns after the change")
        print(args.out / "NAMES.md")
    if "evidence" in receipt:
        counts = receipt["evidence"]
        print(f"{counts['right_value_wrong_rows']}/{counts['value_and_unit']} correct measurements with wrong rows | "
              f"{counts['same_value_other_row']} citing another row with the same value and unit")
        print(f"{counts['wrong_conflict_rows']} correct conflict decisions with wrong rows | "
              f"{counts['unsupported_number']} unsupported numbers")
        print(f"{counts['ignoring_citations']}/{counts['total']} would pass ignoring citations · "
              f"{counts['citation_gap']} extra passes, including {counts['invalid_citation_only']} invalid replies")
        print(args.out / "EVIDENCE.md")
    if receipt["flags"]:
        print("Review flags · " + ", ".join(receipt["flags"]))
    if receipt["matches"]:
        print("Identical output bytes · " + ", ".join(receipt["matches"]))
    print("Check provenance, settings, prior exposure and redistribution rights before publication.")
    print(args.out / "review.json")
    if args.html:
        print(args.out / "review.html")
    return int(bool((args.fail_on_invalid and receipt["invalid"])
                    or (args.fail_on_wrong_evidence and receipt["evidence"]["wrong_evidence"])
                    or (args.fail_on_citation_gap and receipt["evidence"]["citation_gap"])
                    or (args.fail_on_unsupported and receipt["evidence"]["unsupported_number"])))


if __name__ == "__main__":
    raise SystemExit(main())
