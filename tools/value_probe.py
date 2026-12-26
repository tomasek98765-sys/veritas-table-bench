"""Register and check responses when a single excluded table value varies. Offline, Python 3.10+."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas import study_plan
from veritas.batches import is_link
from veritas.cli import _new_output
from veritas.protocol import Requests, check_separation, digest, encoded, object_from, read_file
from veritas.submission import Submission

from . import assigned_reader, fresh_study, value_cases, value_probe_demo, value_probe_report

NAME = "value-plan.json"
MAP = "controls.json"


def separate(destination, sources):
    target = destination.resolve()
    for path in sources:
        parent = path.resolve()
        if target.is_relative_to(parent) or parent.is_relative_to(target):
            raise ValueError("use a new destination outside all inputs")


def _check_development(study, systems, work):
    # Prior exposure is a declaration. Enforce the supplied practice identities separately.
    if any(s.get("exposure") == "unseen" for s in systems):
        practice, _ = value_cases.build(value_probe_demo.TABLE, work / "public-exercise")
        try:
            check_separation(study.collection, practice.collection)
        except ValueError as exc:
            raise ValueError("an unseen study cannot overlap the supplied demonstration") from exc


def _fixture(info):
    expected = [{k: v for k, v in system.items() if k != "date"} for system in value_probe_demo.systems()]
    return info.get("systems") == expected


def contract(study, pairs, table_bytes, registration_pin, fixture):
    return dict(schema="veritas-value-plan-v1", source_sha256=digest(table_bytes), simulation=True, fixture=fixture,
                registration_sha256=registration_pin, requests_sha256=study.packet.sha256,
                demonstration_sha256=digest(value_probe_demo.TABLE), development_scope="registered-public-and-declared",
                references_sha256=study.references_sha256, controls_sha256=digest(encoded(pairs) + b"\n"),
                questions=len(study.packet.records), comparisons=len(pairs), order=list(value_cases.ARMS),
                primary="exact_on_all_requests", diagnostic=value_probe_report.INTERPRETATION)


def prepare(table, out, *, lang="en"):
    """Build a reviewer's sheet and separate evaluator data. Do not start a run."""
    from . import key_review, key_sheet

    separate(out, (table,))
    with _new_output(out) as staged:
        study, pairs = value_cases.build(read_file(table), staged / "suite")
        html = key_sheet.render(key_review.questions(study.packet), lang)
        (staged / "Review.html").write_bytes(html)
    return dict(questions=len(study.packet.records), comparisons=len(pairs), requests_sha256=study.packet.sha256,
                sheet_sha256=digest(html))


def plan(table, systems, out, *, development=(), key_review=None):
    raw = read_file(table)
    separate(out, (table, *development))
    if key_review is not None:
        separate(out, (key_review,))
    with _new_output(out) as staged, TemporaryDirectory() as work:
        suite = Path(work) / "suite"
        study, pairs = value_cases.build(raw, suite)
        _check_development(study, systems, Path(work))
        pin, receipt = fresh_study.register(suite, systems, staged / "registration", extra=development,
                                            key_review=key_review, require_full_pairing=True)
        if (receipt["requests_sha256"] != study.packet.sha256 or receipt["questions"] != 4 * len(pairs)
                or receipt["language_pairs"]["pairs"] != 2 * len(pairs)):
            raise ValueError("unexpected registration or incomplete language coverage")
        mapping = encoded(pairs) + b"\n"
        (staged / MAP).write_bytes(mapping)
        plan_file = object_from(read_file(staged / "registration/plan.json").decode(), "plan")
        fixture = _fixture(plan_file)
        lock = contract(study, pairs, raw, pin, fixture)
        body = encoded(lock) + b"\n"
        (staged / NAME).write_bytes(body)
    return digest(body), receipt


def _prepared(table, folder, expected, suite):
    assigned_reader._digest(expected, "value plan")
    if is_link(folder) or not folder.is_dir() or {p.name for p in folder.iterdir()} != {NAME, MAP, "registration"}:
        raise ValueError("unexpected value plan contents")
    body = read_file(folder / NAME, 16384)
    if digest(body) != expected:
        raise ValueError("value plan differs from the independently recorded digest")
    lock = object_from(body.decode(), NAME)
    pin = lock.get("registration_sha256")
    assigned_reader._digest(pin, "registration")
    raw = read_file(table)
    study, pairs = value_cases.build(raw, suite)
    if read_file(folder / MAP) != encoded(pairs) + b"\n":
        raise ValueError("control assignment differs from the source table")
    registered = folder / "registration"
    if is_link(registered):
        raise ValueError("the registration must be a regular directory")
    info = object_from(read_file(registered / "plan.json", study_plan.MAX_PLAN).decode(), "plan")
    if not isinstance(info.get("systems"), list) or not all(isinstance(s, dict) for s in info["systems"]):
        raise ValueError("expected planned systems")
    _check_development(study, info["systems"], suite.parent)
    if body != encoded(contract(study, pairs, raw, pin, _fixture(info))) + b"\n":
        raise ValueError("different source, declared controls or protocol")
    return lock, study, pairs


