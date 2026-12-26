"""Compare two readers on one CSV, offline. Porovnej dva systémy nad jednou tabulkou."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys
from zipfile import BadZipFile

from veritas import study_plan
from . import lab_project, lab_result


def _parser():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     epilog="Start / Začátek · practice --out trial")
    actions = parser.add_subparsers(dest="action", required=True)
    for action, hint in (
        ("practice", "Run two local rules / Vyzkoušet dvě pravidla"),
        ("status", "Check a project without running readers / Ověřit stav"),
        ("resume", "Continue the same practice / Pokračovat ve cvičení"),
        ("review", "Prepare an independent review sheet / Připravit kontrolu řešení"),
        ("plan", "Register two external systems / Připravit dvě zadání"),
        ("score", "Check two returned submissions / Vyhodnotit dvě sady odpovědí"),
        ("verify", "Reproduce a saved result / Znovu ověřit výsledek"),
    ):
        sub = actions.add_parser(action, help=hint, description=hint, allow_abbrev=False)
        sub.add_argument("--lang", choices=("cs", "en"), default="en", help="messages / jazyk zpráv")
        if action in ("practice", "review", "plan"):
            sub.add_argument("--table", type=Path, required=action != "practice", help="UTF-8 CSV · id,label,value,unit")
        else:
            sub.add_argument("--project", type=Path, required=True)
            sub.add_argument("--sha256", required=True, help="saved project digest / uložený otisk projektu")
        if action in ("practice", "review", "plan", "score"):
            sub.add_argument("--out", type=Path, required=True, help="new directory / nová složka")
        if action != "review":
            sub.add_argument("--disjoint-from", type=Path, default=[], action="append",
                             help="extra development suite / další vývojová sada")
        if action in ("practice", "resume"):
            sub.add_argument("--limit", type=int, help="new replies per rule / nové odpovědi na pravidlo")
        if action == "plan":
            sub.add_argument("--system", action="append", type=Path, required=True,
                             help="supply twice in order / dvakrát ve zvoleném pořadí")
            sub.add_argument("--key-review", type=Path, help="require a matching review / vyžádat shodnou revizi")
        if action == "score":
            sub.add_argument("--run", type=Path, action="append", required=True,
                             help="supply twice in order / dvakrát ve zvoleném pořadí")
        if action == "verify":
            sub.add_argument("--result", type=Path, help="required for external runs / pro externí systémy")
            sub.add_argument("--result-sha256", required=True, help="saved result digest / uložený otisk výsledku")
        if action in ("score", "verify"):
            sub.add_argument("--return-sha256", action="append", default=[],
                             help="two separate operator digests / dva otisky vrácených odpovědí")
            sub.add_argument("--fail-on", choices=("regression", "new-unsupported"), action="append", default=[],
                             help="return 1 after successful checks if triggered / při shodě vrátit 1")
    return parser


def _work(args, tr):
    action = args.action
    if action == "review":
        pin = lab_project.review(args.table, args.out, args.lang)
        print("requests SHA-256", pin)
        print(tr("Give the reviewer only this file", "Kontrolorovi předej pouze tento soubor"), args.out / "Review.html")
        return 0
    if getattr(args, "limit", None) is not None and args.limit < 1:
        raise ValueError(tr("use a positive limit", "zadej kladný počet"))
    if action in ("practice", "plan"):
        practice = action == "practice"
        systems = []
        if not practice:
            for path in args.system:
                lab_project.separate(args.out, [path])
                systems.append(study_plan.system_file(path))
        print(tr("Checking inputs and building the paired study…", "Kontroluji data a připravuji dvojice…"), flush=True)
        project, record = lab_project.create(
            args.out, practice=practice, table=args.table, systems=systems,
            additional=args.disjoint_from, key_review=getattr(args, "key_review", None))
        print(tr("Save this project SHA-256 separately", "Otisk projektu si ulož zvlášť"), flush=True)
        print("project SHA-256", project.sha256, flush=True)
        if not practice:
            print("registration SHA-256", project.registration)
            for name in lab_project.POSITIONS:
                print(name, "assignment SHA-256", record["assignment_sha256"][name])
            print(tr("Give each operator only their own registration/reader-N folder and its assignment digest.",
                     "Každému předej jen jeho složku registration/reader-N a otisk daného zadání."))
            print(tr("No reader called. Check settings, independence and prior exposure.",
                     "Žádné volání systémů. Ověř nastavení, nezávislost a dřívější přístup k datům."))
            return 0
    else:
        project = lab_project.load(args.project, args.sha256, additional=args.disjoint_from)
        if action in ("status", "resume"):
            record = project.verify()
    if action == "status":
        print(tr("Verified registration", "Registrace ověřena"), project.registration)
        print(tr("Requests per reader", "Dotazů na systém"), record["questions"])
        if project.practice:
            for name, item in zip(lab_project.POSITIONS, lab_result.inspect(project, record), strict=True):
                print(name, f"{item.recorded}/{item.total}", "pending" if item.pending else "", item.pending or "")
            if project.results.exists():
                print(tr("Result present. Use verify with the saved digest.",
                         "Výsledek existuje. Použij verify s uloženým otiskem."))
        return 0
    if action in ("practice", "resume"):
        sessions, outcome = lab_result.collect(project, record, getattr(args, "limit", None))
        for name, item in zip(lab_project.POSITIONS, sessions, strict=True):
            print(name, f"{item.recorded}/{item.total}", tr("new", "nových"), item.added)
        if outcome is None:
            print(tr("Paused. Continue with resume, the same project and saved digest.",
                     "Pozastaveno. Použij resume, stejný projekt a uložený otisk."))
            return 0
        pin, report = outcome
        result = project.results
    elif action == "score":
        if project.practice:
            raise ValueError(tr("practice runs use resume", "u cvičení použij resume"))
        result = args.out
        pin, report = lab_result.score(project, args.run, result, returns=args.return_sha256)
    else:
        if bool(args.result) == project.practice:
            raise ValueError(tr("supply --result for planned runs only", "--result použij jen u externích systémů"))
        result = project.results if project.practice else args.result
        pin = args.result_sha256
        report = lab_result.verify(project, result, pin, returns=args.return_sha256)
        print(tr("Every result file was reproduced from the original replies.",
                 "Všechny soubory výsledku se shodují s výpočtem z původních odpovědí."))
    print("result SHA-256", pin)
    if getattr(args, "return_sha256", None):
        print(tr("Both operator digests match.", "Oba otisky od provozovatelů se shodují."))
    if project.practice:
        print(tr("Practice with two scripted rules. No AI model measured.",
                 "Cvičení se dvěma pravidly. Nejde o měření modelů AI."))
    for name, run in zip(lab_project.POSITIONS, report["runs"], strict=True):
        counts = run["counts"]
        print(name, f'{counts["passed"]}/{counts["total"]}', tr("correct", "správně"),
              counts["unsupported_number"], tr("unsupported", "nepodložených"))
    print(tr("Private result", "Soukromý výsledek"), result / tr("index.html", "index.cs.html"))
    checks = {"regression": "regressed", "new-unsupported": "new_unsupported"}
    triggers = [name for name, key in checks.items()
                if name in getattr(args, "fail_on", []) and report["changes"][0][key]]
    if triggers:
        print(tr("Triggered", "Zachyceno"), ", ".join(triggers))
    return int(bool(triggers))


def main(argv=None):
    # A redirected Windows log can use a code page without Czech letters.
    # Preserve the console and streams supplied by callers.
    if argv is None:
        for stream in (sys.stdout, sys.stderr):
            if hasattr(stream, "reconfigure") and not stream.isatty():
                stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    cli = _parser()
    args = cli.parse_args(argv)

    def tr(en, cs):
        return cs if args.lang == "cs" else en

    try:
        return _work(args, tr)
    except (OSError, ValueError, TypeError, KeyError, BadZipFile, csv.Error, RecursionError) as exc:
        cli.error(tr("Cannot complete this step. ", "Krok se nepodařilo dokončit. ") + str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
