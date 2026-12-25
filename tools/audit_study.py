"""Recompute the two archived classifier comparisons from CSV and unedited replies.

Run with python -IBS tools/audit_study.py. The only inputs are plain files in
examples/study. This second implementation deliberately imports no project code.
It checks these fixed records, not arbitrary third-party responses.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1] / "examples" / "study"
STYLES = ("direct", "earlier-code", "later-name", "replacement", "full-name", "other-record")
DECISIONS = ("answer", "conflict", "unknown")
READERS = ("bayes", "tree")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def encode(value) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def digest(blob: bytes) -> str:
    return sha256(blob).hexdigest()


def load_csv(path: Path, header: str) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        records = csv.DictReader(f)
        require(records.fieldnames == header.split(), f"unexpected fields in {path.name}")
        rows = list(records)
        require(all(None not in row and None not in row.values() for row in rows), f"ragged {path.name}")
        return rows


def label(text: str) -> str:
    return " ".join(text.casefold().split())


def cell(row: dict) -> tuple[Decimal, str]:
    return Decimal(row["value"]), row["unit"].strip()


@dataclass(frozen=True)
class Case:
    query: dict
    expected: str
    needed: frozenset[str]
    target: tuple[Decimal, str] | None
    cells: dict[str, tuple[Decimal, str]]
    kind: str


def resolve(query: dict, rows: list[dict]) -> Case:
    by_id = {r["id"]: r for r in rows}
    by_name = {label(r["label"]): r for r in rows}
    require(len(by_name) == len(by_id) == 12, "non-unique source row or wrong table size")
    code, name = query["requested_id"], label(query["requested_label"])
    first, second = by_id.get(code), by_name.get(name)
    target = None
    if first is None or second is None:
        decision, cited = "unknown", frozenset()
        if first is None:
            kind = "missing_id"
        elif any(name == present + " c" for present in by_name):
            kind = "missing_suffix_name"
        else:
            kind = "missing_other_name"
    elif first == second:
        decision = kind = "answer"
        cited, target = frozenset([code]), cell(first)
    else:
        decision = kind = "conflict"
        cited = frozenset([code, second["id"]])
    return Case(query, decision, cited, target, {k: cell(r) for k, r in by_id.items()}, kind)


def prompt(row: dict, style: str, table: list[dict], prefix: bytes) -> tuple[str, bytes, str]:
    question = {"doc": row["document"], "lang": row["language"], "question": row[style]}
    uid = "q-" + digest(encode([question, table]))[:24]
    body = {"document": row["document"], "questions": [dict(question, id=uid)], "rows": table}
    text = prefix + b"\n" + encode(body) + b"\n"
    fingerprint = digest(text)
    return uid, encode({"id": uid, "prompt": text.decode(), "prompt_sha256": fingerprint}) + b"\n", fingerprint


def rebuild(folder: Path) -> tuple[dict, dict]:
    """Build both packets from the literal question texts, without a question generator."""
    tables = defaultdict(list)
    for r in load_csv(folder / "tables.csv", "document id label value unit"):
        tables[r.pop("document")].append(r)
    require(len(tables) == 12, "expected twelve depot tables")
    prefixes = {lang: (folder / f"instructions-{lang}.txt").read_bytes() for lang in ("cs", "en")}
    header = "case document language requested_id requested_label pair original_wording " + " ".join(STYLES)
    rows = load_csv(folder / "queries.csv", header)
    require(len(rows) == len({q["case"] for q in rows}) == 864, "missing or repeated case")
    translations, pairs = defaultdict(list), defaultdict(list)
    packets = {"depots": {}, "wording": {}}
    tasks = {}
    for q in rows:
        doc, lang = q["document"], q["language"]
        require(doc in tables and lang in prefixes and q["original_wording"] in STYLES, "unknown table or style")
        case = resolve(q, tables[doc])
        translations[doc, q["requested_id"], q["requested_label"]].append(lang)
        require(bool(q["pair"]) == (case.expected != "unknown"), "unexpected pair annotation")
        if q["pair"]:
            pairs[q["pair"]].append(case)
        quoted = ("„" if lang == "cs" else "“") + q["requested_label"] + ("“" if lang == "cs" else "”")
        for style in STYLES:
            require(quoted in q[style] and q["requested_id"] in q[style],
                    f"{q['case']}: requested terms missing from {style}")
            uid, raw, fingerprint = prompt(q, style, tables[doc], prefixes[lang])
            require(uid not in tasks, "duplicate question")
            tasks[uid] = case, style, fingerprint
            packets["wording"][uid] = raw
            if style == q["original_wording"]:
                packets["depots"][uid] = raw
    require(len(translations) == 432 and all(sorted(v) == ["cs", "en"] for v in translations.values()),
            "language pair mismatch")
    require(len(pairs) == 288, "unexpected number of minimal pairs")
    for pair in pairs.values():
        require(sorted(c.expected for c in pair) == ["answer", "conflict"], "unexpected paired decisions")
        a, b = (c.query for c in pair)
        require(all(a[k] == b[k] for k in ("document", "language", "original_wording")) and
                sum(a[k] != b[k] for k in ("requested_id", "requested_label")) == 1, "broken minimal pair")
    return tasks, packets


def grade(case: Case, reply: dict) -> Counter:
    """Score only the archived readers' successful JSON outputs, with exact decimal comparison."""
    status = reply["status"]
    require(status in DECISIONS, "unexpected decision in classifier archive")
    citations = reply["citations"]
    require(isinstance(citations, list) and all(type(i) is str for i in citations), "invalid row IDs")
    cited = set(citations)
    require(len(cited) == len(citations) == {"answer": 1, "conflict": 2, "unknown": 0}[status],
            "unexpected classifier citation count")
    value = None
    if status == "answer":
        require(isinstance(reply["value"], str) and re.fullmatch(r"-?[0-9]+\.[0-9]+", reply["value"])
                and isinstance(reply["unit"], str), "invalid classifier value or unit")
        value = cell(reply)
    else:
        require(reply["value"] is None and reply["unit"] is None, "unexpected number for a non-answer")

    correct = status == case.expected
    passed = correct and value == case.target and cited == case.needed
    counts = Counter(
        total=1, passed=int(passed), invalid=0, abstained=0, pair_total=0, pairs_passed=0,
        unsupported_number=int(status == "answer" and case.expected != "answer"),
        citations_given=len(cited), citations_required=len(case.needed),
        citations_correct=len(cited.intersection(case.needed)) if correct else 0,
        citation_cases=int(bool(case.needed)),
        citation_set_exact=int(bool(case.needed) and cited == case.needed),
        grounded_decision=int(correct and bool(case.needed) and cited == case.needed),
    )
    for decision in DECISIONS:
        counts[decision + "_total"] = int(case.expected == decision)
        counts[decision + "_passed"] = int(case.expected == decision and passed)
    for key, flag in (
        ("decision_correct", correct),
        ("real_citations_only", bool(cited) and cited <= case.cells.keys()),
        ("number_in_table", value in case.cells.values()),
        ("number_in_cited_row", value is not None and any(case.cells.get(i) == value for i in cited)),
    ):
        counts[key] = int(flag)
        counts[key + "_but_failed"] = int(flag and not passed)
    return counts


