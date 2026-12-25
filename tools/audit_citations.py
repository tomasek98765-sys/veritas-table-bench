"""Recount the Veritas 0.3.0 citation checks offline. No project imports or inference."""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

SOURCE = "8987f4a8a0368ae62cac5292fee4246539041774"
RELEASE = "93218d9d50d9dfa050471470bb6b4343e51654ea54ae4eeea56b99906977fd7a"
INPUTS = "93ea3772b6d595fcf666b4ee2aa8596f72751c02e739c6f62da40576bf4726c3"
TASKS = {"Depots-864": "depots", "Wordings-5184": "wording", "Tables-576": "tables",
         "Territories-80": "territories"}
MODELS = {"bayes": "BernoulliNB", "tree": "DecisionTreeClassifier"}
STYLES = ("direct", "earlier-code", "later-name", "replacement", "full-name", "other-record")
COUNTS = {"answer": 1, "conflict": 2, "unknown": 0}
BASE = "examples/study/"
ANNOTATIONS = ("evidence/queries.csv", "tables/evidence/questions.csv",
               "tables/evidence/tables.csv", "territories/questions.jsonl")
LIMIT = 16 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def read(path):
    require(path.is_file() and not path.is_symlink(), f"expected a regular file named {path.name}")
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    require(len(data) <= LIMIT, "unexpected input size")
    return data


def packet_root(task):
    return f"reader-tasks/{task}.zip/" + ("Reader/" if task == "Territories-80" else task + "/")


def collect(fetch):
    """Fetch only 20 annotation and response files and 12 packet members."""
    files = {BASE + name: fetch(BASE + name) for name in ANNOTATIONS}
    for task, study in TASKS.items():
        for reader in MODELS:
            for name in ("responses.jsonl", "run.json"):
                key = f"{BASE}{study}/{reader}/{name}"
                files[key] = fetch(key)
        directory = packet_root(task).removeprefix(f"reader-tasks/{task}.zip/")
        with ZipFile(BytesIO(fetch(f"reader-tasks/{task}.zip"))) as packet:
            names = {directory + name for name in ("requests.jsonl", "TASK.txt", "packet.json")}
            require(len(packet.infolist()) == 3 and set(packet.namelist()) == names,
                    f"unexpected packet members for {task}")
            for item in packet.infolist():
                require(item.file_size <= LIMIT, "oversized packet member")
                files[f"reader-tasks/{task}.zip/{item.filename}"] = packet.read(item)
    fingerprint = sha256(b"".join(path.encode() + b"\0" + sha256(blob).digest()
                                   for path, blob in sorted(files.items()))).hexdigest()
    require(fingerprint == INPUTS, "data differ from the 32 original 0.3.0 inputs")
    return files


def inputs(path: Path, packets: Path | None = None):
    """The complete ZIP is verified before any member is read. Never extract or execute it."""
    if path.is_file():
        require(packets is None, "--packets applies to a source directory only")
        blob = read(path)
        require(sha256(blob).hexdigest() == RELEASE, "expected the exact Veritas-0.3.0.zip SHA-256")
        with ZipFile(BytesIO(blob)) as archive:
            return collect(lambda name: archive.read("Veritas-0.3.0/" + name))
    require(path.is_dir(), "provide Veritas-0.3.0.zip or its extracted directory")

    def local(name):
        if packets is not None and name.startswith("reader-tasks/"):
            folder, name = packets, name.removeprefix("reader-tasks/")
        else:
            folder = path
        item = folder / name
        require(item.resolve().is_relative_to(folder.resolve()), "input leaves the selected folder")
        return read(item)

    return collect(local)


def rows(data):
    return csv.DictReader(StringIO(data.decode("utf-8"), newline=""))


def selectors(files, task):
    """Map each verbatim prompt to its annotated compound lookup without using saved scores."""
    result = {}
    if task in ("Depots-864", "Wordings-5184"):
        for row in rows(files[BASE + ANNOTATIONS[0]]):
            styles = (row["original_wording"],) if task == "Depots-864" else STYLES
            for style in styles:
                key = row["document"], row["language"], row[style]
                require(key not in result, "ambiguous depot annotation")
                result[key] = row["requested_id"], row["requested_label"]
    elif task == "Tables-576":
        families = {}
        for row in rows(files[BASE + ANNOTATIONS[2]]):
            families.setdefault(row["family"], set()).add(row["document"])
        for row in rows(files[BASE + ANNOTATIONS[1]]):
            for table in families[row["family"]]:
                key = table, row["language"], row["question"]
                require(key not in result, "ambiguous table annotation")
                result[key] = row["requested_id"], row["requested_label"]
    else:
        require(task == "Territories-80", "unknown study")
        for item in files[BASE + ANNOTATIONS[3]].splitlines():
            row = json.loads(item)
            key = row["doc"], row["lang"], row["question"]
            require(key not in result, "ambiguous district annotation")
            result[key] = row["query"]["id"], row["query"]["label"]
    return result


def normalized(text):
    return " ".join(text.casefold().split())


def cell(row):
    value = Decimal(row["value"])
    require(value.is_finite() and bool(row["unit"]), "invalid source value")
    return value, row["unit"]


