"""Build private table cases and replay bound answers, with optional manual import."""

from __future__ import annotations

import json
from pathlib import Path

from veritas.world.trial_cli import deliver

from . import tables
from .contracts import CASE, MAX_BYTES, check, read
from .projects import manual, restore
from .kit import file_bytes
from .reference import verified
from .reports import exit_code, files, share
from .sources import FIELDS, default_mapping, parse_csv, project

COMMANDS = ("table", "inspect", "assess", "project")
SEPARATORS = {"auto": None, "comma": ",", "semicolon": ";", "tab": "\t"}


def register(sub):
    cmd = sub.add_parser("table", help="author a table task from UTF-8 CSV", allow_abbrev=False)
    cmd.add_argument("csv", type=Path)
    cmd.add_argument("--separator", choices=SEPARATORS, default="auto")
    cmd.add_argument("--comma", action="store_true", help="decimal comma in the numeric column")
    cmd.add_argument("--constant", help="constant unit in place of a unit column")
    for role in FIELDS:
        cmd.add_argument("--" + role + "-column", help=f"header for {role}, empty to disable mapping")
    cmd.add_argument("--links", type=Path, help="mapping CSV with header id,key,label for a join")
    cmd.add_argument("--op", choices=tables.OPS, default="lookup")
    cmd.add_argument("--selector", choices=tables.SELECTORS, default="all")
    cmd.add_argument("--match", help="exact selection text, omit for all")
    cmd.add_argument("--as-of", help="date of the question, YYYY-MM-DD")
    cmd.add_argument("--except-on", action="append", metavar="ID=YYYY-MM-DD",
                     help="ignore a data row on this date, once per row, requires --as-of")
    cmd.add_argument("--proof", choices=("one", "all"), default="all")
    for flag in ("missing", "conflict"):
        cmd.add_argument("--on-" + flag, choices=("block", "report"), default="block")
    for flag in ("allow", "exclude"):
        cmd.add_argument("--" + flag, action="append", help=flag + " a citation ID, repeat to add more")
    cmd.add_argument("--out", type=Path, required=True, help="new PRIVATE directory")
    cmd = sub.add_parser("inspect", help="check a saved table case and separate the key and input",
                         allow_abbrev=False)
    cmd.add_argument("task", type=Path)
    cmd.add_argument("--out", type=Path, required=True, help="new PRIVATE directory")
    cmd = sub.add_parser("project", help="restore a browser project and recompute each verdict",
                         allow_abbrev=False)
    cmd.add_argument("project", type=Path)
    cmd.add_argument("--out", type=Path, help="new directory for share-safe summary, JUnit and HTML")
    cmd = sub.add_parser("assess", help="replay table responses against the same case",
                         allow_abbrev=False)
    cmd.add_argument("task", type=Path)
    cmd.add_argument("answers", nargs="+", type=Path)
    cmd.add_argument("--manual", action="store_true", help="accept bare, unbound JSON as manual input")
    cmd.add_argument("--out", type=Path, help="new directory for share-safe summary, JUnit and HTML")
    cmd.add_argument("--private-out", type=Path, help="new directory for task and individual results")


def data(path):
    check(not path.is_symlink() and path.is_file(), "expected a regular file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    check(len(raw) <= MAX_BYTES, "input exceeds size limit")
    return raw


def author(args):
    sheet = parse_csv(data(args.csv), SEPARATORS[args.separator])
    mapping = default_mapping(sheet)
    for k in FIELDS:
        value = getattr(args, k + "_column")
        if value is not None:
            mapping[k] = value or None
    if args.constant is not None:
        check(not args.unit_column, "choose either a unit column or a fixed unit")
        mapping["unit"] = None
    rows = project(sheet, mapping, fixed_unit=args.constant, comma=args.comma)
    by_id = {r["id"]: r for r in rows}
    for spec in args.except_on or ():
        key, sep, day = spec.partition("=")
        check(sep and key in by_id and "except_on" not in by_id[key],
              "expected one ID=YYYY-MM-DD exception per existing data row")
        by_id[key]["except_on"] = day
    links = []
    if args.links:
        link_sheet = parse_csv(data(args.links))
        links = project(link_sheet, {"id": "id", "label": "label", "key": "key"}, links=True)
    return tables.task(rows, op=args.op, selector=args.selector, match=args.match, proof=args.proof,
                       on_missing=args.on_missing, on_conflict=args.on_conflict, allow=args.allow,
                       exclude=args.exclude or [], links=links, as_of=args.as_of)


def separate(case):
    key = verified(case)
    parts = {"case.json": file_bytes(case), "key.json": file_bytes(key)}
    if key["state"] == "ready":
        parts["reader/task.json"] = file_bytes(tables.reader(case))
        parts["check/reference.json"] = file_bytes(tables.response(case, tables.solution(case), "scripted"))
    return key, parts


def distinct(private, public):
    if private and public:
        a, b = private.resolve(), public.resolve()
        check(not (a.is_relative_to(b) or b.is_relative_to(a)),
              "keep private outputs outside the share directory")


def replay(case, args):
    distinct(args.private_out, args.out)
    check(1 <= len(args.answers) <= 128, "provide 1–128 responses")
    results = []
    parts = {"case.json": file_bytes(case)}
    for index, path in enumerate(args.answers, 1):
        if args.manual:
            raw = data(path)
            reply = manual(raw)
            record = tables.response(case, reply)
            parts[f"{index:03d}/manual.txt"] = raw
        else:
            record = read(path, tables.ANSWER)
        result = tables.score(case, record)
        if args.private_out:
            parts[f"{index:03d}/response.json"] = file_bytes(record)
            parts[f"{index:03d}/result.json"] = file_bytes(result)
        results.append(result)
    if args.private_out:
        deliver(args.private_out, parts)
    if args.out:
        deliver(args.out, files(results))
    summary = share(results)
    print(json.dumps(summary, ensure_ascii=False))
    return exit_code(summary)


def handle(args):
    if args.command == "project":
        case, results = restore(read(args.project))
        if not results:
            print(json.dumps({"state": verified(case)["state"], "responses": 0}))
            return 2 if verified(case)["state"] != "ready" else 3
        if args.out:
            deliver(args.out, files(results))
        summary = share(results)
        print(json.dumps(summary, ensure_ascii=False))
        return exit_code(summary)
    case = author(args) if args.command == "table" else read(args.task, CASE)
    if args.command == "assess":
        return replay(case, args)
    key, parts = separate(case)
    deliver(args.out, parts)
    print(json.dumps(dict(state=key["state"], proofs=len(key["groups"]),
                          reader_created="reader/task.json" in parts)))
    return 0 if key["state"] == "ready" else 2
