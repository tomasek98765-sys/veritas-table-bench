"""Reconstruct Tables-576, verify both archived runs and optionally repeat local inference."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess

from veritas.cli import _new_output
from veritas.protocol import digest, encoded
from veritas.study_review import write_review
from veritas.submission import Submission
from veritas.territories import INDEX as TERRITORIES_INDEX
from . import audit_tables, study_run, table_evidence, table_results
from .package_release import reader_download
from .registered_tables import ARCHIVE, OUTPUTS, PLAN, prepare
from .reproduce_study import _require, _verify_reader

# Never read a path from a contributor. These small manifests were frozen with
# the project. Check each manifest before using any of its relative filenames.
RECORDS = {
    "PLAN.sha256": "12752815cd8efd0b92b3eb5e0fbca5d431fac08b2979677574c0f6b089a57bd6",
    "RUNS.sha256": "911d0681d6118f441f9d1f57380a18e98d4e64395fad4d3d55c0f29ecbc5d0f8",
    "RESULTS.sha256": "f323000677b4a111f4d2a6d9632e0881abc594c1b8041d472b7b0a6492335a91",
}


def _check_archive():
    for name, expected in RECORDS.items():
        raw = (ARCHIVE / name).read_bytes()
        _require(digest(raw) == expected, f"different archived {name}")
        for line in raw.decode("ascii").splitlines():
            checksum, relative = line.split("  ")
            _require(digest((ARCHIVE / relative).read_bytes()) == checksum, f"changed {relative}")
    blob = (ARCHIVE / "tables-plan.json").read_bytes()
    _require(digest(blob) == PLAN, "different original Tables-576 plan")
    for method, expected in json.loads(blob)["method_sha256"].items():
        _require(digest(Path(__file__).with_name(method + ".py").read_bytes()) == expected,
                 f"changed Tables-576 method in {method}")
    audit_tables.audit(ARCHIVE)


def _verify_scores(report, standard, cases):
    historical = json.loads((ARCHIVE / "tables.json").read_bytes())
    original = json.loads((ARCHIVE / "study.json").read_bytes())
    plan = original.pop("plan")
    _require(plan["sha256"] == PLAN and plan["expected_digest_supplied"] is True
             and historical.pop("plan") == plan and encoded(report) == encoded(historical),
             "the six-version scores differ from the original")
    exposure = standard["exposure_check"]
    _require(exposure.get("archive") == "tables-576" and exposure["status"] == "archived_replay",
             "expected exact Tables-576 first attempts")
    first = original.pop("exposure_check")
    _require(first.pop("status") == "no_known_overlap" and original.pop("version") == "0.3.0rc4",
             "wrong original evaluator or recorded exposure")
    # The later public pilot adds an overlap check that rc4 could not have run.
    field = "checked_territories_index_sha256"
    _require(exposure.get(field) == TERRITORIES_INDEX, "missing Territories-80 exposure check")
    shared = {k: v for k, v in exposure.items() if k not in ("archive", "status", field)}
    _require(encoded(shared) == encoded(first), "different task hashes or run metadata")
    current = {k: v for k, v in standard.items() if k not in ("version", "exposure_check")}
    _require(encoded(current) == encoded(original), "the per-request scores differ from the original")
    checksum = digest(b"".join(encoded(row) + b"\n" for row in cases)) + "  cases.jsonl\n"
    _require(checksum.encode() == (ARCHIVE / "CASES.sha256").read_bytes(), "a case verdict changed")


def reproduce(out: Path, *, rerun: bool = False) -> dict:
    _check_archive()
    with _new_output(out) as folder:
        study, families = prepare(folder / "draw")
        packet = folder / "draw/packet"
        table_evidence.export(study, families, folder / "evidence")
        for name in ("tables.csv", "questions.csv", "instructions-en.txt", "instructions-cs.txt"):
            _require((folder / "evidence" / name).read_bytes() == (ARCHIVE / "evidence" / name).read_bytes(),
                     f"the generated {name} differs from the original")
        runs = []
        for name in study_run.READERS:
            run = Submission.load(study.packet, ARCHIVE / name)
            _verify_reader(name, packet, run, record=ARCHIVE)
            _require(digest(run.bytes()) == OUTPUTS[name], "different first attempt")
            runs.append(run)
        report, standard, cases = table_results.evaluate(study, families, runs)
        _verify_scores(report, standard, cases)
        # Preserve a distinction between checking an archived plan and
        # registering a new run on public data.
        report["original_plan_sha256"] = standard["original_plan_sha256"] = PLAN
        table_results.write(folder, report, standard, cases)
        task = reader_download(packet, folder / "Tables-576.zip", 576)
        write_review(folder, study, runs, standard, cases, None, None, table_versions=report, table_task=task)
        if rerun:
            study_run.run(packet, folder / "rerun", exposure="public")
            for name in study_run.READERS:
                actual = Submission.load(study.packet, folder / "rerun" / name)
                _require(actual.system["exposure"] == "public" and digest(actual.bytes()) == OUTPUTS[name],
                         f"fresh {name} responses differ from the archive")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new folder for evaluator files and key-free packet")
    parser.add_argument("--rerun", action="store_true", help="repeat both public runs and compare all 1,152 replies")
    args = parser.parse_args()
    try:
        result = reproduce(args.out, rerun=args.rerun)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print("Verified the archived plan, all 576 requests, 96 groups and both first attempts.")
    if args.rerun:
        print("All 1,152 fresh replies match the archived bytes. This is a public replication.")
    for name, row in zip(study_run.READERS, result["runs"], strict=True):
        item = row["counts"]
        print(f"{name} | {item['all_six']}/96 all six | {item['passed']}/576 exact | "
              f"{item['unsupported']}/384 unsupported")
    print(args.out / "TABLES.md")
    print(args.out / "review.html")


if __name__ == "__main__":
    main()