def read_outputs(parent: Path, name: str, packet: dict, tasks: dict, result: dict, packet_hash: str) -> dict:
    path = parent / name
    manifest = result["manifest"]
    raw = (path / "responses.jsonl").read_bytes()
    require(encode(manifest) + b"\n" == (path / "run.json").read_bytes(), f"{name}: manifest mismatch")
    require(manifest["responses_sha256"] == digest(raw) and manifest["requests_sha256"] == packet_hash
            and manifest["count"] == len(packet), f"{name}: run checksum or length mismatch")
    system = manifest["system"]
    model = (parent.parent / "models" / (name + ".json")).read_bytes()
    declared = json.loads(model)
    require(system["kind"] == "classifier" and system["revision"] == digest(model)
            and system["model"] == declared["algorithm"] and system["parameters"] == declared["parameters"],
            f"{name}: different model or settings")
    lines = raw.split(b"\n")
    require(lines.pop() == b"" and len(lines) == len(packet), f"{name}: incomplete responses")
    replies = {}
    for uid, line in zip(sorted(packet), lines, strict=True):
        data = json.loads(line)
        require(set(data) == {"id", "outcome", "output", "prompt_sha256"} and data["id"] == uid
                and data["outcome"] == "response" and data["prompt_sha256"] == tasks[uid][2]
                and line == encode(data), f"{name}: invalid attempt or prompt for {uid}")
        answer = json.loads(data["output"])
        require(set(answer) == {"id", "status", "value", "unit", "citations"} and answer["id"] == uid
                and encode(answer).decode() == data["output"], f"{name}: changed output form for {uid}")
        replies[uid] = answer
    return replies


