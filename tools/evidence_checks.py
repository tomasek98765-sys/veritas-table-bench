"""Measure checks missed by a value-and-unit judge, without copying reply text."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from veritas.protocol import Study, digest, encoded, object_from
from veritas.scoring import _decimal, validate_prediction
from veritas.submission import Submission, parse_reply

FILES = ("evidence.json", "findings.jsonl", "EVIDENCE.md")
REASONS = ("same_value_other_row", "different_value", "unknown_row", "missing_rows", "multiple_rows")
CITATION_FAILURES = ("citations_omitted", "citations_not_list", "invalid_row_id", "duplicate_row_id",
                     "forbidden_citations")


def rejected_for_citations(gold, response):
    """Audit an invalid reply with a judge that never reads the citation field.

    The official parser has already rejected this reply. Only classify the gap.
    Never return a prediction, change the text or use this diagnostic for grading.
    """
    if response["outcome"] != "response":
        return None
    text = response["output"].strip(" \t\r\n")
    if not text or "\n" in text or "\r" in text:
        return None
    try:
        item = object_from(text, "reply")
        # Reuse the official checks for all other fields. A zero-length list is
        # structurally valid for every decision. No other field is projected out.
        validate_prediction({**item, "citations": []}, "diagnostic")
    except ValueError:
        return None
    if item["id"] != response["id"] or item["status"] != gold["status"]:
        return None
    if item["status"] == "answer" and (_decimal(item["value"]) != _decimal(gold["value"])
                                       or item["unit"].strip() != gold["unit"].strip()):
        return None
    if "citations" not in item:
        return "citations_omitted"
    ids = item["citations"]
    if not isinstance(ids, list):
        return "citations_not_list"
    if any(not isinstance(s, str) or not s or s != s.strip() or not s.isprintable() for s in ids):
        return "invalid_row_id"
    if len(set(ids)) != len(ids):
        return "duplicate_row_id"
    if ids and item["status"] == "unknown":
        return "forbidden_citations"
    return None


def _where(cited, cells, value):
    """Classify a correct measurement with the wrong citation set exactly once."""
    if not cited:
        return "missing_rows"
    if len(cited) > 1:
        return "multiple_rows"
    code, = cited
    if code not in cells:
        return "unknown_row"
    return "same_value_other_row" if cells[code] == value else "different_value"


def inspect_case(gold, response, cells):
    prediction, failure = parse_reply(response)
    status = gold["status"]
    decision = prediction["status"] if prediction else None
    numeric = decision == "answer"
    needed = set(gold["citations"])
    cited = set(prediction["citations"]) if prediction else set()
    value = (_decimal(prediction["value"]), prediction["unit"].strip()) if numeric else None
    correct = decision == status
    weak = correct and (not numeric or value == (_decimal(gold["value"]), gold["unit"].strip()))
    passed = weak and cited == needed
    supported = numeric and any(cells.get(code) == value for code in cited)
    unsupported = numeric and status != "answer"
    missed = weak and not passed
    rejected = rejected_for_citations(gold, response) if failure == "invalid_format" else None
    reason = None
    if missed:
        reason = "wrong_conflict_rows" if status == "conflict" else _where(cited, cells, value)
    counts = dict(total=1, passed=int(passed), unusable=int(failure is not None),
                  abstained=int(decision == "abstain"), answer_total=int(status == "answer"),
                  value_and_unit=int(weak and numeric), exact_answer=int(passed and numeric),
                  conflict_total=int(status == "conflict"), conflict_decision=int(correct and status == "conflict"),
                  exact_conflict=int(passed and status == "conflict"), exact_unknown=int(passed and status == "unknown"),
                  answer_without_evidence_check=int(weak), wrong_evidence=int(missed),
                  right_value_wrong_rows=int(missed and numeric), wrong_conflict_rows=int(reason == "wrong_conflict_rows"),
                  unsupported_number=int(unsupported), cited_number=int(supported),
                  cited_number_failed=int(supported and not passed))
    counts.update({key: int(reason == key) for key in REASONS})
    counts.update({key: int(rejected == key) for key in CITATION_FAILURES})
    counts.update(invalid_citation_only=int(bool(rejected)), ignoring_citations=int(weak or bool(rejected)),
                  citation_gap=int(missed or bool(rejected)))
    for key in ("answer", "conflict", "unknown"):
        counts["invalid_citation_" + key] = int(bool(rejected) and status == key)
    flags = []
    if reason:
        flags.append(reason)
    if unsupported:
        flags.append("unsupported_number")
    if supported and not passed:
        flags.append("cited_number_failed")
    if failure:
        flags.append("unusable")
    return counts, flags, failure


def analyze(study: Study, run: Submission, cases: list[dict], *, number=1):
    """Reconcile a single complete run against the scorer by request, before writing."""
    saved = {v["request"]: v for v in cases}
    expected = {r["id"] for r in study.packet.records}
    if (study.packet.sha256 != run.requests_sha256 or len(saved) != len(cases)
            or set(saved) != expected or set(run.responses) != expected):
        raise ValueError("evidence review requires the entire matching submission")
    totals = Counter()
    groups = defaultdict(Counter)
    findings = []
    for slug, suite in study.collection.items():
        tables = {doc: {r["id"]: (_decimal(r["value"]), r["unit"].strip()) for r in rows}
                  for doc, rows in suite.documents.items()}
        for q, gold in zip(suite.questions, suite.gold, strict=True):
            uid = study.ids[slug, q["id"]]
            c = saved[uid]
            m, flags, failure = inspect_case(gold, run.responses[uid], tables[q["doc"]])
            if (c["run"] != number or c["suite"] != slug or c["case"] != q["id"] or c["lang"] != q["lang"]
                    or c["failure"] != failure or c["passed"] is not bool(m["passed"])
                    or c["unsupported_number"] is not bool(m["unsupported_number"])
                    or ("number_in_cited_row" in c["weak_checks_passed"]) != bool(m["cited_number"])):
                raise ValueError(f"{uid}: evidence and scorer disagree")
            totals.update(m)
            groups[q["lang"]].update(m)
            # Do not export the reply, free-form values, question, submitted
            # row IDs, provider names or labels. Use only evaluator-generated IDs.
            if flags:
                item = dict(request=uid, lang=q["lang"], expected=gold["status"], flags=flags, failure=failure)
                if m["invalid_citation_only"]:
                    # Preserve the original 'unusable' flag and the strict failure.
                    item["citation_failure"] = next(key for key in CITATION_FAILURES if m[key])
                findings.append(item)
    if (totals["total"] != len(expected)
            or totals["invalid_citation_only"] != sum(totals[key] for key in CITATION_FAILURES)
            or totals["invalid_citation_only"] != sum(totals["invalid_citation_" + s]
                                                      for s in ("answer", "conflict", "unknown"))
            or totals["invalid_citation_only"] > totals["unusable"]
            or totals["citation_gap"] != totals["wrong_evidence"] + totals["invalid_citation_only"]
            or totals["ignoring_citations"] != totals["passed"] + totals["citation_gap"]
            or totals["right_value_wrong_rows"] != sum(totals[key] for key in REASONS)
            or totals["answer_without_evidence_check"] != totals["passed"] + totals["wrong_evidence"]
            or totals["wrong_evidence"] != totals["right_value_wrong_rows"] + totals["wrong_conflict_rows"]):
        raise ValueError("counts do not reconcile")
    output = dict(schema="veritas-evidence-review-v1", requests_sha256=study.packet.sha256,
                  references_sha256=study.references_sha256, responses_sha256=digest(run.bytes()),
                  counts=dict(totals), by_language={lang: dict(group) for lang, group in groups.items()},
                  finding_count=len(findings))
    return output, sorted(findings, key=lambda row: row["request"])


def markdown(result):
    c = result["counts"]
    lines = ["# What the citation check catches", "",
             "All attempts count, including invalid replies. The first three rows concern numeric lookups. "
             "The next two concern conflicting or missing selectors.", "",
             "| Check | Count / relevant cases |", "| --- | ---: |",
             f"| Correct value and unit | {c['value_and_unit']}/{c['answer_total']} |",
             f"| Same check with the exact citation | {c['exact_answer']}/{c['answer_total']} |",
             f"| Wrong evidence among correct values with unit | {c['right_value_wrong_rows']}/{c['value_and_unit']} |",
             f"| Wrong rows among correctly identified conflicts | {c['wrong_conflict_rows']}/{c['conflict_decision']} |",
             f"| Numeric answers where a number was unwarranted | {c['unsupported_number']}/{c['total'] - c['answer_total']} |",
             f"| Exact passes across the entire task | {c['passed']}/{c['total']} |",
             f"| Unusable attempts | {c['unusable']}/{c['total']} |", "",
             "A zero denominator is inapplicable. Comparisons use exact decimal values and the required unit. "
             "The weaker check still requires a valid response with the right decision.", "",
             "## What if a judge ignores the entire citation field?", "",
             "Keep the original single-line JSON, request ID, status, value, unit and all other checks. "
             "Drop only the requirement to supply and validate the citations field. This diagnostic never changes grades.", "",
             "Ponecháme stejné požadavky na jednořádkový JSON, ID, rozhodnutí, hodnotu i jednotku. "
             "Pouze pro tento rozbor vynecháme povinnost uvést platné citace. Původní skóre se nemění.", "",
             "| Check / Kontrola | Count / Počet |", "| --- | ---: |",
             f"| Ignoring citations / Bez kontroly citací | {c['ignoring_citations']}/{c['total']} |",
             f"| Strict passes / Zcela správně | {c['passed']}/{c['total']} |",
             f"| Additional passes / Navíc by prošlo | {c['citation_gap']} |",
             f"| Valid reply, wrong rows / Platný formát, chybné řádky | {c['wrong_evidence']} |",
             f"| Only the citation field invalid / Chyba pouze ve formátu citací | {c['invalid_citation_only']} |", "",
             "The last two rows sum to the gap. A duplicate on an unknown decision counts once under duplicates. "
             "The reason counts below cover only otherwise correct replies rejected for the citation field.", "",
             "Poslední dva řádky dávají dohromady celý rozdíl. Opakovanou citaci při chybějícím údaji "
             "počítáme jednou mezi duplicity. Následující rozpis zahrnuje jen jinak správné odpovědi "
             "odmítnuté kvůli poli citací.", "",
             "| Reason / Příčina | Count / Počet |", "| --- | ---: |",
             f"| Field absent / Chybí pole | {c['citations_omitted']} |",
             f"| Expected list / Chybí seznam | {c['citations_not_list']} |",
             f"| Invalid ID / Neplatné ID | {c['invalid_row_id']} |",
             f"| Duplicate ID / Opakované ID | {c['duplicate_row_id']} |",
             f"| Expected empty list / Seznam má být prázdný | {c['forbidden_citations']} |", "",
             "## Correct measurement, wrong citation", "",
             "| Mutually exclusive reason | Count |", "| --- | ---: |",
             f"| Another row with the same value and unit | {c['same_value_other_row']} |",
             f"| A cited row with a different value or unit | {c['different_value']} |",
             f"| A single ID absent from this table | {c['unknown_row']} |",
             f"| Empty citation list | {c['missing_rows']} |",
             f"| More than one row | {c['multiple_rows']} |", "",
             "## Cases for inspection", "",
             f"See **findings.jsonl** for {result['finding_count']} distinct request IDs. "
             "It lists wrong evidence, unsupported numbers, failed answers backed by a cited value and unusable attempts. "
             "One request can have multiple flags. Other failures remain in **cases.jsonl**.", "",
             f"Among {c['cited_number']} numeric replies supported by at least one cited row, "
             f"{c['cited_number_failed']} still failed. This group can overlap other counts. "
             "See **evidence.json** for language breakdowns. Review the original run privately.", ""]
    return "\n".join(lines)


def write(folder: Path, study: Study, run: Submission, cases: list[dict], *, number=1) -> dict:
    result, findings = analyze(study, run, cases, number=number)
    (folder / "evidence.json").write_bytes(encoded(result) + b"\n")
    (folder / "findings.jsonl").write_bytes(b"".join(encoded(item) + b"\n" for item in findings))
    (folder / "EVIDENCE.md").write_bytes(markdown(result).encode())
    return result["counts"]
