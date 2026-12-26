"""Compare two complete CS/EN runs. Recompute decisions from original attempts and trusted references."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas.cli import _new_output
from veritas.data import load_suite
from veritas.protocol import Study, digest, encoded, read_file
from veritas.study_metrics import score
from veritas.submission import Submission

from . import language_pairs, review_run

ARCHIVE = (("window", "03c22902fa8de7ca2301733d649e9a7471b99d4851c9276823b0aebc2c67ba6a"),
           ("gru", "6bde471f8852f4bd97b56cf5d2e1efa24cc3ab3e9a95a36634f30ff100d5c8a8"))
STEPS = ("fixed", "regressed", "new_unsupported", "resolved_unsupported", "new_invalid", "resolved_invalid")


def _movement(before, after):
    changes = []
    for field, yes, no in (("passed", "fixed", "regressed"),
                           ("unsupported_number", "new_unsupported", "resolved_unsupported"),
                           ("failure", "new_invalid", "resolved_invalid")):
        if bool(before[field]) != bool(after[field]):
            changes.append(yes if after[field] else no)
    return changes


def summarize(study, runs, mapping, *, example=False):
    """Retain request IDs and finite categories only. No raw text, system labels or local paths."""
    if len(runs) != 2:
        raise ValueError("two complete runs are required")
    report, cases = score(study, runs)
    results = [language_pairs.analyze(study, r, cases, mapping, i) for i, r in enumerate(runs, 1)]
    summary = language_pairs.comparison(results, mapping)
    verdicts = {(c["run"], c["request"]): c for c in cases}
    rollup = summary["changes"][0]
    grouped = [{p["cs"]: p for p in r["pairs"]} for r in results]
    totals = {lang: Counter(dict.fromkeys(STEPS, 0)) for lang in ("cs", "en")}
    rows = []
    for pair in mapping["pairs"]:
        a, b = [index[pair["cs"]] for index in grouped]
        events = {}
        for lang in totals:
            rid = pair[lang]
            events[lang] = _movement(verdicts[1, rid], verdicts[2, rid])
            totals[lang].update(events[lang])
        rows.append(dict(**pair, before=a["outcome"], after=b["outcome"], events=events))
    changes = {key: sum(c[key] for c in totals.values()) for key in STEPS}
    if any(changes[k] != report["changes"][0][k] for k in STEPS[:4]):
        raise ValueError("language totals differ from the original scorer")
    readers = []
    for reader, source in zip(summary["readers"], report["runs"], strict=True):
        manifest = source["manifest"]
        counts = reader["counts"]
        if 2*counts["both"] + counts["cs_only"] + counts["en_only"] != source["counts"]["passed"]:
            raise ValueError("paired and original scores differ")
        readers.append(dict(run_sha256=digest(encoded(manifest) + b"\n"),
                            responses_sha256=reader["responses_sha256"], counts=counts,
                            strict=source["counts"]["passed"], invalid=source["counts"]["invalid"],
                            unsupported=source["counts"]["unsupported_number"]))
    return dict(schema="veritas-paired-review-v1", task=mapping["task"], archived_districts=example,
                requests_sha256=study.packet.sha256, references_sha256=study.references_sha256,
                coverage=summary["coverage"], readers=readers, transitions=rollup["transitions"],
                gained_both=rollup["gained_both"], lost_both=rollup["lost_both"],
                swapped_single=rollup["swapped_single"], changes=changes, by_language=totals, pairs=rows,
                identical_responses=readers[0]["responses_sha256"] == readers[1]["responses_sha256"],
                requires_human_review=True)


def _inputs(task, suite, packet, tmp):
    if task is not None:
        if suite is not None or packet is not None or task not in review_run.TASKS:
            raise ValueError("choose a named task or a trusted suite with its packet")
        study, _, _ = review_run._trusted_task(task, tmp)
        return study, task
    if suite is None or packet is None:
        raise ValueError("a local suite needs its matching --packet")
    study = Study.create({"custom": load_suite(suite)})
    study.verify(packet)
    if study.packet.sha256 in review_run.REGISTERED_REQUESTS:
        raise ValueError("use --task " + review_run.REGISTERED_REQUESTS[study.packet.sha256] + " for this public packet")
    return study, "custom"


def compare(*, task=None, suite=None, packet=None, baseline=None, candidate=None, example=False):
    if example:
        if any(p is not None for p in (task, suite, packet, baseline, candidate)):
            raise ValueError("the archived example accepts no outside inputs")
        task = "districts-576"
        baseline, candidate = [review_run.EXPERIMENTS / "districts" / "original" / k for k, _ in ARCHIVE]
    elif baseline is None or candidate is None:
        raise ValueError("provide --baseline and --candidate or use --districts-example")
    if any(a.resolve().is_relative_to(b.resolve()) or b.resolve().is_relative_to(a.resolve())
           for a in (baseline, candidate) for b in (suite, packet) if b is not None):
        raise ValueError("separate trusted inputs and reader submissions")
    with TemporaryDirectory() as work:
        study, name = _inputs(task, suite, packet, Path(work))
        mapping = language_pairs.align(study, name, draw=Path(work)/"draw", complete=True)
    runs = [Submission.load(study.packet, folder) for folder in (baseline, candidate)]
    if not example and any(run.system["exposure"] == "unseen" for run in runs):
        raise ValueError("use a registered withheld study for unseen claims")
    if example and any(digest(encoded(run.manifest(run.bytes())) + b"\n") != pin
                       for run, (_, pin) in zip(runs, ARCHIVE, strict=True)):
        raise ValueError("different archived submissions")
    return summarize(study, runs, mapping, example=example)


def output(out, **inputs):
    from .pair_page import render

    if any(out.resolve().is_relative_to(folder.resolve())
           for folder in (inputs.get(k) for k in ("suite", "packet", "baseline", "candidate")) if folder):
        raise ValueError("choose an output outside all inputs")
    with _new_output(out) as folder:
        result = compare(**inputs)
        (folder / "paired.json").write_bytes(encoded(result) + b"\n")
        for lang, suffix in (("cs", ".cs"), ("en", "")):
            (folder / f"Pairs{suffix}.html").write_bytes(render(result, lang))
        if result["archived_districts"]:
            (folder / "CREDIT.txt").write_bytes(read_file(review_run.EXPERIMENTS/"districts"/"frozen"/"CREDIT.txt"))
        checks = [digest(f.read_bytes()) + "  " + f.name for f in sorted(folder.iterdir())]
        (folder / "SHA256SUMS").write_bytes(("\n".join(checks) + "\n").encode())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--districts-example", action="store_true", dest="example",
                        help="recheck Window 6 and GRU on 288 public pairs")
    source.add_argument("--task", choices=review_run.TASKS)
    source.add_argument("--suite", type=Path, help="trusted public suite directory")
    parser.add_argument("--packet", type=Path, help="matching trusted prompt ZIP or folder for --suite")
    parser.add_argument("--baseline", type=Path, help="first submission folder")
    parser.add_argument("--candidate", type=Path, help="second submission folder")
    parser.add_argument("--out", type=Path, required=True, help="new directory outside the inputs")
    parser.add_argument("--fail-on-regression", action="store_true", help="exit 1 for any lost strict pass")
    parser.add_argument("--fail-on-new-unsupported", action="store_true", help="exit 1 for any new unsupported number")
    opts = vars(parser.parse_args())
    regress = opts.pop("fail_on_regression")
    unsafe = opts.pop("fail_on_new_unsupported")
    try:
        data = output(**opts)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    counts = data["changes"]
    print(f'{data["coverage"]["pairs"]} pairs | {data["gained_both"]} gained both | '
          f'{data["lost_both"]} lost both | {data["swapped_single"]} switched language')
    print(f'{counts["fixed"]} fixed | {counts["regressed"]} regressed | '
          f'{counts["new_unsupported"]} new unsupported numbers | {counts["new_invalid"]} newly unusable')
    print(opts["out"] / "Pairs.html")
    if (regress and counts["regressed"]) or (unsafe and counts["new_unsupported"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