def check(table, folder, expected, *, development=()):
    with TemporaryDirectory() as work:
        suite = Path(work) / "suite"
        lock, _, _ = _prepared(table, folder, expected, suite)
        receipt = fresh_study.verify(suite, folder / "registration", lock["registration_sha256"],
                                     extra=development)
        if "language_pairs" not in receipt:
            raise ValueError("the CS/EN matches must be registered prospectively")
        return lock, receipt


def score(table, folder, expected, submissions, out, *, development=(), inspect_language=None):
    if not submissions:
        raise ValueError("scoring requires the registered submissions")
    separate(out, (table, folder, *submissions, *development))
    for path in submissions:
        separate(path, (table, folder, *development))
    with _new_output(out) as staged, TemporaryDirectory() as work:
        suite = Path(work) / "suite"
        lock, study, pairs = _prepared(table, folder, expected, suite)
        # Read each untrusted data submission once. Both analyses consume the same canonical bytes.
        runs = [Submission.load(study.packet, path) for path in submissions]
        copies = []
        for i, run in enumerate(runs, 1):
            location = Path(work) / f"reader-{i}"
            location.mkdir()
            run.write(location)
            copies.append(location)
        report = fresh_study.verify(suite, folder / "registration", lock["registration_sha256"],
                                    extra=development, submissions=copies, out=staged / "standard", html=True)
        if "language_pairs" not in report:
            raise ValueError("the CS/EN matches must be registered prospectively")
        data = value_probe_report.write(staged, study, pairs, runs, report, expected, practice=lock["fixture"])
        (staged / NAME).write_bytes(encoded(lock) + b"\n")
        if inspect_language is not None:
            from . import value_inspect
            value_inspect.write(study, pairs, runs, staged, data, inspect_language)
    return data


def demo(out, table=None, *, inspect_language=None, fixture_date=None):
    """Make a self-contained rule rehearsal. Keep it outside future independent evaluations."""
    if table is not None:
        separate(out, (table,))
    with _new_output(out) as work:
        source = work / ("fictional.csv" if table is None else "practice.csv")
        folder = work / "plan"
        source.write_bytes(value_probe_demo.TABLE if table is None else read_file(table))
        pin, _ = plan(source, value_probe_demo.systems(), folder)
        (work / "PLAN-SHA256.txt").write_text(pin + "\n", encoding="ascii")
        packet = Requests.load(folder / "registration/reader-1/Reader.zip")
        # A rehearsal is development data. Retain the source suite for future overlap screening.
        practiced, _ = value_cases.build(read_file(source), work / "practice-suite")
        if practiced.packet.sha256 != packet.sha256:
            raise ValueError("the practice data no longer match the operator packet")
        submissions = []
        for i, run in enumerate(value_probe_demo.responses(packet, fixture_date=fixture_date), 1):
            location = work / f"reader-{i}"
            location.mkdir()
            run.write(location)
            submissions.append(location)
        data = score(source, folder, pin, submissions, work / "report", inspect_language=inspect_language)
        first, second = [x["by_status"]["answer"] for x in data["readers"]]
        if (not data["practice"] or first["pass_all"] != first["groups"]
                or second["follows_excluded"] != second["groups"]
                or second["unstable"] or first["unavailable"] or second["unavailable"]):
            raise ValueError("the software fixture no longer reproduces the intended contrast")
    return data


