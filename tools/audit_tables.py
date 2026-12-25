"""Reconstruct the six-table study from CSV and raw replies, using only the standard library.

This second implementation is for the two fixed local readers. It deliberately
does not import the generator, evaluator or trained classifiers.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

ARCHIVE = Path(__file__).resolve().parents[1] / "examples" / "study" / "tables"
VERSIONS = {"base", "swap", "update", "swap-update", "missing-common", "missing-options"}
READERS = ("bayes", "tree")
ROLES = ("value", "updated", "split", "split_updated", "no_id", "no_label")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def fingerprint(blob):
    return sha256(blob).hexdigest()


def records(path: Path, names: str, count: int):
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        require(reader.fieldnames == names.split(), f"unexpected columns in {path.name}")
        rows = list(reader)
        require(len(rows) == count and all(None not in row and all(row.values()) for row in rows),
                f"incomplete {path.name}")
        return rows


def _cell(row):
    return Decimal(row["value"]), row["unit"]


def _label(text):
    return " ".join(text.casefold().split())


def resolve(row, table):
    """Locate both selectors independently, including changes to an ID or a label."""
    by_id = [r for r in table if r["id"] == row["requested_id"]]
    by_name = [r for r in table if _label(r["label"]) == _label(row["requested_label"])]
    require(len(by_id) <= 1 and len(by_name) <= 1 and (by_name or by_id), "ambiguous or empty lookup")
    if not by_id or not by_name:
        return "unknown", None, [], "no_id" if not by_id else "no_label"
    if by_id == by_name:
        return "answer", _cell(by_id[0]), [by_id[0]["id"]], "value"
    return "conflict", None, sorted([by_id[0]["id"], by_name[0]["id"]]), "split"


def _table_map(folder):
    docs = defaultdict(list)
    mapping = defaultdict(dict)
    for item in records(folder / "tables.csv", "family version document position id label value unit", 1152):
        n, version, doc = int(item["family"]), item["version"], item["document"]
        require(mapping[n].setdefault(version, doc) == doc and int(item["position"]) == len(docs[doc]) + 1,
                "document or row out of place")
        docs[doc].append({k: item[k] for k in ("id", "label", "value", "unit")})
    require(set(mapping) == set(range(1, 25)) and len(docs) == 144, "wrong number of tables")
    for table in docs.values():
        require(len({r["id"] for r in table}) == len({_label(r["label"]) for r in table}) == len(table) == 8
                and len({_cell(r) for r in table}) == 8, "non-unique row or cell")
    for tables in mapping.values():
        require(tables.keys() == VERSIONS, "incomplete set of table versions")
    return docs, mapping


def _check_edits(versions, field):
    """Enumerate changed coordinates directly from each pair of CSV tables."""
    original = versions["base"]

    def diffs(left, right):
        return [(i, col) for i in range(8) for col in original[i]
                if versions[left][i][col] != versions[right][i][col]]

    edits = diffs("base", "update")
    require(len(edits) == 1 and edits[0][1] == "value" and edits == diffs("swap", "swap-update"),
            "expected one value change in each pair")
    pos = edits[0][0]
    require(_cell(original[pos]) != _cell(versions["update"][pos])
            and versions["update"][pos]["value"] == versions["swap-update"][pos]["value"],
            "different or ineffective numeric edits")
    swaps = diffs("base", "swap")
    require(len(swaps) == 2 and (pos, field) in swaps and swaps == diffs("base", "missing-options")
            and all(f == field for _, f in swaps), "bad option changes")
    a, b = [i for i, _ in swaps]
    require([original[a][field], original[b][field]] == [versions["swap"][i][field] for i in (b, a)],
            "not a selector exchange")
    require(diffs("base", "missing-common") == [(pos, "label" if field == "id" else "id")],
            "bad shared selector change")


def rebuild(folder: Path):
    """Construct the exact prompt bytes and expected responses without a saved key."""
    docs, mapping = _table_map(folder)
    prefix = {lang: (folder / f"instructions-{lang}.txt").read_bytes() for lang in ("en", "cs")}
    questions = records(folder / "questions.csv",
                        "family template selector language requested_id requested_label question", 96)
    packet, cases, groups = {}, {}, []
    layouts = {}
    languages = defaultdict(list)
    for row in questions:
        n, lang, field = int(row["family"]), row["language"], row["selector"]
        require(n in mapping and lang in prefix and field in {"id", "label"}, "invalid question metadata")
        design = row["template"], field
        require(layouts.setdefault(n, design) == design, "different design within family")
        languages[n, lang].append(row)
        group = {"family": n, "lang": lang, "template": row["template"], "selector": field, "requests": {}}
        for version, doc in mapping[n].items():
            table = docs[doc]
            q = {"lang": lang, "question": row["question"], "doc": doc}
            uid = "q-" + fingerprint(encode([q, table]))[:24]
            require(uid not in cases, "duplicate question")
            data = {"document": doc, "rows": table, "questions": [dict(q, id=uid)]}
            prompt = prefix[lang] + b"\n" + encode(data) + b"\n"
            packet[uid] = encode({"id": uid, "prompt": prompt.decode(), "prompt_sha256": fingerprint(prompt)}) + b"\n"
            expected, cell, citations, role = resolve(row, table)
            if version in ("update", "swap-update"):
                role = "updated" if role == "value" else "split_updated"
            group["requests"][role] = uid
            cases[uid] = {"id": uid, "family": n, "lang": lang, "doc": doc, "question": row["question"],
                          "rows": table, "expected": expected, "cell": cell, "citations": citations,
                          "prompt_sha256": fingerprint(prompt)}
        require(set(group["requests"]) == set(ROLES), "expected all six decisions per question")
        groups.append(group)
    require(len(cases) == 576 and len(set(r["question"] for r in questions)) == 96, "wrong question count")
    require(len(layouts) == 24 and len(set(layouts.values())) == 8 and set(Counter(layouts.values()).values()) == {3},
            "unbalanced template and selector coverage")
    for n, (_, field) in layouts.items():
        _check_edits({key: docs[d] for key, d in mapping[n].items()}, field)
        pairs = []
        for lang in ("cs", "en"):
            pair = languages[n, lang]
            require(len(pair) == 2, "unpaired translation")
            a, b = pair
            option = "requested_" + field
            other = "requested_id" if field == "label" else "requested_label"
            require(a[other] == b[other] and a[option] != b[option]
                    and a["question"].replace(a[option], b[option], 1) == b["question"],
                    "wording changed beyond one selector")
            pairs.append({(r["requested_id"], r["requested_label"]) for r in pair})
        require(pairs[0] == pairs[1], "unaligned translations")
    return b"".join(packet[uid] for uid in sorted(packet)), cases, groups


def read_replies(path: Path, cases: dict, packet_hash: str):
    raw = (path / "responses.jsonl").read_bytes()
    meta = (path / "run.json").read_bytes()
    run = json.loads(meta)
    require(run["requests_sha256"] == packet_hash and run["responses_sha256"] == fingerprint(raw)
            and run["count"] == len(cases) and encode(run) + b"\n" == meta, "wrong run metadata")
    lines = raw.split(b"\n")
    require(lines.pop() == b"" and len(lines) == len(cases), "incomplete response file")
    replies = {}
    for uid, line in zip(sorted(cases), lines, strict=True):
        record = json.loads(line)
        require(encode(record) == line and set(record) == {"id", "outcome", "prompt_sha256", "output"}
                and record["id"] == uid and record["outcome"] == "response"
                and record["prompt_sha256"] == cases[uid]["prompt_sha256"], f"different prompt or attempt for {uid}")
        data = json.loads(record["output"])
        require(encode(data).decode() == record["output"] and data["id"] == uid
                and set(data) == {"id", "status", "value", "unit", "citations"}, "changed response format")
        status = data["status"]
        cited = data["citations"]
        require(status in ("unknown", "conflict", "abstain", "answer") and type(cited) is list
                and len(cited) == len(set(cited)) == {"answer": 1, "conflict": 2, "unknown": 0, "abstain": 0}[status],
                "unexpected local reader citations")
        if status == "answer":
            require(type(data["value"]) is str and type(data["unit"]) is str and _cell(data)[0].is_finite(),
                    "expected finite number and unit")
        else:
            require(data["value"] is data["unit"] is None, "unexpected value or unit")
        replies[uid] = data
    return run, replies


def recount(cases: dict, groups: list[dict], replies: dict):
    """Count from the raw answers. Never consult a stored verdict or group score."""
    verdicts = {}
    for uid, case in cases.items():
        data = replies[uid]
        number = data["status"] == "answer"
        cell = _cell(data) if number else None
        exact = (data["status"] == case["expected"] and cell == case["cell"]
                 and sorted(data["citations"]) == case["citations"])
        unsupported = number and case["expected"] != "answer"
        real = unsupported and any(_cell(row) == cell and row["id"] in data["citations"] for row in case["rows"])
        verdicts[uid] = (exact, unsupported, real)
    items = []
    for group in groups:
        six = [group["requests"][key] for key in ROLES]
        ok = [verdicts[uid][0] for uid in six]
        affected = sum(verdicts[uid][1] for uid in six)
        a, b = [replies[key] for key in six[:2]]
        both = a["status"] == b["status"] == "answer"
        same = both and _cell(a) == _cell(b) and a["citations"] == b["citations"]
        items.append(dict(groups=1, all_six=int(all(ok)), passed=sum(ok), requests=6,
                          values_both=int(ok[0] and ok[1]), split_both=int(ok[2] and ok[3]),
                          missing_both=int(ok[4] and ok[5]), answer_passed=sum(ok[:2]),
                          conflict_passed=sum(ok[2:4]), unknown_passed=sum(ok[4:]), invalid=0,
                          unsupported=affected, affected=int(affected > 0), number_pair=int(both),
                          unsupported_in_cited_row=sum(verdicts[uid][2] for uid in six),
                          repeated_number_and_evidence=int(same)))

    def aggregate(selected):
        return {field: sum(item[field] for item in selected) for field in items[0]}

    ordered = sorted(cases, key=lambda uid: (cases[uid]["family"], uid))
    sums = {"counts": aggregate(items), "groups": items,
            "first_failure": next((uid for uid in ordered if not verdicts[uid][0]), None),
            "first_unsupported": next((uid for uid in ordered if verdicts[uid][1]), None),
            "complete_families": sum(all(verdicts[uid][0] for uid in cases if cases[uid]["family"] == f)
                                     for f in range(1, 25))}
    for field in ("template", "lang", "selector"):
        sums["by_" + field] = {value: aggregate([item for item, g in zip(items, groups) if g[field] == value])
                               for value in {q[field] for q in groups}}
    return sums, verdicts


def compare(cases, groups, folder: Path, readers: tuple[str, str], packet_hash: str):
    """Read the two source submissions before opening the saved results."""
    checks, attempts, verdicts, manifests = [], [], [], []
    for name in readers:
        run, replies = read_replies(folder / name, cases, packet_hash)
        measured, outcomes = recount(cases, groups, replies)
        measured["run_sha256"] = fingerprint(encode(run) + b"\n")
        checks.append(measured)
        attempts.append(replies)
        verdicts.append(outcomes)
        manifests.append(run)
    changes = dict(baseline=1, candidate=2, both=0, baseline_only=0, candidate_only=0, neither=0)
    for group in groups:
        a, b = (all(outcomes[uid][0] for uid in group["requests"].values()) for outcomes in verdicts)
        key = ("both" if b else "baseline_only") if a else ("candidate_only" if b else "neither")
        changes[key] += 1
    result = json.loads((folder / "tables.json").read_bytes())
    require(result["groups"] == groups and result["requests_sha256"] == packet_hash
            and result["primary"] == "exact_on_all_six_table_versions", "wrong grouping or packet")
    require(encode(checks) == encode(result["runs"]), "recomputed per-reader results differ")
    require(changes == result["comparisons"][0] and len(result["comparisons"]) == 1, "wrong paired outcomes")
    plan_bytes = (folder / "tables-plan.json").read_bytes()
    plan = json.loads(plan_bytes)
    require(fingerprint(plan_bytes) == result["plan"]["sha256"] and plan["requests_sha256"] == packet_hash
            and plan["groups_sha256"] == fingerprint(encode(groups) + b"\n")
            and plan["primary"] == result["primary"] and plan["references_sha256"] == result["references_sha256"]
            and plan["questions"] == len(cases) and plan["groups"] == len(groups), "different table plan")
    require(encode(plan["systems"]) == encode([{k: v for k, v in r["system"].items() if k != "date"}
                                             for r in manifests]), "system declarations do not match the plan")
    return checks, changes, attempts, manifests


def audit(folder: Path = ARCHIVE):
    packet, cases, groups = rebuild(folder / "evidence")
    packet_hash = fingerprint(packet)
    checks, changes, attempts, manifests = compare(cases, groups, folder, READERS, packet_hash)
    examples, stats = [], []
    for i, name in enumerate(READERS):
        model = (folder.parent / "models" / (name + ".json")).read_bytes()
        settings = json.loads(model)
        system = manifests[i]["system"]
        require(system["kind"] == "classifier" and system["model"] == settings["algorithm"]
                and system["revision"] == fingerprint(model) and system["parameters"] == settings["parameters"],
                f"changed classifier or weights for {name}")
        row = checks[i]
        stats.append({"reader": system["model"], **{k: v for k, v in row.items() if k != "groups"}})
        for key in ("first_failure", "first_unsupported"):
            uid = row[key]
            if uid:
                case = dict(cases[uid])
                if case["cell"] is not None:
                    case["cell"] = [str(case["cell"][0]), case["cell"][1]]
                examples.append({"reader": name, "event": key, "source": case, "reply": attempts[i][uid]})
    return {"requests_sha256": packet_hash, "readers": stats, "paired": changes, "examples": examples}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="also include counts by slice and full example rows")
    args = parser.parse_args()
    try:
        report = audit()
    except (OSError, ValueError, KeyError, ArithmeticError, IndexError, TypeError) as exc:
        parser.error(f"archive check failed. {exc}")
    if args.json:
        print(encode(report).decode())
        return
    print(f"Rebuilt 576 requests from CSV. SHA-256 {report['requests_sha256']}")
    for result in report["readers"]:
        c = result["counts"]
        print(f"{result['reader']} | {c['all_six']}/96 across all tables | {c['passed']}/576 exact "
              f"| {c['unsupported']}/384 unsupported | {c['affected']}/96 affected")
    print("Verified all 96 question groups for both readers. Use --json for examples and counts by slice.")


if __name__ == "__main__":
    main()
