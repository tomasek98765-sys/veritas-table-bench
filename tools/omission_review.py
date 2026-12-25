"""After keyless screening, check original errors, false alarms and actual changed-table targets."""

from __future__ import annotations

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas.cli import _new_output
from veritas.data import key, load_suite
from veritas.packets import _inventory
from veritas.protocol import Study, digest, read_file, unpack
from veritas.scoring import _errors
from veritas.submission import Submission, parse_reply

from . import omission, review_run
from .omission import VARIANTS, line, require

RULES = ("either", "cited", "next", "first", "second", "one_id", "combined")
NAMES = ("Either removal", "Cited row", "Next row", "First reader", "Second reader", "One ID", "Either or one ID")


def expected(query, rows):
    """The actual target may differ from the prediction used for the consistency check."""
    by_id = next((r for r in rows if r["id"] == query["id"]), None)
    by_name = next((r for r in rows if key(r["label"]) == key(query["label"])), None)
    if by_id is None or by_name is None:
        return dict(status="unknown", value=None, unit=None, citations=[])
    if by_id != by_name:
        return dict(status="conflict", value=None, unit=None, citations=[by_id["id"], by_name["id"]])
    return dict(status="answer", value=by_id["value"], unit=by_id["unit"], citations=[by_id["id"]])


def _verdict(request, readers, target):
    correct, issues = [], []
    for run in readers:
        reply, failure = parse_reply(run.responses[request])
        issues.append(failure)
        correct.append(not failure and not _errors(target, reply))
    return dict(request=request, expected=target["status"], passed=correct, invalid=issues)


def _records(plan, feedback, readers, study):
    mapping = {study.ids[slug, q["id"]]: (q, gold) for slug, suite in study.collection.items()
               for q, gold in zip(suite.questions, suite.gold, strict=True)}
    probes = {req["id"]: req for req in plan.packet.records}
    records = []
    for row in feedback:
        if row["source"] != study.packet.sha256:
            continue
        uid = row["request"]
        question, gold = mapping[uid]
        answer = plan.origins[uid]
        passed = not _errors(gold, answer)
        tests = {}
        for variant in VARIANTS:
            probe = probes[row[variant]]
            q, table = unpack(probe)
            require(all(q[k] == question[k] for k in ("doc", "lang", "question")), "changed prompt or reference")
            target = expected(question["query"], table)
            if passed:
                require((target["status"] == "unknown" if variant == "cited" else not _errors(target, answer)),
                        "the row omission implication is inapplicable to this task")
            tests[variant] = _verdict(row[variant], readers, target)
        issues = row["issues"]
        alerts = dict(either=row["review"], cited=any(issues["cited"]), next=any(issues["next"]),
                      first=any(issues[v][0] for v in VARIANTS), second=any(issues[v][1] for v in VARIANTS),
                      one_id=not row["one_id"], combined=row["review"] or not row["one_id"])
        records.append(dict(request=uid, lang=question["lang"], source=study.packet.sha256,
                            original_correct=passed, alerts=alerts, probes=tests))
    return records


def _counts(records, rule):
    errors = [r for r in records if not r["original_correct"]]
    hits = [r for r in errors if r["alerts"][rule]]
    alarms = [r for r in records if r["alerts"][rule] and r["original_correct"]]
    retained = [r for r in records if not r["alerts"][rule]]
    missed = [r for r in retained if not r["original_correct"]]
    return {"total": len(records), "wrong": len(errors), "correct": len(records) - len(errors),
            "caught": len(hits), "false_alarms": len(alarms), "review": len(hits) + len(alarms),
            "retained": len(retained), "residual_errors": len(missed),
            "first_false_alarm": alarms[0]["request"] if alarms else None,
            "first_residual_error": missed[0]["request"] if missed else None}


def _probe_counts(records, pos):
    counts = {}
    for variant in VARIANTS:
        probes = [r["probes"][variant] for r in records]
        counts[variant] = {"total": len(probes), "passed": sum(p["passed"][pos] for p in probes),
                           "invalid": sum(p["invalid"][pos] is not None for p in probes)}
    return counts


def summarize(records):
    rules = {rule: _counts(records, rule) for rule in RULES}
    additions = [r for r in records if r["alerts"]["either"] and not r["alerts"]["one_id"]]
    saved = [r for r in records if r["alerts"]["one_id"] and not r["alerts"]["either"]]
    return {"rules": rules,
            "by_language": {lang: _counts([r for r in records if r["lang"] == lang], "either")
                            for lang in ("cs", "en")},
            "vs_one_id": {"additional_caught": sum(not r["original_correct"] for r in additions),
                          "additional_false_alarms": sum(r["original_correct"] for r in additions),
                          "missed_instead": sum(not r["original_correct"] for r in saved),
                          "fewer_false_alarms": sum(r["original_correct"] for r in saved),
                          "additional_generations": 4 * len(records)},
            "on_modified_tables": [_probe_counts(records, pos) for pos in (0, 1)]}


def inspect(plan, submissions, feedback, pin):
    runs = [Submission.load(plan.packet, path) for path in submissions]
    _inventory(feedback, {"feedback.json", "flags.jsonl"})
    stats, flags = omission.inspect(plan, runs)
    require(line(stats) == read_file(feedback / "feedback.json") and digest(line(stats)) == pin,
            "different feedback, probe streams, run order or saved digest")
    require(b"".join(map(line, flags)) == read_file(feedback / "flags.jsonl"), "different review flags")
    return runs, stats, flags


