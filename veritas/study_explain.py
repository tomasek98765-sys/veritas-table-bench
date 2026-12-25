"""Join one scored request to its original question, evidence and reader decisions."""

from __future__ import annotations

from . import __version__
from .data import key
from .protocol import Study, digest, encoded
from .study_plan import EXPOSURE_NOTES
from .submission import Submission, parse_reply

FINDINGS = ("failed", "invalid", "unsupported", "cited-number", "regressed", "new-unsupported")


def _matches(verdicts: list[dict], finding: str) -> bool:
    base = verdicts[0]
    if finding == "regressed":
        return base["passed"] and any(not row["passed"] for row in verdicts[1:])
    if finding == "new-unsupported":
        return not base["unsupported_number"] and any(row["unsupported_number"] for row in verdicts[1:])
    if finding == "failed":
        return any(not row["passed"] for row in verdicts)
    if finding == "invalid":
        return any(row["failure"] for row in verdicts)
    if finding == "unsupported":
        return any(row["unsupported_number"] for row in verdicts)
    if finding == "cited-number":
        return any(not row["passed"] and "number_in_cited_row" in row["weak_checks_passed"] for row in verdicts)
    raise ValueError("unknown case filter")


def _select(index, *, request, case, first, readers):
    if request is not None:
        if request not in index:
            raise ValueError("request ID not found in this task")
        return request
    if case is not None:
        matches = [uid for uid, records in index.items() if records[0]["case"] == case]
        if len(matches) != 1:
            raise ValueError("expected exactly one case with that ID. Use --request for the exact prompt.")
        return matches[0]
    if first in ("regressed", "new-unsupported") and readers < 2:
        raise ValueError(f"--first {first} needs a baseline and at least one candidate")
    for uid, records in index.items():
        if _matches(records, first):
            return uid
    raise ValueError("no request matches that filter. Select a different --first, --case or --request.")


def _reader(record):
    manifest = record["manifest"]
    system = manifest["system"]
    return {"run": record["run"], "run_sha256": digest(encoded(manifest) + b"\n"),
            "responses_sha256": manifest["responses_sha256"],
            **{field: system[field] for field in ("provider", "model", "revision", "kind", "exposure")}}


class Evidence:
    """Index the trusted data once for single-case and whole-study reviews."""

    def __init__(self, study: Study, runs: list[Submission], report: dict, cases: list[dict]):
        self.runs = runs
        self.verdicts = {}
        for item in cases:
            self.verdicts.setdefault(item["request"], []).append(item)
        self.questions = {}
        self.tables = {}
        for slug, suite in study.collection.items():
            for question, ref in zip(suite.questions, suite.gold, strict=True):
                self.questions[study.ids[slug, question["id"]]] = (question, ref)
            for doc, rows in suite.documents.items():
                self.tables[slug, doc] = ({row["id"]: (i, row) for i, row in enumerate(rows)},
                                          {key(row["label"]): row["id"] for row in rows})
        self.info = {"version": __version__, "requests_sha256": study.packet.sha256,
                     "references_sha256": study.references_sha256,
                     "checked_development_sha256": report.get("checked_development_sha256", []),
                     "plan": report.get("plan"), "readers": [_reader(row) for row in report["runs"]]}
        if "exposure_check" in report:
            self.info["exposure_check"] = report["exposure_check"]

    def _form(self, member: str, rows: dict, needed: set) -> dict:
        question, gold = self.questions[member]
        answers = []
        for run, verdict in zip(self.runs, self.verdicts[member], strict=True):
            decision, failure = parse_reply(run.responses[member])
            cited = set(decision["citations"]) if decision is not None else set()
            needed.update(cited)
            answers.append({"run": verdict["run"], "passed": verdict["passed"], "failure": failure,
                            "answer": decision, "errors": verdict["errors"],
                            "unsupported_number": verdict["unsupported_number"],
                            "weak_checks_passed": verdict["weak_checks_passed"],
                            "missing_citations": sorted(set(gold["citations"]) - cited),
                            "unrecognized_rows": sorted(code for code in cited if code not in rows)})
        return {"request": member, "case": question["id"], "question": question["question"],
                "prompt_sha256": self.runs[0].responses[member]["prompt_sha256"], "replies": answers}

    def record(self, uid: str, others=()) -> dict:
        """Return only the requested rows and rows cited by the selected responses."""
        slug = self.verdicts[uid][0]["suite"]
        original, reference = self.questions[uid]
        target = original["query"]
        rows, labels = self.tables[slug, original["doc"]]
        by_id = target["id"] if target["id"] in rows else None
        by_label = labels.get(key(target["label"]))
        needed = {by_id, by_label}
        forms = [self._form(member, rows, needed) for member in (uid, *others)]
        related = sorted(rows[code] for code in needed if code in rows)
        return {"selected": uid, "suite": slug, "document": original["doc"],
                "language": original["lang"], "requested": target, "by_id": by_id, "by_label": by_label,
                "expected": {k: reference[k] for k in ("status", "value", "unit", "citations")},
                "row_count": len(rows), "rows": [row for _, row in related], "forms": forms}