def gate(data, *, fail_on_follow=False, fail_on_loss=False, require_stable=False,
         fail_on_unsupported=False, require_exact=False):
    for reader in data["readers"]:
        a = reader["by_status"]["answer"]
        overall = reader["all"]
        if ((fail_on_follow and a["follows_excluded"]) or (fail_on_loss and a["lost"])
                or (fail_on_unsupported and overall["unknown_or_conflict_number"])
                or (require_exact and reader["strict_passed"] != reader["questions"])
                or (require_stable and (overall["unstable"] or overall["unavailable"]))):
            return 1
    return 0


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cmds = cli.add_subparsers(dest="action", required=True)
    for name, description in (
            ("demo", "exercise two software rules on the fictional CSV or your own development data"),
            ("prepare", "make a separate review sheet and an evaluator suite without starting any reader"),
            ("plan", "register readers, controls and exposure before collecting responses"),
            ("check", "verify the registered plan, assignments and source table"),
            ("score", "check registered replies and write strict and diagnostic results")):
        sub = cmds.add_parser(name, help=description, allow_abbrev=False)
        sub.add_argument("--table", required=name != "demo", type=Path,
                         help="trusted CSV for the simulations. The demo copies it to the private output")
        if name == "prepare":
            sub.add_argument("--lang", choices=("cs", "en"), default="en", help="initial review sheet language")
        if name in ("plan", "check", "score"):
            sub.add_argument("--disjoint-from", action="append", default=[], type=Path, help="additional development suite")
        if name == "plan":
            sub.add_argument("--system", action="append", required=True, type=Path, help="prospective system JSON")
            sub.add_argument("--key-review", type=Path, help="require an exact match to the reviewer's saved JSON")
        if name in ("check", "score"):
            sub.add_argument("--plan", type=Path, required=True, help="private value plan directory")
            sub.add_argument("--sha256", required=True, help="independently saved value-plan SHA-256")
        if name == "score":
            sub.add_argument("--run", type=Path, action="append", required=True, help="submission in planned order")
        if name != "check":
            sub.add_argument("--out", type=Path, required=True, help="new directory outside input paths")
        if name in ("demo", "score"):
            sub.add_argument("--inspect", choices=("cs", "en"), help="include a private interactive view with the key and raw replies")
            sub.add_argument("--fail-on-unsupported", action="store_true", help="exit 1 for any valid number on a conflict or missing name")
            sub.add_argument("--require-exact", action="store_true", help="exit 1 on any failed request, including unusable attempts")
            sub.add_argument("--fail-on-follow", action="store_true", help="exit 1 for repeated excluded-value matches")
            sub.add_argument("--fail-on-loss", action="store_true", help="exit 1 for any replicated lookup loss")
            sub.add_argument("--require-stable", action="store_true", help="exit 1 on any unusable or variable repeat")
    args = cli.parse_args(argv)
    try:
        if args.action == "prepare":
            prepared = prepare(args.table, args.out, lang=args.lang)
            print("Reviewer sheet SHA-256", prepared["sheet_sha256"])
            print(prepared["questions"], "questions. Requests SHA-256", prepared["requests_sha256"])
            print("Only Review.html is for the reviewer. The suite contains the answer key.")
            return 0
        if args.action == "plan":
            separate(args.out, args.system)
            systems = [study_plan.system_file(p) for p in args.system]
            pin, receipt = plan(args.table, systems, args.out, development=args.disjoint_from, key_review=args.key_review)
            print("Private value-plan SHA-256", pin)
            print(receipt["questions"], "simulated prompts. Keep the plan and controls private.")
            for reader, value in receipt["assignment_sha256"].items():
                print("assignment", reader, value)
            return 0
        if args.action == "check":
            lock, _ = check(args.table, args.plan, args.sha256, development=args.disjoint_from)
            print("Rebuilt and verified", lock["questions"], "requests in", lock["comparisons"], "groups.")
            return 0
        if args.action == "demo":
            data = demo(args.out, args.table, inspect_language=args.inspect)
            print("Two scripted software fixtures. No learned model used.")
            report = args.out / "report"
        else:
            data = score(args.table, args.plan, args.sha256, args.run, args.out, development=args.disjoint_from,
                         inspect_language=args.inspect)
            report = args.out
        for reader in data["readers"]:
            a = reader["by_status"]["answer"]
            print(f"Reader {reader['reader']} | {reader['strict_passed']}/{reader['questions']} exact | "
                  f"{a['lost']}/{a['groups']} lookup losses | {a['follows_excluded']} follow the excluded value")
        print("Saved", report / "VALUES.md")
        if args.inspect:
            print("Private inspection with answer key and original returns", report / "Inspect.html")
        return gate(data, fail_on_follow=args.fail_on_follow, fail_on_loss=args.fail_on_loss,
                    require_stable=args.require_stable, fail_on_unsupported=args.fail_on_unsupported,
                    require_exact=args.require_exact)
    except (OSError, KeyError, ValueError, TypeError, csv.Error) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