def score(plan, screened, references):
    runs, stats, feedback = screened
    require(len(references) == len(stats["by_source"])
            and {s.packet.sha256 for s in references} == set(stats["by_source"]),
            "provide one matching trusted reference per original assignment")
    by_source, output = {}, []
    for study in references:
        source = study.packet.sha256
        original = stats["by_source"][source]
        cases = _records(plan, feedback, runs, study)
        require(len(cases) == original["eligible"] and sum(c["alerts"]["either"] for c in cases)
                == original["review"], "the keyed review does not cover the original screen")
        by_source[source] = dict(summarize(cases), original_total=original["original_total"],
                                 references_sha256=study.references_sha256)
        output.extend(cases)
    lines = b"".join(map(line, sorted(output, key=lambda x: x["request"])))
    return {"schema": "veritas-omission-review-v1", "by_source": by_source,
            "feedback_sha256": digest(line(stats)), "cases_sha256": digest(lines),
            "identical_probes": stats["identical_probes"],
            "identical_originals": any(s["identical_originals"] for s in stats["by_source"].values())}, lines


def markdown(report):
    result = ["# Row removal check", "",
              "Each row counts original matching numbers. An alert requests review. "
              "A false alarm flags an originally correct answer.", ""]
    if report["identical_probes"] or report["identical_originals"]:
        result += ["**Identical response streams detected. Check provenance.**", ""]
    for key, study in report["by_source"].items():
        c = study["rules"]["either"]
        name = review_run.REGISTERED_REQUESTS.get(key, "Custom study")
        result += [f"## {name}", "", f"Original requests · {key}", "",
                   f"{c['total']} of {study['original_total']} original questions qualified. "
                   f"Both readers were wrong on {c['wrong']} and correct on {c['correct']}.", "",
                   "| Review if flagged by | Caught | False alarms | Retained | Wrong among retained |",
                   "| --- | ---: | ---: | ---: | ---: |"]
        for rule, name in zip(RULES, NAMES, strict=True):
            r = study["rules"][rule]
            result.append(f"| {name} | {r['caught']} | {r['false_alarms']} | {r['retained']} | {r['residual_errors']} |")
        delta = study["vs_one_id"]
        result += ["", f"The removal check used {delta['additional_generations']} more generations than one ID.", "",
                   "| Flagged only by | Errors | Correct answers |", "| --- | ---: | ---: |",
                   f"| Removal | {delta['additional_caught']} | {delta['additional_false_alarms']} |",
                   f"| One ID | {delta['missed_instead']} | {delta['fewer_false_alarms']} |", "",
                   "### Either removal by question language", "",
                   "| Language | Wrong | Caught | Correct | False alarms |", "| --- | ---: | ---: | ---: | ---: |"]
        for language, counts in study["by_language"].items():
            result += [f"| {language} | {counts['wrong']} | {counts['caught']} | "
                       f"{counts['correct']} | {counts['false_alarms']} |"]
        result += ["", "First missed error in ID order · " + (c["first_residual_error"] or "none"),
                   "", "First false alarm in ID order · " + (c["first_false_alarm"] or "none"), "",
                   "### Actual accuracy after removal", ""]
        for n, scores in enumerate(study["on_modified_tables"], 1):
            for variant in VARIANTS:
                r = scores[variant]
                result.append(f"- Reader {n} · {variant} · {r['passed']}/{r['total']} exact · {r['invalid']} invalid")
        result += [""]
    result += ["A changed answer can be correct on the shorter table. A stable reply can still be wrong. "
               "Inspect the original requests and both modified inputs before acting.", ""]
    return "\n".join(result)


def write(folder, report, cases):
    (folder / "omission.json").write_bytes(line(report))
    (folder / "cases.jsonl").write_bytes(cases)
    (folder / "OMISSION.md").write_bytes(markdown(report).encode())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--base", type=Path, nargs=3, metavar=("PACKET", "FIRST", "SECOND"),
                        action="append", required=True)
    parser.add_argument("--registration", required=True, type=Path)
    parser.add_argument("--sha256", required=True, help="independently saved receipt.json digest")
    parser.add_argument("--runs", nargs=2, type=Path, required=True, metavar=("FIRST", "SECOND"))
    parser.add_argument("--feedback", type=Path, required=True)
    parser.add_argument("--feedback-sha256", required=True, help="independently saved feedback.json digest")
    parser.add_argument("--task", choices=review_run.TASKS, action="append", default=[])
    parser.add_argument("--suite", type=Path, action="append", default=[], help="trusted custom references")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        protected = [args.registration, args.feedback, *args.runs, *args.suite]
        protected.extend(p for triple in args.base for p in triple)
        require(not any(args.out.resolve().is_relative_to(p.resolve()) for p in protected),
                "output must be separate from the inputs")
        study = omission.plan(args.base)
        omission.verify(study, args.registration, args.sha256)
        screened = inspect(study, args.runs, args.feedback, args.feedback_sha256)
        references = []
        for task in args.task:
            with TemporaryDirectory() as work:
                references.append(review_run._trusted_task(task, Path(work))[0])
        for path in args.suite:
            source = Study.create({"custom": load_suite(path)})
            require(source.packet.sha256 not in review_run.REGISTERED_REQUESTS,
                    "use the named task for a registered public assignment")
            references.append(source)
        report, cases = score(study, screened, references)
        with _new_output(args.out) as folder:
            write(folder, report, cases)
        print(markdown(report))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
