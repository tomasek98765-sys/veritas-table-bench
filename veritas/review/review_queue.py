"""Triage a Veritas return offline with a reader packet and a submission. No reference answers required."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

from veritas.cli import _new_output
from veritas.protocol import Requests, digest, encoded, unpack
from veritas.submission import Submission

from . import excluded_phrases as phrases, queue_rules as rules

COLUMNS = ("rank", "request", "lang", "decision", "group", "reason", "position")


def tsv(rows):
    """Only integer ranks, opaque request IDs and controlled ASCII enums reach spreadsheets."""
    lines = ["\t".join(COLUMNS)]
    for row in rows:
        fields = [str(row[k]) if row[k] is not None else "" for k in COLUMNS]
        if not all(re.fullmatch(r"[a-z0-9][a-z0-9_-]*|", v) for v in fields):
            raise ValueError("unexpected review column")
        lines.append("\t".join(fields))
    return ("\n".join(lines)+"\n").encode()


def guide(info):
    c = info["totals"]
    g = c["groups"]
    extra = info["plan_sha256"] is not None
    en = ("Additional assumption. The declared sentence profile is correct and both intended selectors remain "
          "after removing a recognized sentence. Verify this with the author." if extra else
          "No exclusion profile was used. Checks use the full question.")
    cs = ("Navíc musí platit dohoda o větách k vynechání řádku. Po odstranění rozpoznané věty musí v otázce "
          "zůstat zamýšlený kód i název. Ověřte to s autorem." if extra else
          "Kontrola používá celou otázku bez pravidel pro vynechání řádku.")
    return f"""# Veritas · Review queue / Fronta ke kontrole

| Group / Skupina | All / Celkem | CS | EN |
|---|---:|---:|---:|
""" + "".join(f'| {key} | {g[key]} | {info["languages"]["cs"]["groups"][key]} | '
             f'{info["languages"]["en"]["groups"][key]} |\n' for key in rules.GROUPS) + f"""
## English

**{c["review"]} replies still require review.** Start with the {g["unknown_to_review"]} unknowns at the top
of `review.tsv`. A visible ID and name make these worth checking. They can still be correct.
The rest follow in public request order within each group. `findings.tsv` contains the {c["findings"]}
structural or conditional findings. `decisions.jsonl` covers all {c["total"]} first attempts,
including {c["lower"]} valid unknowns with no matching table ID or no matching name anywhere in scope.

The conditional exact count lies between {c["lower"]} and {c["upper"]} of {c["total"]}.
This assumes a trusted, validated Veritas task with the intended ID and name literally present.
{en} Neither assumption can be verified from an arbitrary public packet.
Use the private evaluator to obtain a score. A reviewed item is never an automatic pass.

## Česky

**Zbývá posoudit {c["review"]} odpovědí.** V `review.tsv` je nejdřív {g["unknown_to_review"]} odpovědí
„nelze určit“, u kterých text obsahuje alespoň jeden kód a alespoň jeden název z tabulky.
I tyto odpovědi mohou být správné. V rámci skupin se řadí podle veřejného ID dotazu.
Soubor `findings.tsv` obsahuje {c["findings"]} základních nebo podmíněných nálezů.
V `decisions.jsonl` je všech {c["total"]} prvních pokusů. Patří sem i {c["lower"]} platných
odpovědí „nelze určit“, kde v textu chybí všechny kódy nebo všechny názvy z tabulky.

Za uvedených podmínek je přesně správně nejméně {c["lower"]} a nejvýše {c["upper"]} odpovědí z {c["total"]}.
Předpokládáme ověřenou úlohu Veritas, v níž otázka doslova obsahuje zamýšlený kód i název.
{cs} Ze samotného veřejného souboru nelze tyto předpoklady ověřit.
K určení výsledku použijte soukromé vyhodnocení podle klíče.

SHA-256 · `queue.json`

