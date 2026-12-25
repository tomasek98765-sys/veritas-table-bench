"""Independent, key-free source annotation and private reconciliation before collection."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
from pathlib import Path
from zipfile import BadZipFile

from veritas.cli import _new_output
from veritas.data import _mentions, key
from veritas.datasets import BUILTINS, resolve_suite
from veritas.protocol import MAX_BYTES, Requests, Study, digest, encoded, object_from, read_file, suites, unpack

SCHEMA = "veritas-key-review-v1"
REPORT = "veritas-key-comparison-v1"
ANSWERS = {"answer": 1, "conflict": 2, "unknown": 0}
ISSUES = ("unclear", "translation", "source")
FIELDS = {"id", "prompt_sha256", "status", "code", "label", "citations"}
CHECKS = ("missing", *ISSUES, "active_code", "active_label", "decision", "rows", "inconsistent",
          "same_result_different_selectors")


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def questions(packet: Requests):
    """Deduplicate visible rows only. Never read a suite, sign-off or other submissions."""
    tables, cases = {}, []
    for record in packet.records:
        visible, rows = unpack(record)
        table = digest(encoded(rows))
        tables.setdefault(table, rows)
        cases.append(dict(visible, prompt_sha256=record["prompt_sha256"], table=table))
    from veritas.territories import CREDIT, PACKET
    return dict(schema=SCHEMA, requests_sha256=packet.sha256, cases=cases, tables=tables,
                credit=CREDIT.strip() if packet.sha256 == PACKET else "")


def _literal(text, term):
    return (type(term) is str and bool(term) and term == term.strip() and term.isprintable()
            and any(_mentions(text, term)))


def _validate(entry, case, rows):
    uid = case["id"]
    _require(set(entry) == FIELDS and entry["prompt_sha256"] == case["prompt_sha256"],
             f"{uid} · changed question fingerprint or unexpected fields")
    status, citations = entry["status"], entry["citations"]
    if status in ISSUES:
        _require(entry["code"] is None and entry["label"] is None and citations == [],
                 f"{uid} · a concern cannot contain an answer")
        return
    _require(isinstance(status, str) and status in ANSWERS, f"{uid} · choose a decision or flag a concern")
    _require(all(_literal(case["question"], entry[field]) for field in ("code", "label")),
             f"{uid} · copy the literal code and full label from the question")
    _require(type(citations) is list and len(citations) == ANSWERS[status]
             and all(type(value) is str for value in citations) and len(citations) == len(set(citations))
             and set(citations) <= {row["id"] for row in rows},
             f"{uid} · choose the required number of distinct visible rows")


def parse(raw, task):
    _require(isinstance(raw, bytes) and len(raw) <= MAX_BYTES, "review exceeds the input limit")
    try:
        record = object_from(raw.decode("utf-8"), "review")
    except ValueError:
        # Keep submitted text out of diagnostics.
        raise ValueError("use one UTF-8 review object with no duplicate keys") from None
    _require(set(record) == {"schema", "requests_sha256", "entries"} and record["schema"] == SCHEMA
             and record["requests_sha256"] == task["requests_sha256"], "review does not match these requests")
    cases = {item["id"]: item for item in task["cases"]}
    entries = record["entries"]
    _require(type(entries) is list and len(entries) <= len(cases), "invalid number of decisions")
    indexed = {}
    for entry in entries:
        uid = entry.get("id") if type(entry) is dict else None
        _require(isinstance(uid, str) and uid in cases and uid not in indexed, "unknown or repeated request ID")
        case = cases[uid]
        _validate(entry, case, task["tables"][case["table"]])
        indexed[uid] = entry
    return indexed


def _resolve(rows, entry):
    code = next((r["id"] for r in rows if r["id"] == entry["code"]), None)
    label = next((r["id"] for r in rows if key(r["label"]) == key(entry["label"])), None)
    if code is None or label is None:
        return "unknown", set()
    if code == label:
        return "answer", {code}
    return "conflict", {code, label}


def _flags(question, expected, rows, entry):
    if entry is None:
        return ["missing"]
    if entry["status"] in ISSUES:
        return [entry["status"]]
    result = []
    query = question["query"]
    if entry["code"] != query["id"]:
        result.append("active_code")
    if key(entry["label"]) != key(query["label"]):
        result.append("active_label")
    if entry["status"] != expected["status"]:
        result.append("decision")
    if set(entry["citations"]) != set(expected["citations"]):
        result.append("rows")
    if _resolve(rows, entry) != (entry["status"], set(entry["citations"])):
        result.append("inconsistent")
    if ("active_code" in result or "active_label" in result) and not {"decision", "rows", "inconsistent"} & set(result):
        result.append("same_result_different_selectors")
    return result


def compare(study: Study, raw: bytes):
    """The reviewer selects rows. Values and units are bound to those rows by the suite checker."""
    task = questions(study.packet)
    reviewed = parse(raw, task)
    issues, totals, languages = [], Counter(), Counter()
    for slug, suite in study.collection.items():
        for q, ref in zip(suite.questions, suite.gold, strict=True):
            uid = study.ids[slug, q["id"]]
            flags = _flags(q, ref, suite.documents[q["doc"]], reviewed.get(uid))
            languages[q["lang"]] += 1
            if flags:
                issues.append(dict(request=uid, lang=q["lang"], flags=flags))
                totals.update(flags)
    count = len(study.packet.records)
    _require(count == sum(languages.values()) and count - len(reviewed) == totals["missing"],
             "inconsistent review coverage")
    issues.sort(key=lambda i: i["request"])
    report = dict(schema=REPORT, requests_sha256=study.packet.sha256, references_sha256=study.references_sha256,
                  review_sha256=digest(raw), total=count, recorded=len(reviewed), languages=dict(languages),
                  matched=count - len(issues), unresolved=len(issues), counts={key: totals[key] for key in CHECKS},
                  requires_human_review=True)
    return report, issues


def require_match(study, raw):
    report, _ = compare(study, raw)
    _require(report["unresolved"] == 0, "unresolved key review. Resolve discrepancies before registration.")
    return report["review_sha256"]


def markdown(report):
    result = ["# Key review / Kontrola řešení", "",
              f"Matched / Shoda · **{report['matched']}/{report['total']}**",
              "", f"Unresolved / K ověření · **{report['unresolved']}**", "",
              "Each row counts requests with that flag. Flags can overlap. The original source and key are unchanged.",
              "The review checks selected rows. It cannot certify who reviewed the data or validate the publication.",
              "", "Jeden dotaz může mít více příznaků. Zdroj i řešení zůstávají beze změny.",
              "Porovnávají se vybrané řádky. Totožnost kontrolujícího ani správnost zdroje tím nelze prokázat.", "",
              "| Flag / Příznak | Meaning / Význam | Count / Počet |", "| --- | --- | ---: |"]
    descriptions = ["Unreviewed / Bez posudku", "Unclear wording / Nejasné zadání",
                    "Translation concern / Překlad", "Source concern / Zdroj dat",
                    "Different active code / Jiný platný kód", "Different active label / Jiný platný název",
                    "Different decision / Jiné rozhodnutí", "Different rows / Jiné citace",
                    "Decision or rows disagree with selected terms / Rozhodnutí nebo řádky neodpovídají výběru",
                    "Same result from different terms / Stejný výsledek pro jiné údaje"]
    for field, description in zip(CHECKS, descriptions, strict=True):
        result.append(f"| {field} | {description} | {report['counts'][field]} |")
    result += ["", "Check each request in **issues.jsonl** and the private source. Resolve concerns before collection.",
               "Před měřením zkontroluj každý dotaz z **issues.jsonl** v původním zadání a vyřeš nejasnosti.", ""]
    return "\n".join(result).encode()


def check(suite, review, out):
    sources = [review, *(resolve_suite(name) for name in BUILTINS)]
    if str(suite) != "all":
        sources.append(resolve_suite(str(suite)))
    _require(not any(out.resolve().is_relative_to(path.resolve()) for path in sources),
             "choose a separate new report folder")
    study = Study.create(suites(str(suite)))
    report, issues = compare(study, read_file(review))
    with _new_output(out) as dest:
        (dest / "review.json").write_bytes(encoded(report) + b"\n")
        (dest / "issues.jsonl").write_bytes(b"".join(encoded(row) + b"\n" for row in issues))
        (dest / "REVIEW.md").write_bytes(markdown(report))
    return report


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = cli.add_subparsers(dest="action", required=True)
    form = actions.add_parser("prepare", allow_abbrev=False)
    form.add_argument("--packet", type=Path, required=True, help="trusted Reader.zip or reader packet folder")
    form.add_argument("--requests-sha256", help="compare with a separately recorded request digest")
    form.add_argument("--lang", choices=("cs", "en"), default="en")
    form.add_argument("--out", type=Path, required=True, help="new offline HTML file")
    compare_cmd = actions.add_parser("check", allow_abbrev=False)
    compare_cmd.add_argument("--suite", required=True, help="trusted evaluator source")
    compare_cmd.add_argument("--review", type=Path, required=True, help="reviewer's saved JSON")
    compare_cmd.add_argument("--out", type=Path, required=True, help="new evaluator report folder")
    args = cli.parse_args(argv)
    try:
        if args.action == "prepare":
            from .key_sheet import render
            _require(args.out.suffix.lower() == ".html" and not args.out.resolve().is_relative_to(args.packet.resolve()),
                     "choose a new HTML file outside the packet")
            packet = Requests.load(args.packet)
            _require(args.requests_sha256 in (None, packet.sha256), "different requests digest")
            content = render(questions(packet), args.lang)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("xb") as f:
                f.write(content)
            print(f"{len(packet.records)} questions · requests SHA-256 {packet.sha256}")
            print(f"Review sheet SHA-256 {digest(content)}")
            print(args.out)
            return 0
        report = check(args.suite, args.review, args.out)
    except (OSError, ValueError, BadZipFile, csv.Error) as exc:
        cli.error(str(exc))
    print(f"{report['matched']}/{report['total']} match · {report['unresolved']} unresolved")
    print("Review SHA-256", report["review_sha256"])
    print(args.out / "REVIEW.md")
    return int(report["unresolved"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
