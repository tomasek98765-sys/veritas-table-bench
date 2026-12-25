"""Compare citation requirements on the same pair of complete submissions, offline."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

from veritas.cli import _new_output
from veritas.protocol import digest, encoded
from veritas.study_metrics import score
from veritas.submission import Submission, check_conditions
from . import evidence_checks, review_run

# Each entry maps a response to the first rule under which it is accepted.
GROUPS = ("exact", "citation_set", "citation_format", "failed")
RULES = ("exact", "valid", "ignore_citations")
METRICS = ("passed", "answer_without_evidence_check", "ignoring_citations")
SPLITS = ("lang", "expected")
FILES = ("checks.json", "pairs.jsonl", "CHECKS.md")
NAMES = ("Exact / Přesná shoda", "Valid format / Platný formát", "Ignore citations / Bez citací")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def _classify(study, run, rows, position):
    """Use the verified per-case evidence findings. No permissive prediction is saved."""
    report, findings = evidence_checks.analyze(study, run, rows, number=position)
    categories = {r["request"]: "exact" if r["passed"] else "failed" for r in rows}
    missed = {*evidence_checks.REASONS, "wrong_conflict_rows"}
    for record in findings:
        uid = record["request"]
        if missed.intersection(record["flags"]):
            require(categories[uid] == "failed" and record["failure"] is None, "unexpected set mismatch")
            categories[uid] = "citation_set"
        if "citation_failure" in record:
            require(categories[uid] == "failed" and record["failure"] == "invalid_format",
                    "unexpected citation format failure")
            categories[uid] = "citation_format"
    counts = Counter(categories.values())
    for i, key in enumerate(METRICS):
        require(sum(counts[g] for g in GROUPS[:i+1]) == report["counts"][key],
                "citation diagnostic differs from evidence report")
    return categories, report


def paired(rows):
    """All four cells for every rule. Never silently drop a joint failure or a tie."""
    require(bool(rows), "a paired comparison needs observations")
    result = {"total": len(rows)}
    for index, name in enumerate(RULES):
        accepted = GROUPS[:index+1]
        cells = Counter((r["first"] in accepted, r["second"] in accepted) for r in rows)
        a, b = cells[True, False], cells[False, True]
        both, neither = cells[True, True], cells[False, False]
        result[name] = dict(both=both, first_only=a, second_only=b, neither=neither,
                            first=both+a, second=both+b, first_minus_second=a-b)
    result["reversal"] = result["exact"]["first_minus_second"] * result["ignore_citations"]["first_minus_second"] < 0
    return result


def compare(study, runs, cases):
    """Use only previously verified Study and Submission instances and the strict score."""
    require(len(runs) == 2, "compare exactly two submissions in the intended order")
    check_conditions([run.system for run in runs], require_known=True)
    require(len({tuple(r.system[key].casefold() for key in ("provider", "model", "revision"))
                 for r in runs}) == 2, "expected two distinct reader identities")
    require(len(cases) == 2 * len(study.packet.records), "unexpected number of strict verdicts")
    categories, evidence, identities = [], [], []
    for pos, run in enumerate(runs, 1):
        separate = [row for row in cases if row["run"] == pos]
        marks, report = _classify(study, run, separate, pos)
        categories.append(marks)
        evidence.append(report)
        identities.append(digest(encoded(run.manifest(run.bytes())) + b"\n"))
    rows = []
    for slug, suite in study.collection.items():
        for q, gold in zip(suite.questions, suite.gold, strict=True):
            uid = study.ids[slug, q["id"]]
            rows.append(dict(request=uid, expected=gold["status"], lang=q["lang"],
                             first=categories[0][uid], second=categories[1][uid]))
    rows.sort(key=lambda r: r["request"])
    checks = paired(rows)
    splits = {field: {label: paired([row for row in rows if row[field] == label])
                      for label in sorted({row[field] for row in rows})} for field in SPLITS}
    for pos, side in enumerate(("first", "second")):
        for lang, group in splits["lang"].items():
            for rule, metric in zip(RULES, METRICS, strict=True):
                require(group[rule][side] == evidence[pos]["by_language"][lang][metric],
                        "language counts differ from the evidence checks")
    responses = [r["responses_sha256"] for r in evidence]
    content = b"".join(encoded(row) + b"\n" for row in rows)
    result = dict(schema="veritas-paired-checks-v1", requests_sha256=study.packet.sha256,
                  references_sha256=study.references_sha256, run_sha256=identities,
                  responses_sha256=responses, identical_responses=responses[0] == responses[1],
                  requires_human_review=True, pairs_sha256=digest(content), all=checks,
                  by_language=splits["lang"], by_expected=splits["expected"])
    return result, rows


def markdown(report):
    checks = report["all"]
    lines = ["# Citation requirements / Kontrola citací", "",
             "Only **Exact** is the benchmark score. All three checks keep every attempt, including failures.",
             "Rozhoduje pouze **přesná shoda**. Ve jmenovateli jsou vždy všechny pokusy včetně selhání.", "",
             "- Exact requires the right decision, value and unit where applicable, plus the exact source rows.",
             "- Valid format requires a valid reply with the same decision and measurement checks. "
             "It skips only the comparison of the cited rows to the key.",
             "- Ignore citations also disregards a missing or invalid citation field. Other errors still fail.", "",
             "- Přesná shoda vyžaduje správné rozhodnutí, případnou hodnotu s jednotkou i přesné zdrojové řádky.",
             "- Platný formát vyžaduje platnou odpověď, správné rozhodnutí a případnou hodnotu s jednotkou. "
             "Citované řádky se neporovnávají s řešením.",
             "- Bez citací se navíc přehlédne chybějící či vadné pole citací. Ostatní chyby nadále vadí.", "",
             f"All requests / Všechny otázky · **{checks['total']}**", "",
             "| Check / Kontrola | A | B | A − B | Both / Oba | A only / Jen A | B only / Jen B | Neither / Ani jeden |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for rule, title in zip(RULES, NAMES, strict=True):
        group = checks[rule]
        lines.append(f"| {title} | {group['first']} | {group['second']} | {group['first_minus_second']:+d} | "
                     f"{group['both']} | {group['first_only']} | {group['second_only']} | {group['neither']} |")
    if checks["reversal"]:
        lines += ["", "**Ignoring citations reverses the order on this set.**",
                  "**Při vynechání citací se na této sadě obrátí pořadí.**"]
    if report["identical_responses"]:
        lines += ["", "**Identical recorded responses. Check provenance.**",
                  "**Shodné záznamy odpovědí. Ověř jejich původ.**"]
    lines += ["", "## Counts by subset / Počty ve skupinách", "",
              "Each cell shows A and B in that order. The language and decision splits overlap.",
              "Čísla jsou v pořadí A a B. Rozdělení podle jazyka a rozhodnutí se překrývají.", "",
              "| Group / Skupina | n | " + " | ".join(NAMES) + " |", "| --- | ---: | ---: | ---: | ---: |"]
    for split in ("by_language", "by_expected"):
        for name, result in report[split].items():
            cells = [f"{result[rule]['first']} · {result[rule]['second']}" for rule in RULES]
            lines.append(f"| {name} | {result['total']} | " + " | ".join(cells) + " |")
    lines += ["", "A and B follow submission order. Verify the manifest hashes and the reader settings separately.",
              "Questions may share data, labels and wording. Counts are descriptive and depend on the task mix.",
              "", "A a B odpovídají pořadí vstupů. Zvlášť ověř otisky záznamů a nastavení obou systémů.",
              "Otázky mohou sdílet data, názvy i formulace. Počty popisují pouze zvolené složení úlohy.", ""]
    for name, sha in zip(("A", "B"), report["run_sha256"], strict=True):
        lines.append(f"- {name} · run.json · SHA-256 · " + "`" + sha + "`")
    return ("\n".join(lines) + "\n").encode()


def write(folder, study, runs, cases):
    report, rows = compare(study, runs, cases)
    (folder / "checks.json").write_bytes(encoded(report) + b"\n")
    (folder / "pairs.jsonl").write_bytes(b"".join(encoded(row) + b"\n" for row in rows))
    (folder / "CHECKS.md").write_bytes(markdown(report))
    return report


def review(task, first, second, out):
    """Contributors provide only two-file runs. Resolve task inputs in a trusted checkout."""
    for folder in (first, second):
        require(not out.resolve().is_relative_to(folder.resolve()), "write outside submitted folders")
    with TemporaryDirectory() as work:
        study, _, _ = review_run._trusted_task(task, Path(work))
        runs = [Submission.load(study.packet, folder) for folder in (first, second)]
        require(all(run.system["exposure"] != "unseen" for run in runs),
                "these tasks are public. Use the registration workflow for a new study.")
        _, cases = score(study, runs)
        with _new_output(out) as dest:
            return write(dest, study, runs, cases)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--task", choices=sorted(review_run.REGISTERED_REQUESTS.values()), required=True)
    for name in ("first", "second", "out"):
        cli.add_argument("--" + name, type=Path, required=True)
    args = cli.parse_args(argv)
    try:
        report = review(**vars(args))
    except (OSError, ValueError, BadZipFile, csv.Error) as exc:
        cli.error(str(exc))
    for rule in RULES:
        row = report["all"][rule]
        print(rule, row["first"], row["second"], "of", report["all"]["total"])
    print(args.out / "CHECKS.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