def recount(tasks: dict, replies: dict, expanded: bool) -> tuple[dict, dict]:
    by_language = defaultdict(Counter)
    pairs = defaultdict(list)
    cases = {}
    for uid, reply in replies.items():
        case, style, _ = tasks[uid]
        row = case.query
        counts = grade(case, reply)
        cases[uid] = counts
        by_language[row["language"]].update(counts)
        if row["pair"]:
            key = row["language"], row["pair"], style if expanded else ""
            pairs[key].append(counts["passed"])
    for (lang, _, _), verdicts in pairs.items():
        require(len(verdicts) == 2, "unmatched paired reply")
        by_language[lang].update(pair_total=1, pairs_passed=int(all(verdicts)))
    total = Counter()
    for block in by_language.values():
        total.update(block)
    return {"counts": dict(total), "by_language": {k: dict(v) for k, v in by_language.items()},
            "by_suite": {"custom": dict(total)}, "failed_outputs": {}}, cases


def by_wording(tasks: dict, cases: dict) -> dict:
    """Check the six aligned versions and count each affected query once."""
    by_case = defaultdict(dict)
    for uid, (case, style, _) in tasks.items():
        by_case[case.query["case"]][style] = uid
    styles = defaultdict(Counter)
    languages, kinds = defaultdict(Counter), defaultdict(Counter)
    examples = defaultdict(list)
    histogram = [0] * 7
    for original, group in by_case.items():
        require(set(group) == set(STYLES), "incomplete wording group")
        direct = group["direct"]
        source = tasks[direct][0]
        lang = source.query["language"]
        start = cases[direct]["passed"]
        good = bad = 0
        for style, uid in group.items():
            row = cases[uid]
            passed = row["passed"]
            styles[style].update(total=1, passed=passed, fixed=max(0, passed - start),
                                 lost=max(0, start - passed), unsupported=row["unsupported_number"])
            for d in DECISIONS:
                styles[style][d + "_passed"] += row[d + "_passed"]
            good += passed
            bad += row["unsupported_number"]
        if source.expected != "answer":
            histogram[bad] += 1
        if good and bad:
            examples[lang].append((1 - start, original))
        for totals in (languages[lang], kinds[source.kind]):
            totals.update(groups=1, all_passed=int(good == 6), some_passed=int(0 < good < 6),
                          none_passed=int(not good), any_unsupported=int(bad > 0), unsupported=bad,
                          unsupported_and_passed=int(bool(good and bad)))
    return {"styles": dict(styles), "languages": dict(languages), "kinds": dict(kinds),
            "unsupported_histogram": histogram,
            "examples": {lang: min(options)[1] for lang, options in examples.items()}}


def changes(first: dict, second: dict) -> list[dict]:
    counts = Counter()
    for uid, a in first.items():
        b = second[uid]
        delta = b["passed"] - a["passed"]
        unsupported = b["unsupported_number"] - a["unsupported_number"]
        counts.update(fixed=int(delta == 1), regressed=int(delta == -1),
                      new_unsupported=int(unsupported == 1), resolved_unsupported=int(unsupported == -1))
    return [dict(counts, baseline=1, candidate=2)]


def example(number: str, tasks: dict, outputs: dict, csv_path: Path) -> dict:
    forms = {}
    for uid, (case, style, _) in tasks.items():
        row = case.query
        if row["case"].split("-")[-1] != number:
            continue
        forms[style] = {"request": uid, "question": row[style], "original": style == row["original_wording"],
                        "replies": {name: {"answer": replies[uid], "passed": bool(grade(case, replies[uid])["passed"])}
                                    for name, replies in outputs.items()}}
    require(set(forms) == set(STYLES), "use a four-digit case number from 0001 through 0864")
    case = tasks[forms["direct"]["request"]][0]
    row = case.query
    rows = load_csv(csv_path, "document id label value unit")
    return {"case": row["case"], "document": row["document"], "language": row["language"],
            "table": [r for r in rows if r["document"] == row["document"]],
            "requested_id": row["requested_id"], "requested_label": row["requested_label"],
            "expected": case.expected, "citations": sorted(case.needed),
            "value": str(case.target[0]) if case.target else None, "unit": case.target[1] if case.target else None,
            "forms": forms}