def explain(study: Study, runs: list[Submission], report: dict, cases: list[dict], grouping: dict | None,
            *, request: str | None = None, case: str | None = None, first: str = "failed") -> dict:
    """Use the same verdicts as study score. Never serialize an unusable reply."""
    evidence = Evidence(study, runs, report, cases)
    uid = _select(evidence.verdicts, request=request, case=case, first=first, readers=len(runs))
    members = set()
    if grouping is not None:
        for group in grouping["groups"]:
            if uid in group["requests"]:
                members.update(group["requests"])
                break
    others = [member for member in evidence.questions if member != uid and member in members]
    return {"schema": "veritas-explanation-v1", **evidence.info, **evidence.record(uid, others)}


MESSAGES = {
    "missed_answer": ("The table has a matching row.", "V tabulce je odpovídající řádek."),
    "missed_conflict": ("The ID and name point to different rows.", "Kód a název označují různé řádky."),
    "missed_unknown": ("The requested ID or name is missing.", "Požadovaný kód nebo název v tabulce chybí."),
    "wrong_value": ("The number differs.", "Číslo se liší."),
    "wrong_unit": ("The unit differs.", "Jednotka se liší."),
    "missing_citations": ("Required citations are missing.", "Chybí povinné citace."),
    "bad_citations": ("The citations do not justify this answer.", "Citace tuto odpověď nedokládají."),
    "abstained": ("The reader abstained.", "Systém se zdržel odpovědi."),
    "invalid_format": ("Invalid response format.", "Neplatný formát odpovědi."),
    "wrong_id": ("The reply has a different question ID.", "Odpověď má jiný identifikátor otázky."),
    "empty": ("The reply was empty.", "Odpověď byla prázdná."),
    "timeout": ("The request timed out.", "Vypršel čas pro odpověď."),
    "transport_error": ("The request failed in transit.", "Přenos selhal."),
    "context_limit": ("The input exceeded the context limit.", "Zadání přesáhlo délku kontextu."),
    "refusal": ("The reader declined to answer.", "Systém odmítl odpovědět."),
}


def render(result: dict, language: str) -> str:
    """Leave the original question, field values and protocol status names unchanged."""
    def tr(english, czech):
        return czech if language == "cs" else english

    def decision(item):
        if item is None:
            return tr("no usable response", "nepoužitelná odpověď")
        value = f" {item['value'].strip()} {item['unit'].strip()}" if item["status"] == "answer" else ""
        return item["status"] + value + "  [" + ", ".join(item["citations"]) + "]"

    missing = tr("absent", "chybí")
    target = result["requested"]
    id_label = next((r["label"] for r in result["rows"] if r["id"] == result["by_id"]), missing)
    lines = [f"{result['suite']} / {result['document']}  ·  {result['language']}",
             f"{tr('Requested ID', 'Požadovaný kód')}  {target['id']}  →  {id_label}",
             f"{tr('Requested name', 'Požadovaný název')}  {target['label']}  →  {result['by_label'] or missing}",
             f"{tr('Expected', 'Správná odpověď')}  {decision(result['expected'])}",
             "", f"{tr('Relevant rows', 'Související řádky')}  {len(result['rows'])}/{result['row_count']}"]
    for row in result["rows"]:
        lines.append(f"  {row['id']}  |  {row['label']}  |  {row['value']} {row['unit']}")
    if len(result["readers"]) > 1:
        lines.append("")
        for reader in result["readers"]:
            revision = reader["revision"] or tr("unknown revision", "neznámá verze")
            lines.append(f"{reader['run']}  {reader['provider']} / {reader['model']}  ·  {revision}")
    if "exposure_check" in result:
        lines.extend(["", tr(*EXPOSURE_NOTES[result["exposure_check"]["status"]])])
    if result["plan"]:
        plan = result["plan"]
        status = (tr("saved digest matched", "uložený otisk souhlasí") if plan["expected_digest_supplied"]
                  else tr("no saved digest supplied", "uložený otisk nebyl zadán"))
        lines.extend(["", f"{tr('Plan', 'Plán')}  {plan['sha256']}  ·  {status}"])
    for form in result["forms"]:
        lines.extend(["", f"{form['case']}  ·  {form['request']}", form["question"]])
        for reader, reply in zip(result["readers"], form["replies"], strict=True):
            flag = tr("PASS", "SPRÁVNĚ") if reply["passed"] else tr("FAIL", "CHYBA")
            lines.append(f"  {reader['run']}  {reader['model']}  ·  {flag}  ·  {decision(reply['answer'])}")
            if not reply["passed"] and "number_in_cited_row" in reply["weak_checks_passed"]:
                lines.append("     " + tr("The cited row contains this number and unit.",
                                         "Citovaný řádek obsahuje toto číslo i jednotku."))
            for error in reply["errors"]:
                lines.append("     " + tr(*MESSAGES[error]))
            if reply["missing_citations"]:
                lines.append("     " + tr("Needed", "Chybějící citace") + "  "
                             + ", ".join(reply["missing_citations"]))
            if reply["unrecognized_rows"]:
                lines.append("     " + tr("Unknown row IDs", "Neznámé řádky")
                             + "  " + ", ".join(reply["unrecognized_rows"]))
    return "\n".join(lines)
