"""Redacted offline reports, side-by-side measurements and private drill-down bundles."""

from __future__ import annotations

from html import escape
import json
from pathlib import Path

from veritas.world.trial_cli import deliver

from . import agents_sdk, comparison as pair, ledger, reports, sessions, tables
from .contracts import CASE, TRACE, Invalid, check, read
from .kit import file_bytes
from .table_cli import distinct


def register(sub):
    cmd = sub.add_parser("report", help="replay evidence and create redacted HTML, JSON and JUnit", allow_abbrev=False)
    cmd.add_argument("task", type=Path)
    cmd.add_argument("evidence", type=Path, nargs="+", help="one or more sealed records for the same task")
    diff = sub.add_parser("compare", help="compare two fully recorded, matched run directories", allow_abbrev=False)
    diff.add_argument("left", type=Path)
    diff.add_argument("right", type=Path)
    diff.add_argument("--also", type=Path, nargs=2, action="append", default=[], metavar=("LEFT", "RIGHT"),
                      help="add another matched task using the same two configurations")
    check_cmd = sub.add_parser("review", help="verify and summarize a private comparison", allow_abbrev=False)
    check_cmd.add_argument("bundle", type=Path)
    diff.add_argument("--private-out", type=Path, help="separate NEW directory for a full Studio review file")
    for p in (cmd, diff, check_cmd):
        p.add_argument("--pdf", action="store_true", help="also save a print-ready report using reportlab")
        p.add_argument("--out", type=Path, required=True, help="new directory for redacted reports only")


def replay(case, record):
    schema = record.get("schema")
    if schema == sessions.SESSION:
        return sessions.replay(case, record)
    if schema == TRACE:
        return ledger.evaluate(case, record)
    if schema == tables.ANSWER:
        return tables.score(case, record)
    if schema == "veritas-agents-observation-v1":
        return agents_sdk.verify(case, record)
    raise Invalid("unsupported evidence schema")


def comparison_html(report):
    """Build a static script-free review of allow-listed fields only."""
    total, both = report["total"], report["paired"]
    title = {"model": "Two model configurations", "instruction": "Two instructions",
             "repeat": "Repeated measurement"}[report["axis"]]

    def card(label, data):
        cnt = data["counts"]
        low, high = (f"{n/100:.1f}%" for n in data["wilson95_bp"])
        all_runs = data["all_attempts"]
        return (f'<section><h2>{label}</h2><strong>{cnt["pass"]} / {total} passed</strong>'
                f'<p>{cnt["fail"]} failed · {total-data["scored"]} ungraded<br>'
                f'95% Wilson interval {low} to {high}<br>'
                f'All attempts · {all_runs["counts"]["pass"]} / {all_runs["total"]} passed</p></section>')

    def grade(d):
        reason = escape(d["first"].replace("_", " ")) if d["first"] else "—"
        if d["first"]:
            reason += f' · step {d["step"]}'
        return f'<td><b class="{d["status"]}">{d["status"]}</b><br>{reason}</td>'

    lines = []
    for i, (left, right) in enumerate(zip(report["left"]["rows"], report["right"]["rows"]), 1):
        category = "invoice" if left["rule"] == "invoice-v1" else "table"
        lines.append(f'<tr><th scope="row">{i} · {category}</th>{grade(left)}{grade(right)}</tr>')
    origin = "Scripted examples" if report["left"]["rows"][0]["origin"] == "scripted" else "Recorded model replies"
    return ("""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Veritas Studio · Comparison</title>
<style>body{margin:4vw auto;max-width:62rem;padding:1rem;font:16px/1.5 system-ui;color:#192f34}
small,.pass{color:#006454}h1{line-height:1.15}article{display:flex;gap:.8rem;flex-wrap:wrap}
section{padding:1rem;background:#e8f4ef;border-radius:.5rem;flex:1 1 17rem}h2{font-size:1rem;margin:0}
strong{font-size:1.5rem}.fail{color:#a73523}table{width:100%;border-collapse:collapse;text-align:left}
td,th{padding:.75rem;border-bottom:1px solid #bbc9c6;overflow-wrap:anywhere}thead{background:#eff4f3}
@media print{body{margin:0;font-size:10pt}td,th{padding:.4rem}tr,article{break-inside:avoid}}</style>
<main><small>VERITAS STUDIO · REDACTED COMPARISON</small>"""
            + f'<h1>{title}</h1><p>{origin} · Offline replay · First attempts on {total} assigned {reports.plural(total)}.</p>'
            + '<article>' + card("A", report["left"]) + card("B", report["right"]) + '</article>'
            + f'<p>Both passed {both["both"]} · A only {both["left_only"]} · B only {both["right_only"]} · '
            + f'Neither {both["neither"]} · Ungraded pairs {both["ungraded"]}</p>'
            + f'<p>Difference in first passes (B minus A) · {report["difference"]} out of {total} assigned.</p>'
            + '<table><thead><tr><th>Case</th><th>A · First issue</th><th>B · First issue</th></tr></thead><tbody>'
            + ''.join(lines) + """</tbody></table>
<p>Intervals describe sample size. Cases may be related. Missing evidence is never a pass.
Identifiers, models, tables, prompts and replies are omitted. Inspect the private file for exact settings.
Replay checks consistency and cannot authenticate the origin of a capture.</p></main></html>
""").encode()


def comparison_files(data, *, pdf=False):
    report = pair.analyze(data)
    files = {"comparison.json": (json.dumps(report, indent=2)+"\n").encode(),
             "comparison.html": comparison_html(report),
             "a.junit.xml": reports.junit(report["left"]), "b.junit.xml": reports.junit(report["right"])}
    if pdf:
        from .printable import print_comparison
        files["comparison.pdf"] = print_comparison(report)
    return report, files


def handle(args):
    check(not args.out.exists() and not args.out.is_symlink(), "choose a new report directory")
    if args.command == "report":
        case = read(args.task, CASE)
        check(1 <= len(args.evidence) <= 256, "provide 1–256 records")
        results = [replay(case, read(path)) for path in args.evidence]
        deliver(args.out, reports.files(results, pdf=args.pdf))
        summary = reports.share(results)
        print(json.dumps(summary["counts"]))
        return reports.exit_code(summary)

    if args.command == "compare":
        distinct(args.private_out, args.out)
        paths = [(args.left, args.right)] + args.also
        check(len(paths) <= pair.MAX_CASES, "too many cases")
        for a, b in paths:
            for src in (a, b):
                distinct(src, args.out)
                distinct(src, args.private_out)
        data = pair.bundle(pair.from_runs(a, b) for a, b in paths)
    else:
        data = read(args.bundle, pair.PAIR)
    report, public = comparison_files(data, pdf=args.pdf)
    if args.command == "compare" and args.private_out:
        deliver(args.private_out, {"review.json": file_bytes(data)})
    deliver(args.out, public)
    print(json.dumps({k: report[k] for k in ("axis", "total", "repeats", "paired", "difference")}))
    return 3 if report["paired"]["ungraded"] else 0
