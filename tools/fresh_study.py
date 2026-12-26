"""Register and recheck a new study against known tasks in a trusted checkout."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas import study_plan, wordings
from veritas.batches import is_link
from veritas.cli import _new_output
from veritas.datasets import BUILTINS, resolve_suite
from veritas.protocol import Study, check_separation, digest, encoded, object_from, read_file, suites
from veritas.study import example_system
from veritas.study_checks import Checks, write_checks
from veritas.study_metrics import score, write_report
from veritas.submission import Submission

from . import assign, assigned_reader, evidence_checks, language_pairs, review_run

RECEIPT = "registration.json"
KEY_REVIEW = "key-review.json"
LANGUAGE_MAP = "language-map.json"
BASE = ("public-500", "depots-864", "wordings-5184", "tables-576", "territories-80")
COMPANIONS = tuple(review_run.COMPANIONS)
# Two byte-identical receipts have historical screens. Never infer a smaller
# scope from an untrusted suite name, packet, receipt field or submission.
BEROUN_RECEIPT = "852aadfeee959f3528d80be567d2dc66cf2ec592815e4c9588be3db9a9d82a65"
BEFORE_BEROUN = ("signal-48", "districts-576", "filters-756", "order-1512")
NAMES_RECEIPT = "f86f5c2ad72adb18693a7a33475b275da760727f38ef514d2e4871d4e0d94a60"
BEFORE_NAMES = (*BEFORE_BEROUN, "beroun-576", "placement-768")
ARCHIVED = {
    BEROUN_RECEIPT: ("beroun-576", "dcbbb2dee6e31e0c4599c684cc81c3e38c64092b76ea2199641d4a37602e5493", BEFORE_BEROUN),
    NAMES_RECEIPT: ("names-240", "8320f20b7e796a2e4cc081072ba02694bfa85f9ae8e96b6f9a39701383995da8", BEFORE_NAMES),
}


def _scope(study, expected):
    if expected not in ARCHIVED:
        return COMPANIONS
    task, reference, previous = ARCHIVED[expected]
    if (review_run.REGISTERED_REQUESTS.get(study.packet.sha256) != task
            or study.references_sha256 != reference):
        raise ValueError(f"the archived {task} receipt is only valid for its original inputs")
    return previous


def _extra(name):
    return str(review_run.EXPERIMENTS / review_run.COMPANIONS[name][0] / "frozen/suite")


def _screen(study, extra, companions=COMPANIONS):
    """Check all public studies even when the exercise is already marked public."""
    public = study_plan._screen_public(study)
    if public != review_run.PUBLIC_REFERENCES:
        raise ValueError("the reference fingerprint for the development set changed")
    checked = {name: raw for raw, name in review_run.REGISTERED_REQUESTS.items() if name in BASE}
    if set(checked) != set(BASE):
        raise ValueError("the registered task list is incomplete")
    references = {"public-500": public}
    exact = review_run.REGISTERED_REQUESTS.get(study.packet.sha256)
    if exact in companions:
        raise ValueError(f"{exact} · exact overlap with registered requests")
    for task in companions:
        other, _ = review_run.companion_inputs(task)
        try:
            check_separation(study.collection, other.collection)
        except ValueError as exc:
            raise ValueError(f"{task} · {exc}") from exc
        checked[task] = other.packet.sha256
        references[task] = other.references_sha256
    for i, name in enumerate(extra, 1):
        earlier = suites(str(name))
        check_separation(study.collection, earlier)
        key = f"additional-{i}"
        references[key] = Study.create(earlier).references_sha256
    if len(references) != len(set(references.values())):
        raise ValueError("duplicate development suites")
    return dict(known_requests_sha256=checked, development_sha256=references,
                public_indexes=study_plan._evidence(), human_review_required=True)


def _paths(suite, extra, destination):
    for source in (suite, *BUILTINS, *_development(extra)):
        if source != "all" and destination.resolve().is_relative_to(resolve_suite(str(source)).resolve()):
            raise ValueError("write outside the suite and all development folders")


def _development(extra, companions=COMPANIONS):
    return ("all", *(_extra(name) for name in companions), *map(str, extra))


def _receipt(folder, study, pin, screen, plan, assignments, key_review_sha=None, pairing=None):
    receipt = dict(schema="veritas-registration-v1", plan_sha256=pin,
                   notes_sha256=digest(read_file(folder / "PLAN.md")),
                   screening=screen, questions=len(study.packet.records),
                   requests_sha256=study.packet.sha256, references_sha256=study.references_sha256,
                   exposure=plan["systems"][0]["exposure"], assignment_sha256=assignments)
    if key_review_sha is not None:
        receipt["key_review_sha256"] = key_review_sha
    if pairing is not None:
        receipt["language_pairs"] = language_pairs.coverage(pairing)
    return receipt


def _encoded(value):
    return encoded(value) + b"\n"


def register(suite, systems, out: Path, *, extra=(), required=None, key_review=None, require_full_pairing=False):
    """Do not publish partial plans or issue an assignment until screening passes."""
    return _register(suite, systems, out, extra, required, key_review, expected=None,
                     require_full_pairing=require_full_pairing)


def reconstruct_beroun(suite, systems, out: Path):
    """Rebuild exactly one past registration, including its original screening record."""
    return _register(suite, systems, out, (), None, None, expected=BEROUN_RECEIPT)


def reconstruct_names(suite, systems, out: Path):
    """Recreate the registered Names packet only with its precise historic screen."""
    return _register(suite, systems, out, (), None, None, expected=NAMES_RECEIPT)


def _register(suite, systems, out, extra, required, key_review, *, expected, require_full_pairing=False):
    _paths(suite, extra, out)
    study = Study.create(suites(str(suite)))
    pairing = language_pairs.align(study, complete=True) if require_full_pairing else None
    key_review_sha = None
    if key_review is not None:
        from .key_review import require_match
        reviewer = read_file(key_review)
        key_review_sha = require_match(study, reviewer)
    companions = _scope(study, expected)
    screen = _screen(study, extra, companions)
    reference_hashes = list(screen["development_sha256"].values())
    plan = study_plan.create(study, systems, reference_hashes, required)
    with _new_output(out) as folder:
        pin = study_plan.write(folder, plan)
        # Evaluator-only. The map contains reference decisions and must stay outside both assignments.
        if pairing is not None:
            (folder / LANGUAGE_MAP).write_bytes(_encoded(pairing))
        if key_review_sha is not None:
            (folder / KEY_REVIEW).write_bytes(reviewer)
        assignments = {}
        for pos in range(1, len(plan["systems"]) + 1):
            name = f"reader-{pos}"
            assignments[name] = assign.issue(study, folder / "plan.json", pin, pos, folder / name,
                                               disjoint_from=_development(extra, companions), required_wordings=required)
        receipt = _receipt(folder, study, pin, screen, plan, assignments, key_review_sha, pairing)
        fingerprint = digest(_encoded(receipt))
        if expected is not None and fingerprint != expected:
            raise ValueError("archived registration does not match the recorded digest")
        (folder / RECEIPT).write_bytes(_encoded(receipt))
        _verify(folder, fingerprint, study, screen, [])
    return fingerprint, receipt


def _verify(folder, expected, study, screen, runs):
    """Recompute every field and inspect the submitted bytes, without re-compression."""
    assigned_reader._digest(expected, "registration")
    if is_link(folder) or not folder.is_dir():
        raise ValueError("expected a regular registration directory")
    raw = read_file(folder / RECEIPT, study_plan.MAX_PLAN)
    if digest(raw) != expected:
        raise ValueError("registration differs from the independently recorded digest")
    saved = object_from(raw.decode(), RECEIPT)
    pin = saved.get("plan_sha256")
    assigned_reader._digest(pin, "plan")
    path = folder / "plan.json"
    plan = object_from(read_file(path, study_plan.MAX_PLAN).decode(), "plan.json")
    required = plan.get("required_wordings")
    checked = list(screen["development_sha256"].values())
    verified, _ = study_plan.verify(path, pin, study, checked, required, runs)
    with TemporaryDirectory() as tmp:
        study_plan.write(Path(tmp), plan)
        if read_file(Path(tmp) / "PLAN.md") != read_file(folder / "PLAN.md"):
            raise ValueError("plan notes differ from the verified plan")
    assignments = {}
    packets = set()
    for pos, system in enumerate(plan["systems"], 1):
        name = f"reader-{pos}"
        entry = folder / name
        sha = digest(read_file(entry / "assignment.json", assigned_reader.MAX_ASSIGNMENT))
        a, _ = assigned_reader._load(entry, sha)
        if (a["plan_sha256"] != pin or a["reader"] != pos or encoded(a["system"]) != encoded(system)
                or a["requests_sha256"] != study.packet.sha256 or a["count"] != len(study.packet.records)):
            raise ValueError("assignment does not match the reader's planned identity, order or task")
        packets.add(a["packet_sha256"])
        assignments[name] = sha
    allowed = {RECEIPT, "plan.json", "PLAN.md", *assignments}
    pairing = None
    if "language_pairs" in saved:
        # Never grade using a pairing supplied by a submitter or pieced together after scoring.
        allowed.add(LANGUAGE_MAP)
        pairing = language_pairs.align(study, complete=True)
        if read_file(folder / LANGUAGE_MAP) != _encoded(pairing):
            raise ValueError("the CS/EN map differs from the original question pairs")
    key_review_sha = None
    if "key_review_sha256" in saved:
        from .key_review import require_match
        allowed.add(KEY_REVIEW)
        key_review_sha = require_match(study, read_file(folder / KEY_REVIEW))
    if len(packets) != 1 or {p.name for p in folder.iterdir()} != allowed:
        raise ValueError("unexpected registration files or different reader packets")
    study.verify(folder / "reader-1/Reader.zip")
    rebuilt = _receipt(folder, study, pin, screen, plan, assignments, key_review_sha, pairing)
    if raw != _encoded(rebuilt):
        raise ValueError("registration differs from the verified task or screening evidence")
    return verified, required, rebuilt, pairing


def verify(suite, folder, expected, *, extra=(), submissions=(), out=None, html=False, agreement_screen=None,
           filtered_table=None, compare_checks=False):
    """Re-screen the original task and recreate results only on explicit request."""
    sources = [Path(suite), folder, *submissions]
    if compare_checks and (out is None or len(submissions) != 2):
        raise ValueError("the citation comparison requires exactly two submissions and scoring")
    if filtered_table is not None:
        if out is None or any(filtered_table.resolve().is_relative_to(p.resolve()) for p in submissions):
            raise ValueError("use a separate trusted filtering table when scoring")
        sources.append(filtered_table)
    if agreement_screen is not None:
        if out is None or len(submissions) != 2:
            raise ValueError("an agreement screen requires scoring exactly two submissions")
        sources.append(agreement_screen)
    for path in submissions:
        for base in (folder, Path(suite)):
            if path.resolve().is_relative_to(base.resolve()) or base.resolve().is_relative_to(path.resolve()):
                raise ValueError("keep submissions separate from the suite and registration")
    if out is not None:
        _paths(suite, extra, out)
        if not submissions or any(out.resolve().is_relative_to(p.resolve()) for p in sources):
            raise ValueError("scoring needs all submissions and a separate output directory")
    study = Study.create(suites(str(suite)))
    screen = _screen(study, extra, _scope(study, expected))
    runs = [Submission.load(study.packet, path) for path in submissions]
    verified, required, record, pairing = _verify(folder, expected, study, screen, runs)
    if out is None:
        return record
    if filtered_table is not None:
        from . import filtered_review, order_review
        if required not in (None, 2):
            raise ValueError("an order study requires exactly two wordings")
        paired = order_review if required == 2 else filtered_review
        factors = filtered_review.factors_for(filtered_table, study, orders=required == 2)
    if agreement_screen is not None:
        from . import agreement_review
        comparison = agreement_review.compare(study, runs, agreement_screen)
    report, cases = score(study, runs)
    report["plan"] = verified
    report["checked_development_sha256"] = sorted(screen["development_sha256"].values())
    report["registration_sha256"] = expected
    if "key_review_sha256" in record:
        report["key_review_sha256"] = record["key_review_sha256"]
    if pairing is not None:
        paired_runs = [language_pairs.analyze(study, run, cases, pairing, number)
                       for number, run in enumerate(runs, 1)]
        report["language_pairs"] = language_pairs.comparison(paired_runs, pairing)
    grouping = wordings.group_requests(study, required) if required is not None else None
    analysis = wordings.analyze(study, runs, cases, grouping) if grouping is not None else None
    with _new_output(out) as dest:
        write_report(dest, report, cases)
        if pairing is not None:
            language_pairs.write_comparison(dest, report["language_pairs"], expected)
        if compare_checks:
            from .compare_checks import write as write_comparison
            (dest / "criteria").mkdir()
            write_comparison(dest / "criteria", study, runs, cases)
        if agreement_screen is not None:
            (dest / "agreement").mkdir()
            agreement_review.write(dest / "agreement", study, runs, cases, comparison)
        (dest / RECEIPT).write_bytes(_encoded(record))
        if analysis is not None:
            wordings.write(dest, analysis)
        if html:
            from veritas.study_review import write_review
            write_review(dest, study, runs, report, cases, grouping, analysis)
        write_checks(dest, report, cases, analysis, Checks(), junit=True, save_changes=len(runs) > 1)
        for pos, run in enumerate(runs, 1):
            target = dest / "evidence" / f"reader-{pos}"
            target.mkdir(parents=True)
            rows = [c for c in cases if c["run"] == pos]
            evidence_checks.write(target, study, run, rows, number=pos)
            if pairing is not None:
                language_pairs.write(target, paired_runs[pos - 1])
            if filtered_table is not None:
                paired.write(target, study, factors, run, rows, number=pos)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("plan", "check", "score"):
        sub = actions.add_parser(action, allow_abbrev=False)
        sub.add_argument("--suite", required=True, help="trusted local suite with questions and references")
        sub.add_argument("--disjoint-from", default=[], action="append", help="additional development suite")
        if action == "plan":
            readers = sub.add_mutually_exclusive_group(required=True)
            readers.add_argument("--system", action="append", type=Path, help="reader JSON, in plan order")
            readers.add_argument("--practice", action="store_true", help="two public rule examples")
            sub.add_argument("--require-wordings", type=int)
            sub.add_argument("--require-full-pairing", action="store_true",
                             help="register one exact CS/EN question pair per selector before collection")
            sub.add_argument("--key-review", type=Path,
                             help="require a complete matching review and pin it in the private evaluator folder")
        else:
            sub.add_argument("--registration", type=Path, required=True)
            sub.add_argument("--sha256", required=True, help="independently saved registration digest")
            sub.add_argument("--run", type=Path, action="append", required=action == "score", default=[])
        if action == "score":
            sub.add_argument("--html", action="store_true")
            sub.add_argument("--compare-checks", action="store_true",
                             help="compare three citation requirements on a registered pair")
            sub.add_argument("--agreement-screen", type=Path, help="verify the keyless screen of this reader pair")
            sub.add_argument("--filtered-table", type=Path,
                             help="regenerate matched views or word orders from the original trusted CSV")
        if action != "check":
            sub.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "plan":
            systems = ([example_system(method) for method in ("id", "both")] if args.practice
                       else [study_plan.system_file(path) for path in args.system])
            pin, receipt = register(args.suite, systems, args.out, extra=args.disjoint_from,
                                    required=args.require_wordings, key_review=args.key_review,
                                    require_full_pairing=args.require_full_pairing)
            print("Save this registration SHA-256 independently before collection", pin)
            if "language_pairs" in receipt:
                print(f"Registered {receipt['language_pairs']['pairs']} CS/EN pairs. Keep {LANGUAGE_MAP} private.")
            if "key_review_sha256" in receipt:
                print("Matched key review SHA-256", receipt["key_review_sha256"])
                print("Keep key-review.json private. Verify independence and source accuracy separately.")
            for name, value in receipt["assignment_sha256"].items():
                print(name, "assignment SHA-256", value)
            print("Give each operator only their own reader folder. No reader called.")
        else:
            report = verify(args.suite, args.registration, args.sha256, extra=args.disjoint_from,
                            submissions=args.run, out=getattr(args, "out", None), html=getattr(args, "html", False),
                            agreement_screen=getattr(args, "agreement_screen", None),
                            filtered_table=getattr(args, "filtered_table", None),
                            compare_checks=getattr(args, "compare_checks", False))
            if args.action == "score":
                for run in report["runs"]:
                    c = run["counts"]
                    print(f"Reader {run['run']} · {c['passed']}/{c['total']} exact · "
                          f"{c['unsupported_number']} unsupported · {c['invalid']} invalid")
                print(args.out / "SUMMARY.md")
                if "language_pairs" in report:
                    print(args.out / "LANGUAGES.md")
                if args.compare_checks:
                    print(args.out / "criteria" / "CHECKS.md")
                if args.agreement_screen is not None:
                    print(args.out / "agreement" / "AGREEMENT.md")
                if args.filtered_table is not None:
                    for path in sorted((args.out / "evidence").glob("reader-*/*.md")):
                        if path.name in ("FILTERS.md", "ORDER.md"):
                            print(path)
            else:
                print(f"Verified the plan, {report['questions']} requests and {len(args.run)} submissions.")
                if "language_pairs" in report:
                    print(f"Verified {report['language_pairs']['pairs']} registered CS/EN pairs.")
        print(f"No exact overlap detected with {len(review_run.TASKS)} tasks. Check prior exposure and authorship separately.")
    except (OSError, ValueError, TypeError, KeyError, csv.Error) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
