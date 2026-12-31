"""Make a private suite of physically equivalent table files and retain the evidence."""
from __future__ import annotations

from html import escape
import json
from pathlib import Path

from veritas.world.trial_cli import deliver

from . import formats, tables
from .contracts import CASE, check, read
from .kit import file_bytes
from .reference import verified


def register(sub):
    cmd = sub.add_parser("formats", help="round-trip a task as data, workbook, SQL, PDF and image",
                         allow_abbrev=False)
    cmd.add_argument("task", type=Path)
    cmd.add_argument("--kind", choices=formats.KINDS, action="append", help="repeat to select formats")
    cmd.add_argument("--from-dir", type=Path, help="audit files of one selected kind in this directory")
    cmd.add_argument("--out", type=Path, required=True, help="new PRIVATE directory")


def _html(matrix):
    rows = []
    for r in matrix["rows"]:
        cells = [r["format"].upper(), f"{r['matched']} / {r['expected_cells']}", r["stage"],
                 "Yes" if r["comparable"] else "Withheld", r["problem"] or ""]
        rows.append("<tr>" + "".join("<td>" + escape(x) + "</td>" for x in cells) + "</tr>")
    return ("""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Veritas Studio | Format check</title>
<style>body{margin:6vw auto;padding:0 20px;font:16px/1.5 system-ui;color:#172e30;max-width:65rem}
h1{line-height:1.2}b{color:#086756}section{overflow:auto}th,td{text-align:start;padding:12px;
border-bottom:1px solid #d5e0dc;overflow-wrap:anywhere}table{width:100%;border-collapse:collapse}
th{background:#e2f1e9}p{max-width:74ch}@media print{body{font-size:10pt}td,th{padding:5px}}</style>
<main><b>Veritas Studio | Format check</b>"""
            + f"<h1>{matrix['comparable']} of {matrix['formats']} formats matched</h1>"
            + """<p>This checks cell content and row order before scoring an answer. One table represented
several ways still counts as a single task. This page contains no model grades.</p>
<section tabindex="0" aria-label="Format checks"><table><thead><tr><th>Format</th><th>Cells matched</th>
<th>Stage</th><th>Comparable</th><th>Reason</th></tr></thead><tbody>"""
            + "".join(rows)
            + """</tbody></table></section><p>The private audit has file hashes and exact cell locations.
A mismatch in a new source cannot be attributed to a reader or OCR without independent evidence.
No cell content appears on this page.</p></main></html>
""").encode()


def handle(args):
    case = read(args.task, CASE)
    key = verified(case)
    kinds = args.kind or formats.KINDS
    check(len(set(kinds)) == len(kinds), "choose each format once")
    check(not args.from_dir or len(kinds) == 1, "choose exactly one format to audit")
    parts = {"case.json": file_bytes(case)}
    audits = []
    ready = key["state"] == "ready"
    for kind in kinds:
        if args.from_dir:
            parts_in = formats.load(case, kind, args.from_dir)
            audit = formats.audit(case, kind, parts_in)
        else:
            parts_in, audit = formats.roundtrip(case, kind)
        audits.append(audit)
        parts[f"audit/{kind}.json"] = file_bytes(audit)
        # Keep imported files in the private evidence area. Never redistribute an unknown input.
        folder = "reader" if ready and audit["comparable"] and not args.from_dir else "evidence"
        parts.update({f"{folder}/{kind}/{k}": data for k, data in parts_in.items()})
    matrix = formats.summary(audits)
    if ready and matrix["comparable"] and not args.from_dir:
        question = tables.reader(case)
        del question["rows"], question["links"]
        question["schema"] = "veritas-grid-question-v1"
        parts["reader/question.json"] = file_bytes(question)
    parts["share/summary.json"] = (json.dumps(matrix, indent=2) + "\n").encode()
    parts["share/report.html"] = _html(matrix)
    deliver(args.out, parts)
    print(json.dumps(matrix))
    if not ready:
        print("No reader exported. The task is blocked.")
        return 2
    return 0 if all(a["comparable"] for a in audits) else 3
