"""Bind a prospective comparison to exact requests, references and declared readers."""

from __future__ import annotations

import csv
from importlib.resources import files
import json
from pathlib import Path

from . import __version__
from .protocol import (PROTOCOL, Study, check_separation, digest, encoded, object_from,
                       overlap_identity, overlap_text, read_file, row_and_query_identities, suites)
from .submission import Submission, check_conditions, validate_system

SCHEMA = "veritas-study-plan-v1"
MAX_PLAN = 1024 * 1024
DEPOTS_INDEX = "9d338f9bdf45cb3b643136f7e140c0501cc5f0595b4464182cd16ee1a2f805ab"
DEPOTS_QUESTIONS = "fa2cd1c93c0682b5b7b16566afe7a591c7162755c03039c2dc1071da9fa8d9ee"
# The two archived tasks are now available with their first responses. The
# original unseen classification remains part of the historical record.
FIRST_PACKET = "4173ad666c897fcf476b72aa3f373b28700177af64be88715257213cb5042586"
FIRST_REFERENCES = "58b9ae7628c84e44496dbe189587aa134f50e35d57b078b8bba66eb1cc90eabb"
# Canonical manifests bind the two original first attempts, including all
# response bytes. An identical copy is always identified as a historical replay.
FIRST_RUNS = {
    "7c553062c539b129cccf27e879471a4b217e05f07a52133b5187c362646b6fb1",
    "50e5f7b6a3ee434fb6a80be5da756a96d7b6186a0da635c965c7e1cb3f8c1eef",
}
ARCHIVED = {
    FIRST_PACKET,
    "0f89342783508c563b5bec89c039522c9173818857aa1aab77a622641a4fb552",
}
EXPOSURE_NOTES = {
    "archived_replay": (
        "Historical replay of Depots-864. The recorded unseen label applies only to the original test. "
        "These questions are now public.",
        "Historické opakování Depots-864. Označení unseen platí jen pro původní test. Otázky jsou nyní veřejné.",
    ),
    "no_known_overlap": (
        "No known overlap. The development and Depots checks found no repeated questions or ID/name pairs. "
        "Prior exposure and independence still need human review.",
        "V sadách pro vývoj a ve veřejných záznamech z dep nebyly nalezeny stejné otázky ani dvojice kódů a názvů. "
        "Předchozí znalost dat a nezávislost musí ověřit člověk.",
    ),
}


def _spec(system: dict) -> dict:
    validate_system(system, planning=True)
    return {key: value for key, value in system.items() if key != "date"}


def system_file(path: Path) -> dict:
    return _spec(object_from(read_file(path, 16384).decode(), "planned system"))


def depot_questions() -> set[str]:
    """Read exactly the public evidence CSV used for the six-wording comparison."""
    package = Path(__file__).resolve().parent
    folder = (package / "_depots" if (package / "_suites").is_dir()
              else package.parent / "examples" / "study" / "evidence")
    data = read_file(folder / "queries.csv", 1024 * 1024)
    if digest(data) != DEPOTS_QUESTIONS:
        raise ValueError("different archived Depots questions")
    fields = ("direct", "earlier-code", "later-name", "replacement", "full-name", "other-record")
    return {overlap_text(row[field]) for row in csv.DictReader(data.decode().splitlines()) for field in fields}


def _check_depots(study: Study) -> None:
    """Reject partial reuse too, including absent terms now present as table rows."""
    if study.packet.sha256 in ARCHIVED:
        raise ValueError("the archived Depots packets are already public")
    data = files("veritas").joinpath("depots-index.csv").read_bytes()
    if digest(data) != DEPOTS_INDEX:
        raise ValueError("different archived Depots lookup index")
    known = {overlap_identity(row) for row in csv.DictReader(data.decode().splitlines())}
    if known & row_and_query_identities(study.collection):
        raise ValueError("the unseen task reuses an archived Depots row or query identity")
    questions = depot_questions()
    if any(overlap_text(q["question"]) in questions for s in study.collection.values() for q in s.questions):
        raise ValueError("the unseen task reuses archived Depots question text")


def _screen_public(study: Study, *, replay: bool = False) -> str:
    if not replay:
        _check_depots(study)
    public = suites("all")
    check_separation(study.collection, public)
    return Study.create(public).references_sha256


def check_exposure(study: Study, runs: list[Submission]) -> dict | None:
    """Check an unseen declaration on comparable runs, with or without a plan."""
    if not runs or runs[0].system["exposure"] != "unseen":
        return None
    hashes = [digest(encoded(run.manifest(run.bytes())) + b"\n") for run in runs]
    replay = (study.packet.sha256 == FIRST_PACKET and study.references_sha256 == FIRST_REFERENCES
              and all(value in FIRST_RUNS for value in hashes))
    checked = _screen_public(study, replay=replay)
    receipt = {
        "status": "archived_replay" if replay else "no_known_overlap",
        "requires_human_review": True, "run_sha256": hashes,
        "requests_sha256": study.packet.sha256, "references_sha256": study.references_sha256,
        "checked_development_sha256": [checked],
    }
    if not replay:
        receipt["checked_depots_index_sha256"] = DEPOTS_INDEX
        receipt["checked_depots_questions_sha256"] = DEPOTS_QUESTIONS
    return receipt


