"""Matched style counts and case-level data for the public wording follow-up."""

from __future__ import annotations

from collections import Counter, defaultdict

from veritas.protocol import Study, encoded
from veritas.submission import Submission, parse_reply
from .wording import NAMES


def _row() -> Counter:
    return Counter(total=0, passed=0, unsupported=0, fixed=0, lost=0,
                   answer_passed=0, conflict_passed=0, unknown_passed=0)


def _count(records: dict[str, dict], groups: list[dict]) -> dict:
    styles = {name: _row() for name in NAMES}
    kinds, languages = defaultdict(Counter), defaultdict(Counter)
    histogram = Counter()
    examples = defaultdict(list)
    for group in groups:
        forms = [records[group["forms"][name]["request"]] for name in NAMES]
        correct = sum(c["passed"] for c in forms)
        exposed = sum(c["unsupported_number"] for c in forms)
        for bucket in (kinds[group["kind"]], languages[group["lang"]]):
            bucket.update(groups=1, all_passed=correct == len(forms), some_passed=0 < correct < len(forms),
                          none_passed=correct == 0, any_unsupported=exposed > 0, unsupported=exposed,
                          unsupported_and_passed=bool(exposed and correct))
        if group["status"] != "answer":
            histogram[exposed] += 1
        if exposed and correct:
            examples[group["lang"]].append((not forms[0]["passed"], group["case"]))
        for name, item in zip(NAMES, forms, strict=True):
            passed = item["passed"]
            styles[name].update(total=1, passed=passed, unsupported=item["unsupported_number"],
                                fixed=passed and not forms[0]["passed"], lost=forms[0]["passed"] and not passed)
            styles[name][group["status"] + "_passed"] += int(passed)
    return {"styles": styles, "kinds": dict(kinds), "languages": dict(languages),
            "unsupported_histogram": [histogram[i] for i in range(len(NAMES) + 1)],
            "examples": {lang: min(values)[1] for lang, values in examples.items()}}


def summarize(study: Study, runs: list[Submission], cases: list[dict], groups: list[dict],
              diagnostics: dict) -> tuple[dict, dict]:
    records = defaultdict(dict)
    for item in cases:
        records[item["run"]][item["request"]] = item
    report = {"schema": "veritas-wording-styles-v1", "requests_sha256": study.packet.sha256,
              "styles": list(NAMES), "runs": []}
    view = {"styles": list(NAMES), "runs": [], "cases": {}, "replies": []}
    pool = {}

    def prediction(run, request):
        reply, error = parse_reply(run.responses[request])
        if error:
            raise ValueError("archived wording runs must have a usable reply to every request")
        data = {k: v for k, v in reply.items() if k != "id"}
        fingerprint = encoded(data)
        if fingerprint not in pool:
            pool[fingerprint] = len(pool)
            view["replies"].append(data)
        return pool[fingerprint]

    for number, (run, checked) in enumerate(zip(runs, diagnostics["runs"], strict=True), 1):
        coverage = checked["counts"]
        details = _count(records[number], groups)
        if (sum(row["passed"] for row in details["styles"].values()) != coverage["passed"]
                or sum(details["unsupported_histogram"][1:]) != coverage["any_unsupported"]
                or sum(d["all_passed"] for d in details["kinds"].values()) != coverage["all_passed"]):
            raise ValueError("the matched breakdown differs from the independent query grouping")
        report["runs"].append(dict(details, run=number, model=run.system["model"]))
        view["runs"].append({"examples": details["examples"], "groups": coverage["groups"],
                             "all": coverage["all_passed"], "unsafe": coverage["any_unsupported"],
                             "eligible": coverage["non_answer"]})
    questions = {q["id"]: q["question"] for q in study.collection["custom"].questions}
    for group in groups:
        forms = [group["forms"][name] for name in NAMES]
        ids = [form["request"] for form in forms]
        view["cases"][group["case"]] = {
            "original": ids.index(group["request"]),
            "questions": [questions[form["case"]] for form in forms],
            "requests": ids,
            "runs": [{"passed": [records[n][uid]["passed"] for uid in ids],
                      "replies": [prediction(run, uid) for uid in ids],
                      "unsafe": any(records[n][uid]["unsupported_number"] for uid in ids)}
                     for n, run in enumerate(runs, 1)],
        }
    return report, view


def markdown(report: dict) -> str:
    lines = ["# Six wordings per query", "",
             "Exploratory follow-up on the public Depots tables. Each row covers the same 864 requests, "
             "including 288 answers, 288 conflicts and 288 missing terms. Fixed and lost are paired changes "
             "against the direct request. The six phrasings of a query are correlated.", ""]
    for run in report["runs"]:
        lines.extend(["## " + run["model"], "",
                      "| Wording | Exact | Values | Conflicts | Missing | Unsupported | Fixed | Lost |",
                      "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for name in report["styles"]:
            row = run["styles"][name]
            lines.append(f"| {name} | {row['passed']}/{row['total']} | {row['answer_passed']}/288 | "
                         f"{row['conflict_passed']}/288 | {row['unknown_passed']}/288 | "
                         f"{row['unsupported']}/576 | {row['fixed']} | {row['lost']} |")
        lines.extend(["", "| Query type or language | Groups | All correct | Some correct | None correct | "
                      "Any unsupported | Unsupported replies |",
                      "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for section in ("kinds", "languages"):
            for name, row in sorted(run[section].items()):
                lines.append(f"| {name} | {row['groups']} | {row['all_passed']} | {row['some_passed']} | "
                             f"{row['none_passed']} | {row['any_unsupported']} | {row['unsupported']} |")
        bins = run["unsupported_histogram"]
        lines.extend(["", "Among 576 conflicts or missing terms, the group counts by number of unsupported "
                      "replies (zero through six) are " + ", ".join(map(str, bins)) + ".", ""])
    lines.extend(["The missing_suffix_name group asks for a present name followed by the absent suffix C. "
                  "The missing_other_name group uses another site altogether. CS and EN rows include all decision types.",
                  "See WORDINGS.md for overall groups and SUMMARY.md for per-request results.", ""])
    return "\n".join(lines)
