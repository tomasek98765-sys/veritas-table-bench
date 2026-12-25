"""Record or score a six-table comparison with a separately saved digest. No network or inference."""

from __future__ import annotations

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas.cli import _new_output
from veritas.protocol import Study, digest, encoded, read_file, suites
from veritas import study_plan
from veritas.submission import Submission
from . import table_changes, table_design, table_results

SCHEMA = "veritas-table-versions-plan-v1"


def _check(study: Study, families: list[dict], systems: list[dict]) -> dict:
    # Use the ordinary comparability and disclosure checks. This protocol's
    # primary measure requires six exact passes for a single literal question.
    plan = study_plan.create(study, systems, [Study.create(suites("all")).references_sha256], None)
    primary = plan.pop("primary")
    del plan["required_wordings"]
    index = table_design.groups(study, families)
    methods = {}
    for module in ("table_changes", "table_design", "table_results", "table_trial"):
        methods[module] = digest(Path(__file__).with_name(module + ".py").read_bytes())
    return dict(plan, schema=SCHEMA, primary=table_results.PRIMARY, request_measure=primary,
                groups=len(index), design_sha256=digest(encoded(families) + b"\n"),
                groups_sha256=digest(encoded(index) + b"\n"), method_sha256=methods)


def load(source: Path) -> tuple[Study, list[dict]]:
    """Regenerate the requested draw from a local seed. Do not trust a submitted family index."""
    blob = read_file(source / "seed.txt", 64)
    seed = blob.decode("ascii").removesuffix("\n")
    with TemporaryDirectory() as tmp:
        original = Path(tmp) / "draw"
        rebuilt, families = table_changes.draw(original, seed)
        for entry in ("seed.txt", "recipe.csv", "families.json"):
            if read_file(source / entry) != (original / entry).read_bytes():
                raise ValueError(f"{entry} differs from the generated draw")
    actual = Study.create(suites(str(source / "suite")))
    if actual.references_sha256 != rebuilt.references_sha256 or actual.packet.sha256 != rebuilt.packet.sha256:
        raise ValueError("the draw does not match the supplied seed")
    actual.verify(source / "packet")
    return actual, families


def plan(study: Study, families: list[dict], systems: list[dict], out: Path) -> str:
    data = encoded(_check(study, families, systems)) + b"\n"
    if len(data) > study_plan.MAX_PLAN:
        raise ValueError("plan exceeds 1 MiB")
    with _new_output(out) as folder:
        (folder / "tables-plan.json").write_bytes(data)
    return digest(data)


def compare(study: Study, families: list[dict], runs: list[Submission], path: Path, expected: str,
            out: Path, html: bool = False) -> dict:
    data = read_file(path, study_plan.MAX_PLAN)
    if digest(data) != expected:
        raise ValueError("table plan SHA-256 differs from the separately supplied digest")
    # Rebuild exclusively from trusted evaluator inputs and validated declarations.
    if data != encoded(_check(study, families, [run.system for run in runs])) + b"\n":
        raise ValueError("table plan differs from the task, methods, readers, settings or order")
    result, standard, cases = table_results.evaluate(study, families, runs)
    receipt = {"schema": SCHEMA, "sha256": expected, "expected_digest_supplied": True}
    result["plan"] = standard["plan"] = receipt
    standard["checked_development_sha256"] = [Study.create(suites("all")).references_sha256]
    with _new_output(out) as folder:
        table_results.write(folder, result, standard, cases)
        if html:
            from veritas.study_review import write_review
            write_review(folder, study, runs, standard, cases, None, None)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("plan", "score"):
        cmd = commands.add_parser(action)
        cmd.add_argument("--draw", type=Path, required=True, help="local evaluator directory from tools.table_changes")
        cmd.add_argument("--out", type=Path, required=True, help="new folder outside the draw and submissions")
        if action == "plan":
            cmd.add_argument("--system", type=Path, required=True, action="append", help="system JSON, in reader order")
        else:
            cmd.add_argument("--run", type=Path, required=True, action="append", help="complete two-file submission")
            cmd.add_argument("--plan", type=Path, required=True, help="original tables-plan.json")
            cmd.add_argument("--plan-sha256", required=True, help="separately saved plan hash")
            cmd.add_argument("--html", action="store_true", help="also write the offline evaluator review with answers")
    args = parser.parse_args()
    try:
        for source in (args.draw, *getattr(args, "run", [])):
            if args.out.resolve().is_relative_to(source.resolve()):
                raise ValueError("choose a destination outside the draw and submissions")
        study, families = load(args.draw)
        if args.action == "plan":
            readers = [study_plan.system_file(path) for path in args.system]
            saved = plan(study, families, readers, args.out)
            print(f"Primary measure · {table_results.PRIMARY} · 96 questions")
            print("Save this digest separately before the first reply.")
            print(f"Table plan SHA-256 {saved}")
        else:
            runs = [Submission.load(study.packet, path) for path in args.run]
            result = compare(study, families, runs, args.plan, args.plan_sha256, args.out, args.html)
            for number, run in enumerate(result["runs"], 1):
                counts = run["counts"]
                print(f"Reader {number} | {counts['all_six']}/96 all six | {counts['passed']}/576 exact | "
                      f"{counts['unsupported']}/384 unsupported")
            print(args.out / "TABLES.md")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
