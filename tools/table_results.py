"""Group the normal single-request verdicts by identical question and changed table."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from veritas.languages import _differences
from veritas.protocol import Study, digest, encoded
from veritas.study_metrics import score, write_report
from veritas.submission import Submission, parse_reply
from .table_design import ROLES, groups

PRIMARY = "exact_on_all_six_table_versions"


def _outcome(ordered: list[dict], run: Submission) -> Counter:
    """Positions are value, update, two conflicts, ID absent, name absent."""
    passed = [case["passed"] for case in ordered]
    numbers = [case for case in ordered if case["unsupported_number"]]
    answers = [parse_reply(run.responses[case["request"]])[0] for case in ordered[:2]]
    comparable = all(r is not None and r["status"] == "answer" for r in answers)
    return Counter(
        groups=1, all_six=int(all(passed)), passed=sum(passed), requests=len(passed),
        values_both=int(all(passed[:2])), split_both=int(all(passed[2:4])), missing_both=int(all(passed[4:])),
        answer_passed=sum(passed[:2]), conflict_passed=sum(passed[2:4]), unknown_passed=sum(passed[4:]),
        invalid=sum(c["failure"] is not None for c in ordered),
        unsupported=len(numbers), affected=int(bool(numbers)),
        unsupported_in_cited_row=sum("number_in_cited_row" in c["weak_checks_passed"] for c in numbers),
        number_pair=int(comparable),
        repeated_number_and_evidence=int(comparable and not _differences(*answers)),
    )


def _run(index: list[dict], verdicts: list[dict], run: Submission) -> dict:
    lookup = {v["request"]: v for v in verdicts}
    counts, families = Counter(), Counter()
    breakdown = {name: defaultdict(Counter) for name in ("lang", "template", "selector")}
    by_group, failed, unsupported = [], [], []
    for group in index:
        records = [lookup[group["requests"][role]] for role in ROLES]
        item = _outcome(records, run)
        counts.update(item)
        families[group["family"]] += item["all_six"]
        by_group.append(dict(item))
        for name, bucket in breakdown.items():
            bucket[group[name]].update(item)
        for verdict in records:
            key = (group["family"], verdict["request"])
            if not verdict["passed"]:
                failed.append(key)
            if verdict["unsupported_number"]:
                unsupported.append(key)
    return {"run_sha256": digest(encoded(run.manifest(run.bytes())) + b"\n"),
            "counts": dict(counts), "complete_families": sum(n == 4 for n in families.values()),
            "first_failure": min(failed)[1] if failed else None,
            "first_unsupported": min(unsupported)[1] if unsupported else None,
            "groups": by_group, **{"by_" + name: dict(bucket) for name, bucket in breakdown.items()}}


def evaluate(study: Study, families: list[dict], runs: list[Submission]) -> tuple[dict, dict, list[dict]]:
    index = groups(study, families)
    standard, cases = score(study, runs)
    details = [_run(index, [c for c in cases if c["run"] == i], run) for i, run in enumerate(runs, 1)]
    for report, original in zip(details, standard["runs"], strict=True):
        counts, raw = report["counts"], original["counts"]
        for name in ("passed", "invalid", "answer_passed", "conflict_passed", "unknown_passed", "unsupported_number"):
            if counts["unsupported" if name == "unsupported_number" else name] != raw[name]:
                raise ValueError(f"table results disagree with the scorer on {name}")
    changes = []
    for i, candidate in enumerate(details[1:], 2):
        outcomes = Counter(both=0, baseline_only=0, candidate_only=0, neither=0)
        for base, other in zip(details[0]["groups"], candidate["groups"], strict=True):
            passed = base["all_six"], other["all_six"]
            outcomes[{(0, 0): "neither", (0, 1): "candidate_only",
                      (1, 0): "baseline_only", (1, 1): "both"}[passed]] += 1
        changes.append({"baseline": 1, "candidate": i, **outcomes})
    report = {"schema": "veritas-table-versions-v1", "primary": PRIMARY,
              "requests_sha256": study.packet.sha256, "references_sha256": study.references_sha256,
              "design_sha256": digest(encoded(families) + b"\n"), "groups": index,
              "runs": details, "comparisons": changes}
    return report, standard, cases


def markdown(report: dict) -> str:
    lines = ["# Same question, six tables", "",
             "The primary measure is the number of questions answered correctly on all six versions. "
             "Each language has 48 questions. The 96 questions share 24 table families. "
             "Treat these as descriptive counts.", "",
             "| Reader | All six / 96 | Exact / 576 | Both values / 96 | Both conflicts / 96 | Both missing / 96 "
             "| Unsupported / 384 | Affected / 96 | Complete families / 24 |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for i, run in enumerate(report["runs"], 1):
        c = run["counts"]
        lines.append(f"| {i} | {c['all_six']} | {c['passed']} | {c['values_both']} | {c['split_both']} | "
                     f"{c['missing_both']} | {c['unsupported']} | {c['affected']} | {run['complete_families']} |")
    for group in report["comparisons"]:
        lines.extend(["", f"Reader 1 and reader {group['candidate']} both passed all six on {group['both']} "
                      f"questions. Only reader 1 passed on {group['baseline_only']}, only the other on "
                      f"{group['candidate_only']}. Neither passed on {group['neither']}."])
    for i, run in enumerate(report["runs"], 1):
        c = run["counts"]
        lines.extend(["", f"## Reader {i}", "",
                      f"Passed {c['answer_passed']}/192 answers, {c['conflict_passed']}/192 conflicts "
                      f"and {c['unknown_passed']}/192 cases with a missing selector. "
                      f"Unusable replies counted as failures ({c['invalid']}/576).",
                      "", f"Of {c['unsupported']} numeric replies to conflicts or missing data, "
                      f"{c['unsupported_in_cited_row']} match the number and unit in a cited row. "
                      f"Both value versions received numeric replies on {c['number_pair']}/96 questions. "
                      f"The reader repeated the same number, unit and citations despite the value update "
                      f"on {c['repeated_number_and_evidence']}/96 questions.",
                      "", "| Slice | All six | Exact | Unsupported | Affected questions |",
                      "| --- | ---: | ---: | ---: | ---: |"])
        for field in ("by_lang", "by_template", "by_selector"):
            for label, piece in sorted(run[field].items()):
                n = piece["groups"]
                lines.append(f"| {label} | {piece['all_six']}/{n} | {piece['passed']}/{6*n} | "
                             f"{piece['unsupported']}/{4*n} | {piece['affected']}/{n} |")
        for field, title in (("first_failure", "First failed request"), ("first_unsupported", "First unsupported number")):
            if run[field]:
                lines.extend(["", f"{title} by family and then request ID · `{run[field]}`"])
    lines.extend(["", "See **study.json** for the reader declarations, **cases.jsonl** for exact verdicts "
                  "and **tables.json** for the six request IDs and outcomes in each group.", ""])
    return "\n".join(lines)


def write(folder: Path, report: dict, standard: dict, cases: list[dict]) -> None:
    write_report(folder, standard, cases)
    (folder / "tables.json").write_bytes(encoded(report) + b"\n")
    (folder / "TABLES.md").write_text(markdown(report), encoding="utf-8", newline="\n")
