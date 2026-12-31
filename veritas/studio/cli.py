"""Veritas Studio. Replay local evidence, test a decision function or build a private regression."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from veritas.world.trial_cli import deliver

from . import __version__, catalog_cli, format_cli, legacy, model_cli, report_cli, shrink_cli, table_cli, table_variants
from .contracts import CASE, TRACE, TABLE, check, read
from .examples import EXAMPLES, sample
from .evidence_kit import evidence_test
from .kit import file_bytes, regression
from .ledger import evaluate, reader
from .reports import exit_code, files, share
from .runner import POLICIES, minimize, run
from .variants import RECIPES, variant


def parser():
    cli = argparse.ArgumentParser(prog="veritas-studio",description=__doc__,allow_abbrev=False)
    cli.add_argument("--version",action="version",version=__version__)
    sub=cli.add_subparsers(dest="command", required=True)
    for name,help_text in (
        ("example","write an authored invoice case and trace"),
        ("replay","verify a trace without running a model"),
        ("run","run a teaching policy on a fresh isolated copy"),
        ("reduce","rerun a policy with fewer rows and keep the original evidence"),
        ("variant","make an invoice variant with a second reference check"),
        ("regression","make a self-contained private test directory"),
    ):
        cmd=sub.add_parser(name,help=help_text,allow_abbrev=False)
        if name=="example":
            cmd.add_argument("name",choices=EXAMPLES,nargs="?",default="rollback")
        else:
            cmd.add_argument("task",type=Path)
        if name in ("replay","regression","reduce"):
            cmd.add_argument("trace", type=Path, help=("sealed trace, model session or table response"
                                                      if name == "regression" else "sealed invoice trace"))
        if name in ("run","reduce"):
            cmd.add_argument("--policy",choices=POLICIES,required=True)
        if name=="reduce":
            cmd.add_argument("--repeats",type=int,default=3)
            cmd.add_argument("--min-hits",type=int)
            cmd.add_argument("--limit",type=int,default=96)
        if name=="variant":
            cmd.add_argument("--recipe",choices=sorted(set(RECIPES + table_variants.RECIPES)),required=True)
        if name=="regression":
            cmd.add_argument("--separate",type=Path,help="additional independently provided case")
        if name in ("replay","run"):
            cmd.add_argument("--out",type=Path,help="new directory for share-safe summary, JUnit and HTML")
            cmd.add_argument("--private-out",type=Path,help="also retain task, answer and raw events privately")
        else:
            cmd.add_argument("--out",type=Path,required=True,help="new PRIVATE output directory")
    legacy.register(sub)
    catalog_cli.register(sub)
    table_cli.register(sub)
    format_cli.register(sub)
    model_cli.register(sub)
    shrink_cli.register(sub)
    report_cli.register(sub)
    return cli


def copy_files(case,trace):
    return {"case.json":file_bytes(case),"trace.json":file_bytes(trace),"reader/task.json":file_bytes(reader(case))}


def handle(args):
    command = args.command
    if command=="recover":
        return legacy.handle(args)
    if command in catalog_cli.COMMANDS:
        return catalog_cli.handle(args)
    if command in ('report', 'compare', 'review'):
        return report_cli.handle(args)
    if command in ('shrink', 'verify-reduction'):
        return shrink_cli.handle(args)
    if command in model_cli.COMMANDS:
        return model_cli.handle(args)
    if command == 'formats':
        return format_cli.handle(args)
    if command in table_cli.COMMANDS:
        return table_cli.handle(args)
    if command=="example":
        case,trace=sample(args.name)
        deliver(args.out,copy_files(case,trace))
        print("Created a private scripted example. Replay it to grade it.")
        return 0
    case=read(args.task,CASE)
    if command=="variant":
        if case.get("rules")==TABLE:
            item = table_variants.variant(case, args.recipe)
            _, parts = table_cli.separate(item["task"])
            parts["variant.json"] = file_bytes(item)
            parts["original/case.json"] = file_bytes(case)
            deliver(args.out, parts)
            print(json.dumps({"recipe": args.recipe, "changed": item["changed"]}))
            return 0
        item = variant(case,args.recipe)
        child=item["task"]
        deliver(args.out,{"case.json":file_bytes(child),"variant.json":file_bytes(item),
                          "reader/task.json":file_bytes(reader(child))})
        print("Verified variant",args.recipe)
        return 0
    if command=="regression":
        independent=read(args.separate,CASE) if args.separate else None
        observed=read(args.trace)
        make = regression if observed.get("schema") == TRACE else evidence_test
        deliver(args.out, make(case,observed,separate=independent))
        print("Created a private test kit. Run python -B -m unittest -v test_regression inside it.")
        return 0
    if command=="run":
        entry=run(case,POLICIES[args.policy])
        trace,report=entry["trace"],entry["result"]
    else:
        trace=read(args.trace,TRACE)
        report=evaluate(case,trace)
    if command=="reduce":
        result=minimize(case,trace,POLICIES[args.policy],repeats=args.repeats,
                        min_hits=args.min_hits,limit=args.limit)
        parts={"original/case.json":file_bytes(case),"original/trace.json":file_bytes(trace),
               "reduction.json":file_bytes(result)}
        if result["reproduction"]:
            last=next(x for x in reversed(result["log"]) if x["accepted"])
            for hit in last["observations"]:
                item=hit["result"]
                first=item["first"]
                sign=result["signature"]
                if (first and first["code"]==sign["code"] and first["row"]==sign["row"] and
                        item["target"]==sign["target"] and item["expected"]==sign["decision"]):
                    parts.update(copy_files(result["reduced"],hit["trace"]))
                    break
            check("trace.json" in parts,"missing reproduced error")
        deliver(args.out,parts)
        print(json.dumps({k:result[k] for k in ("runs","repeats","reproduction","budget_hit")}))
        return 0 if result["reproduction"] and not result["budget_hit"] else 3
    table_cli.distinct(args.private_out, args.out)
    if args.private_out:
        deliver(args.private_out,{**copy_files(case,trace),"result.json":file_bytes(report)})
    if args.out:
        deliver(args.out,files([report]))
    summary=share([report])
    print(json.dumps(summary,ensure_ascii=False))
    return exit_code(summary)


def main(argv=None):
    cli=parser()
    try:
        args=cli.parse_args(argv)
        return handle(args)
    except (OSError,ValueError) as exc:
        print("Invalid input or destination:",exc,file=sys.stderr)
        return 2