@dataclass(frozen=True)
class Reference:
    status: str
    citations: frozenset
    target: tuple | None
    cells: dict
    equal_conflict: bool


def resolve(table, code, name):
    cells = {r["id"]: cell(r) for r in table}
    ids = {normalized(r["label"]): r["id"] for r in table}
    require(len(cells) == len(ids) == len(table), "ambiguous source table")
    label_id = ids.get(normalized(name))
    if code not in cells or label_id is None:
        return Reference("unknown", frozenset(), None, cells, False)
    if label_id == code:
        return Reference("answer", frozenset({code}), cells[code], cells, False)
    return Reference("conflict", frozenset({code, label_id}), None, cells, cells[code] == cells[label_id])


def evaluate(ref, result):
    """Do not consult the expected row IDs until the final check."""
    status = result["status"]
    ids = result["citations"]
    require(status in COUNTS and isinstance(ids, list) and all(type(uid) is str for uid in ids),
            "unexpected reply structure")
    cited = set(ids)
    require(len(ids) == len(cited) == COUNTS[status], "unexpected number of citations")
    value = None
    if status == "answer":
        value = cell(result)
    else:
        require(result["value"] is None and result["unit"] is None, "unexpected number for a non-answer")
    consistent = cited.issubset(ref.cells) and (status != "answer" or value == ref.cells[ids[0]])
    answer = consistent and status == ref.status and value == ref.target
    exact = answer and cited == ref.citations
    return {
        "expected": ref.status, "given": status, "equal_conflict": ref.equal_conflict,
        "row_consistent": consistent, "answer_consistent": answer, "exact": exact,
        "numeric_match": status == "answer" and consistent,
        "unsupported_number": status == "answer" and ref.status != "answer",
        "required": sorted(ref.citations), "cited": sorted(cited),
    }


def by_id(lines, count):
    items = {}
    for line in lines.splitlines():
        record = json.loads(line)
        key = record["id"]
        require(key not in items, "duplicate request or response")
        items[key] = record
    require(len(items) == count, "incomplete coverage")
    return items


def replies(files, task, prompts, requests):
    raw = {}
    for name, model in MODELS.items():
        prefix = BASE + TASKS[task] + "/" + name + "/"
        manifest = json.loads(files[prefix + "run.json"])
        data = files[prefix + "responses.jsonl"]
        system = manifest["system"]
        require(system["kind"] == "classifier" and system["model"] == model
                and manifest["count"] == len(requests)
                and manifest["requests_sha256"] == sha256(prompts).hexdigest()
                and manifest["responses_sha256"] == sha256(data).hexdigest(),
                "reader manifest differs from the source files")
        records = by_id(data, len(requests))
        require(records.keys() == requests.keys(), "wrong set of requests")
        raw[name] = records
    return raw


def study(files, task, previous):
    prefix = packet_root(task)
    prompts = files[prefix + "requests.jsonl"]
    manifest = json.loads(files[prefix + "packet.json"])
    count = int(task.split("-")[-1])
    require(manifest["requests_sha256"] == sha256(prompts).hexdigest() and manifest["count"] == count,
            "wrong prompt packet")
    requests = by_id(prompts, count)
    saved = replies(files, task, prompts, requests)
    annotations = selectors(files, task)
    overlap = set()
    decisions = []
    for uid, request in sorted(requests.items()):
        prompt = request["prompt"]
        digest = sha256(prompt.encode()).hexdigest()
        require(request["prompt_sha256"] == digest, "prompt digest mismatch")
        data = json.loads(prompt.splitlines()[-1])
        question, = data["questions"]
        doc, lang, text = question["doc"], question["lang"], question["question"]
        require(question["id"] == uid and doc == data["document"] and lang in ("cs", "en"),
                "question metadata mismatch")
        code, label = annotations.pop((doc, lang, text))
        ref = resolve(data["rows"], code, label)
        first = (digest, *(saved[name][uid] for name in MODELS))
        if uid in previous:
            require(task == "Wordings-5184" and previous[uid] == first,
                    "overlap changed the prompt or the recorded response")
            overlap.add(uid)
        elif task == "Depots-864":
            previous[uid] = first
        for name, records in saved.items():
            outcome = records[uid]
            require(outcome["outcome"] == "response" and outcome["prompt_sha256"] == digest,
                    "unexpected attempt in the fixed archive")
            result = json.loads(outcome["output"])
            require(result["id"] == uid and set(result) == {"id", "status", "value", "unit", "citations"},
                    "answer does not match the request")
            verdict = evaluate(ref, result)
            decisions.append(dict(task=task, reader=name, request=uid, lang=lang, document=doc,
                                  code=code, label=label, **verdict))
    require(not annotations, "unmatched annotation")
    if task == "Wordings-5184":
        require(len(previous) == len(overlap) == 864, "unexpected original request overlap")
    return decisions