`{rules.receipt(info)}`
"""


def files(info, data):
    if digest(data) != info["details_sha256"]:
        raise ValueError("different decision details")
    entries = [json.loads(line) for line in data.splitlines()]
    if rules.counts(entries) != info["totals"] or rules.order(entries) != entries:
        raise ValueError("different totals or review order")
    queue = sorted((r for r in entries if r["rank"] is not None), key=lambda r: r["rank"])
    findings = [r for r in entries if r["group"] in rules.FINDINGS]
    return {"queue.json": encoded(info)+b"\n", "decisions.jsonl": data, "findings.tsv": tsv(findings),
            "review.tsv": tsv(queue), "README.md": guide(info).encode()}


def inspect(packet, run, info, data, expected, uid):
    """Explicit, single-record disclosure. Recompute the review from source instead of trusting edited reports."""
    if rules.receipt(info) != expected or digest(data) != info["details_sha256"]:
        raise ValueError("the review receipt changed")
    if not re.fullmatch(r"q-[0-9a-f]{24}", uid) or uid not in run.responses:
        raise ValueError("unknown request ID")
    req = next(r for r in packet.records if r["id"] == uid)
    decision = next(r for r in map(json.loads, data.splitlines()) if r["request"] == uid)
    question, rows = unpack(req)
    return dict(schema="veritas-review-record-v1", queue_sha256=expected, decision=decision,
                question=question, rows=rows, response=run.responses[uid])


def execute(args):
    inputs = [getattr(args, name, None) for name in ("packet", "run", "profile")]
    if any(p and args.out.resolve().is_relative_to(p.resolve()) for p in inputs):
        raise ValueError("choose a new output directory outside all input folders")
    packet = Requests.load(args.packet)
    profile = phrases.Profile.load(args.profile) if args.profile else None
    with _new_output(args.out) as folder:
        if args.command == "plan":
            plan, body = phrases.plan(packet, profile)
            exports = {"plan.json": encoded(plan)+b"\n", "positions.jsonl": body}
            lines = [f'{plan["total"]} requests. Save the plan SHA-256 separately.', phrases.receipt(plan)]
        else:
            run = Submission.load(packet, args.run)
            info, data = rules.screen(packet, run, profile=profile, pin=args.plan_sha256)
            if args.command == "inspect":
                evidence = inspect(packet, run, info, data, args.queue_sha256, args.request)
                exports = {"private-record.json": encoded(evidence)+b"\n"}
                lines = ["Saved one private record with raw text. Protect it like the input data."]
            else:
                exports = files(info, data)
                t = info["totals"]
                lines = [f'{t["total"]} replies. {t["findings"]} findings. {t["review"]} for review.',
                         f'Conditional exact count {t["lower"]} to {t["upper"]}. See README.md for assumptions.',
                         "Save the queue SHA-256 separately.", rules.receipt(info)]
        for filename, raw in exports.items():
            with (folder / filename).open("xb") as f:
                f.write(raw)
    print("\n".join(lines))


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = cli.add_subparsers(dest="command", required=True)
    names = {"plan": "record an optional author-declared sentence profile before seeing outputs",
             "screen": "write a key-free queue with no raw prompts or replies",
             "inspect": "save a selected private record, including its raw contents, after receipt verification"}
    for name, description in names.items():
        cmd = actions.add_parser(name, help=description, allow_abbrev=False)
        cmd.add_argument("--packet", type=Path, required=True, help="Reader.zip or request folder")
        cmd.add_argument("--profile", type=Path, required=name == "plan", help="literal author-declared JSON profile")
        cmd.add_argument("--out", type=Path, required=True, help="new directory outside input data")
        if name != "plan":
            cmd.add_argument("--run", type=Path, required=True, help="Veritas submission directory containing run.json and responses.jsonl")
            cmd.add_argument("--plan-sha256", help="required only with --profile")
        if name == "inspect":
            cmd.add_argument("--request", required=True, help="opaque request ID")
            cmd.add_argument("--queue-sha256", required=True, help="receipt printed by screen")
    try:
        execute(cli.parse_args(argv))
    except (ValueError, OSError, RuntimeError, TypeError, KeyError) as error:
        # CLI failures must not echo any untrusted packet, response text or filenames.
        if isinstance(error, ValueError) and str(error) in SAFE_ERRORS:
            cli.error(str(error))
        cli.error("input, receipt or output rejected. Check packet, submission, paths and required hashes.")
    return 0


SAFE_ERRORS = {
    "a profile and its predeclared plan SHA-256 must be supplied together",
    "this plan does not match the packet and profile", "the review receipt changed", "unknown request ID",
    "choose a new output directory outside all input folders",
}


if __name__ == "__main__":
    raise SystemExit(main())
