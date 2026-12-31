"""Export a development assignment or validate a private measurement against its pinned conditions."""
from __future__ import annotations

import json
from pathlib import Path

from veritas.world.trial_cli import deliver

from . import catalog, model_cli, sessions
from .contracts import CASE, canonical, check, digest, read
from .kit import file_bytes
from .reports import exit_code, share

COMMANDS = ("catalog", "verify-catalog")


def register(sub):
    cmd = sub.add_parser("catalog", help="export a known development question with its answer kept separate",
                         allow_abbrev=False)
    cmd.add_argument("assignment", help="case ID, e.g. cite-0100 or act-0890")
    cmd.add_argument("--out", type=Path, required=True, help="new operator directory")
    cmd = sub.add_parser("verify-catalog", help="check the assigned case and tool conditions in an existing run",
                         allow_abbrev=False)
    cmd.add_argument("assignment")
    cmd.add_argument("run", type=Path)


def export(name):
    item = catalog.get(name)
    c = item["task"]
    key = catalog.answer(item)
    # This config supplies no custom instruction. No model or adapter is constructed.
    initial = sessions.messages(c, sessions.settings("fixture", "preview", "offline"))
    record = dict(schema="veritas-assignment-v1", collection_sha256=catalog.COLLECTION,
                  exposure="development", domain=item["domain"], id=name, case_sha256=digest(c),
                  initial_sha256=digest(initial), controls=item["controls"], sources=item["sources"], key=key)
    return {
        "reader/messages.json": canonical(initial)+b"\n",
        "operator/assignment.json": file_bytes(record),
        "operator/case.json": file_bytes(c),
        "CREDIT.txt": catalog.credit().encode("utf-8"),
    }


def verify(name, folder):
    item = catalog.get(name)
    results = model_cli.verify_run(folder)
    c = read(folder/"case.json", CASE)
    plan = read(folder/"plan.json", model_cli.PLAN)
    check(canonical(c) == canonical(item["task"]), "run used another assignment")
    check(canonical(plan["controls"]) == canonical(item["controls"]), "different simulator conditions")
    return dict(schema="veritas-collection-run-v1", collection_sha256=catalog.COLLECTION,
                assignment=name, exposure="development", engine=plan["config"]["engine"],
                custom_instruction=bool(plan["config"]["instruction"]), plan_sha256=digest(plan),
                first=share(results[:1]), attempts=share(results))


def handle(args):
    if args.command == "catalog":
        deliver(args.out, export(args.assignment))
        print("Development question saved. Give the reader only the messages in reader/messages.json.")
        return 0
    report = verify(args.assignment, args.run)
    print(json.dumps(report, sort_keys=True))
    return exit_code(report["attempts"])