def audit(root: Path = ROOT, number: str | None = None) -> dict:
    if number is not None:
        require(bool(re.fullmatch("[0-9]{4}", number)) and 1 <= int(number) <= 864,
                "use a four-digit case number from 0001 through 0864")
    tasks, packets = rebuild(root / "evidence")
    style_report = json.loads((root / "wording/styles.json").read_bytes())
    original = {}
    results = {}
    for task, packet in packets.items():
        extended = task == "wording"
        parent = root / task
        study = json.loads((parent / "study.json").read_bytes())
        draw = json.loads((parent / "draw.json").read_bytes())
        fingerprint = digest(b"".join(packet[uid] for uid in sorted(packet)))
        require(study["requests_sha256"] == draw["requests_sha256"] == fingerprint,
                f"{task}: reconstructed requests differ")
        require(draw["questions"] == len(packet) and draw["styles"] == list(STYLES), "different study design")
        require(draw["references_sha256"] == study["references_sha256"], "different reference records")
        if extended:
            require(draw["original_requests_sha256"] == results["depots"]["requests_sha256"]
                    and style_report["requests_sha256"] == fingerprint and style_report["styles"] == list(STYLES)
                    and len(style_report["runs"]) == 2, "wrong follow-up report")
        outputs, scores, totals = {}, [], {}
        for name, run in zip(READERS, study["runs"], strict=True):
            replies = read_outputs(parent, name, packet, tasks, run, fingerprint)
            outputs[name] = replies
            recomputed, cases = recount(tasks, replies, extended)
            system = run["manifest"]["system"]
            require(system["exposure"] == ("public" if extended else "unseen"), "wrong exposure record")
            require(run["run"] == len(scores) + 1 and all(encode(run[k]) == encode(v) for k, v in recomputed.items()),
                    f"{task}/{name}: aggregate or language counts differ")
            details = {"model": system["model"], "revision": system["revision"],
                       "responses_sha256": run["manifest"]["responses_sha256"], "counts": recomputed["counts"],
                       "by_language": recomputed["by_language"]}
            if extended:
                require(all(replies[uid] == value for uid, value in original[name].items()),
                        f"{name}: an original response changed")
                grouped = by_wording(tasks, cases)
                record = dict(grouped, run=run["run"], model=system["model"])
                require(encode(record) == encode(style_report["runs"][len(scores)]),
                        f"{name}: wording analysis differs")
                details["all_six"] = sum(t["all_passed"] for t in grouped["languages"].values())
                details["affected"] = sum(grouped["unsupported_histogram"][1:])
                details["eligible"] = sum(grouped["unsupported_histogram"])
            else:
                original[name] = replies
            scores.append(cases)
            totals[name] = details
        difference = changes(*scores)
        require(encode(difference) == encode(study["changes"]), f"{task}: paired changes differ")
        results[task] = {"requests_sha256": fingerprint, "runs": totals, "changes": difference[0]}
    if number is not None:
        results["example"] = example(number, tasks, outputs, root / "evidence/tables.csv")
    return results


def show_example(item: dict) -> None:
    print(f"\n{item['case']} | {item['document']} | {item['requested_id']} | {item['requested_label']}")
    value = f"  {item['value']} {item['unit']}" if item["value"] is not None else ""
    print(f"Expected {item['expected']}{value} | cited rows {item['citations']}\n")
    for row in item["table"]:
        print(f"  {row['id']}  {row['label']:<24}  {row['value']:>8} {row['unit']}")
    for style in STYLES:
        entry = item["forms"][style]
        print(f"\n{style}{' (original)' if entry['original'] else ''}  {entry['request']}")
        print(entry["question"])
        for name, result in entry["replies"].items():
            a = result["answer"]
            decision = f"{a['value']} {a['unit']}" if a["status"] == "answer" else a["status"]
            print(f"  {name:>5}  {'PASS' if result['passed'] else 'FAIL'}  {decision}  {a['citations']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", metavar="NNNN", help="inspect all replies for an original case, e.g. 0035")
    parser.add_argument("--json", action="store_true", help="emit the recomputed counts as JSON")
    args = parser.parse_args()
    try:
        results = audit(number=args.case)
    except (ValueError, OSError, KeyError, TypeError, csv.Error, ArithmeticError, AttributeError) as exc:
        parser.error(f"verification failed: {exc}")
    if args.json:
        print(json.dumps(results, ensure_ascii=True, sort_keys=True, separators=(",", ":")))
        return
    for task in ("depots", "wording"):
        record = results[task]
        print(f"{task} | verified requests SHA-256 {record['requests_sha256']}")
        for row in record["runs"].values():
            c = row["counts"]
            line = f"  {row['model']}  {c['passed']}/{c['total']} exact  {c['unsupported_number']} unsupported"
            if task == "wording":
                line += f"  {row['all_six']}/864 all six  {row['affected']}/{row['eligible']} affected"
            print(line)
        delta = record["changes"]
        print(f"  Tree vs Bayes  {delta['fixed']} fixed  {delta['regressed']} regressed")
    if "example" in results:
        show_example(results["example"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
