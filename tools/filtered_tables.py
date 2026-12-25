"""Build matched views with genuine missing IDs and names from one local CSV."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from veritas.cli import _new_output
from veritas.data import FIELDS, load_suite, read_table, write_jsonl
from veritas.protocol import MAX_BYTES, Study, digest, encoded

PROMPTS = {
    "cs": "Jakou hodnotu uvádí tato tabulka pro položku „{label}“ s kódem {id}?",
    "en": "What value does this table give for “{label}” with code {id}?",
}
CONTRASTS = ("both", "code", "name", "control")
ORDERS = ("name", "code")


def reordered(q: dict, first: str) -> str:
    """Swap exactly two delimited spans, preserving all other characters."""
    if first not in ORDERS:
        raise ValueError("expected name or code first")
    label, code = q["query"]["label"], q["query"]["id"]
    if q["lang"] == "cs":
        start = "Jakou hodnotu uvádí tato tabulka pro položku"
        spans = [f"název „{label}“", f"kód {code}"]
    else:
        start = "What value does this table give for the item"
        spans = [f"name “{label}”", f"code {code}"]
    if first == "code":
        spans.reverse()
    return start + " (" + ", ".join(spans) + ")?"


def views(rows):
    """Show one member of each adjacent pair at a time. Never alter the cells."""
    n = len(rows)
    if n < 4:
        raise ValueError("use at least four distinct rows")
    # Each row occurs in at least 2 * floor(n / 2) - 1 views, 14 times per view.
    if len(encoded(rows)) * 14 * (n // 2 * 2 - 1) > MAX_BYTES:
        raise ValueError("the visible rows alone exceed the 64 MiB request limit. Choose a smaller table.")
    for start in range(0, n - 1, 2):
        pair = rows[start:start + 2]
        anchor = rows[(start + 2) % n]
        for side in range(2):
            visible = rows[:start] + [pair[side]] + rows[start + 2:]
            yield start // 2 + 1, side, pair, anchor, visible


def cases(group, side, pair, anchor, doc):
    for lang, template in PROMPTS.items():
        for target in [*pair, None]:
            selectors = (("control", anchor, anchor),) if target is None else (
                ("both", target, target), ("code", target, anchor), ("name", anchor, target))
            for contrast, by_id, by_name in selectors:
                missing = target is not None and target != pair[side]
                same = by_id == by_name
                query = dict(id=by_id["id"], label=by_name["label"])
                q = dict(lang=lang, doc=doc, question=template.format(**query), query=query)
                gold = dict(status="unknown", value=None, unit=None, citations=[], pair=None)
                if not missing:
                    gold["pair"] = f"{doc}-{lang}-" + ("anchor" if by_id == anchor else "target")
                    if same:
                        gold.update(status="answer", value=by_id["value"], unit=by_id["unit"],
                                    citations=[by_id["id"]])
                    else:
                        gold.update(status="conflict", citations=[by_id["id"], by_name["id"]])
                factors = dict(group=group, target=target["id"] if target else None,
                               anchor=anchor["id"], contrast=contrast,
                               second=missing if target else bool(side))
                yield q, gold, factors


def build(table: Path, folder: Path, *, orders=False) -> tuple[Study, dict]:
    """The caller supplies an empty staging directory. Keep factors out of Reader.zip."""
    rows = read_table(table)
    documents = folder / "suite" / "documents"
    documents.mkdir(parents=True)
    questions, references, factors = [], [], {}
    for group, side, pair, anchor, visible in views(rows):
        doc = "view-" + digest(encoded(visible))[:16]
        for q, gold, meta in cases(group, side, pair, anchor, doc):
            for first in ORDERS if orders else (None,):
                uid = f"f{len(questions) + 1:04d}"
                prompt, key, info = q, gold, meta
                if first:
                    prompt = dict(q, question=reordered(q, first))
                    if gold["pair"]:
                        key = dict(gold, pair=gold["pair"] + "-" + first)
                    info = dict(meta, first=first)
                questions.append(dict(prompt, id=uid))
                references.append(dict(key, id=uid))
                factors[uid] = info
        with (documents / (doc + ".csv")).open("x", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(visible)
    write_jsonl(folder / "suite/questions.jsonl", questions)
    write_jsonl(folder / "suite/gold.jsonl", references)
    (folder / "factors.json").write_bytes(encoded(factors) + b"\n")
    study = Study.create({"custom": load_suite(folder / "suite")})
    if len(study.packet.records) != 28 * (len(rows) // 2) * (2 if orders else 1):
        raise ValueError("unexpected number of registered questions")
    return study, factors


def demo(folder: Path, study: Study, factors, *, orders=False):
    """Run two deterministic example readers on the sealed questions alone."""
    from veritas import wordings
    from veritas.protocol import Requests
    from veritas.study import example
    from veritas.study_checks import Checks, write_checks
    from veritas.study_metrics import score, write_report
    from veritas.study_review import write_review
    from . import evidence_checks, filtered_review, order_review

    packet = Requests.load(folder / "Reader.zip")
    runs = [example(packet, method) for method in ("id", "both")]
    destination = folder / "demo"
    destination.mkdir()
    report, cases = score(study, runs)
    write_report(destination, report, cases)
    grouping = wordings.group_requests(study, required=2) if orders else None
    analysis = wordings.analyze(study, runs, cases, grouping) if orders else None
    if analysis:
        wordings.write(destination, analysis)
    write_checks(destination, report, cases, analysis, Checks(), junit=True, save_changes=True)
    write_review(destination, study, runs, report, cases, grouping, analysis)
    reviewer = order_review if orders else filtered_review
    for pos, run in enumerate(runs, 1):
        target = destination / ("id" if pos == 1 else "both")
        (target / "submission").mkdir(parents=True)
        run.write(target / "submission")
        rows = [c for c in cases if c["run"] == pos]
        evidence_checks.write(target, study, run, rows, number=pos)
        reviewer.write(target, study, factors, run, rows, number=pos)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--table", required=True, type=Path, help="trusted UTF-8 CSV with id,label,value,unit")
    parser.add_argument("--out", required=True, type=Path, help="new evaluator directory")
    parser.add_argument("--orders", action="store_true", help="compare two orders of the same words")
    parser.add_argument("--demo", action="store_true", help="score two local rules and write an offline comparison")
    args = parser.parse_args(argv)
    try:
        with _new_output(args.out) as temp:
            study, factors = build(args.table, temp, orders=args.orders)
            study.packet.write_zip(temp / "Reader.zip")
            study.verify(temp / "Reader.zip")
            if args.demo:
                report = demo(temp, study, factors, orders=args.orders)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    print("Questions", len(study.packet.records))
    print("Requests SHA-256", study.packet.sha256)
    if args.demo:
        for rule, record in zip(("id", "both"), report["runs"], strict=True):
            c = record["counts"]
            print(f"Rule {rule} · {c['passed']}/{c['total']} exact · {c['unsupported_number']} unsupported numbers")
        print(args.out / "demo" / "review.html")
    print("Only Reader.zip and any required credit belong with a reader. Keep the evaluator directory private.")


if __name__ == "__main__":
    main()