def summarize(entries):
    count = Counter()
    for entry in entries:
        first, middle, final = entry["row_consistent"], entry["answer_consistent"], entry["exact"]
        require(first >= middle >= final, "checks are not nested")
        count["attempts"] += 1
        count["row_consistent"] += first
        count["answer_consistent"] += middle
        count["exact"] += final
        count["wrong_evidence"] += middle and not final
        count["wrong_evidence_equal_conflict"] += middle and not final and entry["equal_conflict"]
        count["numeric_matches"] += entry["numeric_match"]
        count["numeric_matches_rejected"] += entry["numeric_match"] and not final
        count["unsupported_numbers"] += entry["unsupported_number"]
    return {name: count[name] for name in (
        "attempts", "row_consistent", "answer_consistent", "exact", "wrong_evidence",
        "wrong_evidence_equal_conflict", "numeric_matches", "numeric_matches_rejected", "unsupported_numbers")}


def audit(files):
    all_cases = []
    summary = []
    previous = {}
    for task in TASKS:
        cases = study(files, task, previous)
        all_cases.extend(cases)
        for model in MODELS:
            run = [r for r in cases if r["reader"] == model]
            item = {"task": task, "reader": model, "counts": summarize(run)}
            for key, options in [("lang", ("cs", "en")), ("expected", COUNTS)]:
                item[key] = {opt: summarize(r for r in run if r[key] == opt) for opt in options}
            summary.append(item)
    require(len(all_cases) == 13408, "unexpected total size")
    return {"source": SOURCE, "archive_sha256": RELEASE, "inputs_sha256": INPUTS,
            "originals_repeated_in_wordings": len(previous), "runs": summary}, all_cases


def fraction(numerator, denominator):
    return f"{numerator}/{denominator}" if denominator else "undefined"


def compare_evaluator(folder, cases):
    """Optional, separate comparison after the independent recount has finished."""
    paths = {"Depots-864": "study", "Wordings-5184": "wordings",
             "Tables-576": "tables", "Territories-80": "territories"}
    expected = {(c["task"], c["reader"], c["request"]): c for c in cases}
    require(len(expected) == len(cases), "duplicate independent verdict")
    for task, directory in paths.items():
        for line in read(folder / directory / "cases.jsonl").splitlines():
            entry = json.loads(line)
            number = entry["run"]
            require(type(number) is int and number in (1, 2), "unknown evaluator run")
            key = task, ("bayes", "tree")[number - 1], entry["request"]
            require(key in expected, "unexpected or repeated evaluator record")
            item = expected.pop(key)
            checks = entry["weak_checks_passed"]
            require(type(checks) is list and all(type(k) is str for k in checks)
                    and len(checks) == len(set(checks)), "malformed evaluator checks")
            require(entry["lang"] == item["lang"] and entry["passed"] is item["exact"]
                    and entry["failure"] is None and entry["unsupported_number"] is item["unsupported_number"]
                    and ("real_citations_only" in checks) == bool(item["cited"])
                    and ("number_in_table" in checks) == item["numeric_match"]
                    and ("number_in_cited_row" in checks) == item["numeric_match"]
                    and ("decision_correct" in checks) == (item["given"] == item["expected"]),
                    f"different evaluator verdict for {key}")
    require(not expected, "incomplete evaluator records")


def write(folder, summary, cases):
    require(not folder.exists() and not folder.is_symlink(), "use a new output directory")
    folder.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=folder.parent) as tmp:
        stage = Path(tmp) / "results"
        stage.mkdir()
        (stage / "summary.json").write_bytes(encode(summary) + b"\n")
        (stage / "cases.jsonl").write_bytes(b"".join(encode(r) + b"\n" for r in cases))
        (stage / "wrong-evidence.jsonl").write_bytes(
            b"".join(encode(r) + b"\n" for r in cases if r["answer_consistent"] and not r["exact"]))
        require(not folder.exists() and not folder.is_symlink(), "output directory appeared during the audit")
        stage.rename(folder)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Veritas-0.3.0.zip, extracted folder or trusted checkout")
    parser.add_argument("--packets", type=Path, help="reader-tasks directory for a trusted source checkout")
    parser.add_argument("--out", type=Path, help="new output directory for JSON and case records")
    parser.add_argument("--check-evaluator", type=Path, help="compare with four completed Veritas runs")
    args = parser.parse_args(argv)
    try:
        summary, cases = audit(inputs(args.source, args.packets))
        if args.check_evaluator:
            compare_evaluator(args.check_evaluator, cases)
            print(f"All {len(cases):,} individual verdicts matched the evaluator.")
        if args.out:
            write(args.out, summary, cases)
    except (OSError, ValueError, BadZipFile, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print("Task | Reader | Row / attempts | Answer / attempts | Exact / attempts | Wrong evidence / answer | Failed / numeric matches")
    for run in summary["runs"]:
        c = run["counts"]
        print(run["task"], MODELS[run["reader"]],
              *(fraction(c[key], c["attempts"]) for key in ("row_consistent", "answer_consistent", "exact")),
              fraction(c["wrong_evidence"], c["answer_consistent"]),
              fraction(c["numeric_matches_rejected"], c["numeric_matches"]), sep=" | ")
    print("All 864 Depots prompts and both sets of first replies repeat in Wordings. Keep scores separate.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
