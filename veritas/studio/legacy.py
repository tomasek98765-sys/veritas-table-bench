"""Recheck a 1.x save with its original rules, preserving every input byte for independent recovery."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path

from veritas.protocol import object_from
from veritas.world import SCHEMA, guided, results, trial
from veritas.world.engine import MAX_SAVE
from veritas.world.trial_cli import deliver

from . import projects, tables
from .contracts import Invalid, check, digest
from .kit import file_bytes

RECEIPT = "veritas-recovery-v1"
SCHEMAS = (SCHEMA, guided.SCHEMA, guided.V2, trial.SCHEMA)


def draft(rows):
    """Make one editable lookup. Keep all identifiers, labels, decimal strings and units exact."""
    c = tables.task([tables.row(r["id"], r["label"], r["value"], r["unit"]) for r in rows],
                    name="recovered", selector="id", match=rows[0]["id"], op="lookup", proof="one",
                    on_missing="report", on_conflict="report")
    return projects.project(c)


def inspect(data):
    """No imported grades, prompt text, paths or names in the diagnostic receipt."""
    check(type(data) is bytes and 0 < len(data) <= MAX_SAVE, "expected a 1.x save up to 12 MiB")
    try:
        schema = object_from(data.decode("utf8"), "1.x project").get("schema")
        check(schema in SCHEMAS, "use a 1.x workspace, guided test or prompt trial")
        if schema == SCHEMA:
            project, sources = results.restore(data)
            assessed = results.report(project, sources)["runs"]
            recorded = [len(project.cases)] * len(sources)
        else:
            if schema == trial.SCHEMA:
                plan, runs = trial.restore(data)
                project = plan.base
                replay = trial.evaluate
            else:
                project, _, runs = guided.restore(data)
                replay = guided.evaluate
            recorded = [len(r["replies"]) for r in runs]
            assessed = replay(data)[1]["runs"] if all(n == len(project.cases) for n in recorded) else None
        try:
            project_copy = draft(project.rows)
        except Invalid:
            project_copy = None
        summary = dict(schema=RECEIPT, original_sha256=sha256(data).hexdigest(),
                       original_schema=schema, original_bytes=len(data), rows=len(project.rows),
                       questions=len(project.cases), languages=project.codes,
                       progress=recorded,
                       passed=[r["summary"]["passed"] for r in assessed] if assessed is not None else None,
                       draft_sha256=digest(project_copy) if project_copy is not None else None)
        return summary, project_copy
    except (AttributeError, IndexError, KeyError, TypeError, RecursionError, UnicodeError, ValueError,
            OverflowError) as exc:
        raise Invalid("unsupported or inconsistent 1.x save") from exc


def recover(data):
    """Preserve the exact original even when 2.0 cannot represent a 1.x field without loss."""
    summary, new = inspect(data)
    files = {"original.json": data, "recovery.json": file_bytes(summary)}
    if new is not None:
        files["studio.json"] = file_bytes(new)
    return files


def register(sub):
    cmd = sub.add_parser("recover", help="verify a private 1.x workspace or test and preserve the original",
                         allow_abbrev=False)
    cmd.add_argument("save", type=Path)
    cmd.add_argument("--out", type=Path, required=True, help="new PRIVATE recovery directory")


def handle(args):
    p = args.save
    check(not p.is_symlink() and p.is_file(), "expected a regular 1.x save")
    with p.open("rb") as stream:
        files = recover(stream.read(MAX_SAVE+1))
    deliver(args.out, files)
    print(json.dumps({"recovered": True, "editable_copy": "studio.json" in files,
                      "original_sha256": sha256(files["original.json"]).hexdigest()}))
    return 0