def create(study: Study, systems: list[dict], development: list[str], required: int | None) -> dict:
    if type(systems) is not list or not systems:
        raise ValueError("a study plan needs at least one reader")
    if required is not None:
        from .wordings import group_requests

        group_requests(study, required)
    readers = [_spec(system) for system in systems]
    check_conditions(readers, require_known=True)
    if len({encoded(system) for system in readers}) != len(readers):
        raise ValueError("duplicate reader in the study plan")
    checked = set(development)
    if readers[0]["exposure"] == "unseen":
        checked.add(_screen_public(study))
    plan = {
        "schema": SCHEMA, "version": __version__, "protocol": PROTOCOL,
        "primary": "exact_on_all_requests", "baseline": 1,
        "requests_sha256": study.packet.sha256, "references_sha256": study.references_sha256,
        "questions": len(study.packet.records), "checked_development_sha256": sorted(checked),
        "required_wordings": required, "systems": readers,
    }
    if readers[0]["exposure"] == "unseen":
        plan["checked_depots_index_sha256"] = DEPOTS_INDEX
        plan["checked_depots_questions_sha256"] = DEPOTS_QUESTIONS
    return plan


def write(folder: Path, plan: dict) -> str:
    blob = encoded(plan) + b"\n"
    if len(blob) > MAX_PLAN:
        raise ValueError("study plan exceeds 1 MiB")
    fingerprint = digest(blob)
    (folder / "plan.json").write_bytes(blob)
    lines = ["# Veritas study plan", "",
             "Record the SHA-256 value below in a trusted location before collecting replies. "
             "This file alone cannot establish timing, independence or prior exposure.", "",
             f"Plan SHA-256  `{fingerprint}`", "",
             f"Veritas {plan['version']} · {plan['protocol']} · {plan['questions']} requests", "",
             "The primary score is exact passes over every request. A pass requires the correct decision, "
             "all required citations and the exact value and unit where applicable. Unusable replies count as "
             "failures. Compare each later reader with reader 1.", "",
             "Each reader gets the same single user message in a fresh context, one attempt, no extra instructions, "
             "tools or edits. Save all attempts, including failures. Declare the actual date on collection.", "",
             f"Requests SHA-256  `{plan['requests_sha256']}`", "",
             f"References SHA-256  `{plan['references_sha256']}`", ""]
    if plan["required_wordings"]:
        lines.extend([f"Required wordings per query and language · {plan['required_wordings']}", ""])
    for fingerprint_checked in plan["checked_development_sha256"]:
        lines.extend([f"Checked development references SHA-256  `{fingerprint_checked}`", ""])
    if "checked_depots_index_sha256" in plan:
        lines.extend([f"Checked archived Depots ID and name combinations SHA-256  `{DEPOTS_INDEX}`", ""])
        lines.extend([f"Checked all 5,184 Depots questions from queries.csv SHA-256  `{DEPOTS_QUESTIONS}`", ""])
    if not plan["checked_development_sha256"]:
        lines.extend(["No development set was checked for exact overlap.", ""])
    for i, system in enumerate(plan["systems"], 1):
        lines.extend([f"## Reader {i}", "", "~~~json",
                      json.dumps(system, ensure_ascii=False, sort_keys=True, indent=2), "~~~", ""])
    (folder / "PLAN.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return fingerprint


def verify(path: Path, expected: str | None, study: Study, development: list[str],
           required: int | None, runs: list[Submission]) -> tuple[dict, list[str]]:
    """Rebuild the exact document locally. Never follow paths supplied by a plan."""
    blob = read_file(path, MAX_PLAN)
    fingerprint = digest(blob)
    if expected is not None and expected != fingerprint:
        raise ValueError("plan SHA-256 differs from the expected value")
    data = object_from(blob.decode(), "plan.json")
    plan = create(study, data.get("systems"), development, required)
    if blob != encoded(plan) + b"\n":
        raise ValueError("plan differs from the trusted task, evaluator, development checks or required wordings")
    if runs:
        if len(runs) != len(plan["systems"]):
            raise ValueError("provide every planned reader once and in the original order")
        for index, (run, spec) in enumerate(zip(runs, plan["systems"], strict=True), 1):
            if encoded(_spec(run.system)) != encoded(spec):
                raise ValueError(f"run {index} differs from its planned identity, exposure, settings or position")
    receipt = {"schema": SCHEMA, "sha256": fingerprint, "expected_digest_supplied": expected is not None}
    return receipt, plan["checked_development_sha256"]
