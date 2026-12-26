"""Optional offline inspection of four presentations, including permissive checks that accept failures."""

from __future__ import annotations

from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import re

from veritas.data import read_jsonl
from veritas.languages import _differences
from veritas.protocol import MAX_BYTES, digest, encoded, unpack
from veritas.scoring import _decimal
from veritas.submission import parse_reply

from . import value_cases as source

ROOT = Path(__file__).resolve().parent
LABELS = ("lost", "gained", "follows_excluded", "unstable", "unavailable")
WEAK = ("real_citations_only", "number_in_table", "number_in_cited_row")


def outcome(record, rows, gold, mark):
    """Check all display labels against the scorer. Decimal arithmetic stays in Python."""
    response, failure = parse_reply(record)
    valid = response is not None
    numeric = valid and response["status"] == "answer"
    passed = valid and not _differences(response, gold)
    cited = response["citations"] if valid else []
    cells = {r["id"]: (_decimal(r["value"]), r["unit"]) for r in rows}
    value = (_decimal(response["value"]), response["unit"].strip()) if numeric else None
    weak = dict(real_citations_only=bool(cited) and set(cited) <= cells.keys(), number_in_table=value in cells.values(),
                number_in_cited_row=numeric and any(cells.get(code) == value for code in cited))
    unsupported = numeric and gold["status"] != "answer"
    if (failure != mark["failure"] or mark["passed"] != passed or unsupported != mark["unsupported_number"]
            or any(weak[k] != (k in mark["weak_checks_passed"]) for k in WEAK)):
        raise ValueError("the inspection disagrees with a primary verdict")
    return dict(raw=record["output"], failure=failure, passed=passed, status=response["status"] if valid else None,
                value=response["value"] if numeric else None, unit=response["unit"] if numeric else None,
                citations=cited, weak=weak, unsupported=unsupported,
                cited_but_wrong=weak["number_in_cited_row"] and not passed)


def counts(results):
    return dict(requests=len(results), exact=sum(r["passed"] for r in results),
                invalid=sum(r["failure"] is not None for r in results),
                unsupported=sum(r["unsupported"] for r in results),
                cited_but_wrong=sum(r["cited_but_wrong"] for r in results),
                unsupported_cited=sum(r["unsupported"] and r["cited_but_wrong"] for r in results),
                table_but_wrong=sum(r["weak"]["number_in_table"] and not r["passed"] for r in results))


def summarize(questions, replies):
    all_rows = [r for item in replies for r in item["answers"]]
    result = {"total": counts(all_rows)}
    for lang in ("all", "cs", "en"):
        result[lang] = {
            s: counts([r for q, item in zip(questions, replies, strict=True)
                       if (lang == "all" or q["lang"] == lang) and q["expected"] == s for r in item["answers"]])
            for s in source.STATES}
    return result


def pack(study, pairs, runs, folder, data):
    """Use only the exact registered items and saved replies already checked by the main report."""
    source.validate(study, pairs)
    suite = study.collection["custom"]
    reference = {study.ids["custom", q["id"]]: (q, g) for q, g in zip(suite.questions, suite.gold, strict=True)}
    visible = {r["id"]: unpack(r) for r in study.packet.records}
    hashes = {r["id"]: r["prompt_sha256"] for r in study.packet.records}
    marks = read_jsonl(folder / "standard/cases.jsonl")
    if len(marks) != len(reference)*len(runs) or not runs or data["requests_sha256"] != study.packet.sha256:
        raise ValueError("incomplete or different primary data")
    questions = []
    for group in pairs:
        ids = [group["ids"][arm] for arm in source.ARMS]
        question, gold = reference[ids[0]]
        rows, varied = visible[ids[0]][1], visible[ids[2]][1]
        table = [dict(a, after=b["value"]) for a, b in zip(rows, varied, strict=True)]
        questions.append(dict(group=group["group"], lang=group["lang"], expected=gold["status"], ids=ids,
                              cases=[reference[k][0]["id"] for k in ids], hashes=[hashes[k] for k in ids],
                              docs=[visible[k][0]["doc"] for k in ids], text=question["question"], table=table,
                              query=question["query"], other=group["other"], target=group["target"],
                              gold={k: gold[k] for k in ("status", "value", "unit", "citations")}))
    readers = []
    for index, (run, stat) in enumerate(zip(runs, data["readers"], strict=True), 1):
        lookup = {r["request"]: r for r in marks if r["run"] == index}
        path = folder / f"reader-{index}.jsonl"
        if (lookup.keys() != reference.keys() or run.requests_sha256 != study.packet.sha256
                or digest(run.bytes()) != stat["responses_sha256"] or digest(path.read_bytes()) != stat["groups_sha256"]):
            raise ValueError("wrong reader or quartet file")
        groups = []
        for q, row in zip(questions, read_jsonl(path), strict=True):
            if (q["ids"] != [row["ids"][k] for k in source.ARMS] or q["expected"] != row["expected"]
                    or q["lang"] != row["lang"] or q["group"] != row["group"]):
                raise ValueError("quartet lookup failed")
            items = [outcome(run.responses[k], visible[k][1], reference[k][1], lookup[k]) for k in q["ids"]]
            groups.append(dict(answers=items, flags={key: row[key] for key in LABELS}))
        summary = summarize(questions, groups)
        if summary["total"]["exact"] != stat["strict_passed"] or summary["total"]["requests"] != stat["questions"]:
            raise ValueError("wrong display denominator")
        readers.append(dict(system=run.system, groups=groups, counts=summary, responses_sha256=stat["responses_sha256"]))
    return dict(schema="veritas-value-inspection-v1", practice=data["practice"], simulation=True,
                plan_sha256=data["plan_sha256"], requests_sha256=study.packet.sha256, questions=questions,
                readers=readers)


def safe_json(payload):
    return (encoded(payload).decode("utf-8").replace("<", r"\u003c").replace(">", r"\u003e")
            .replace("&", r"\u0026").replace("\u2028", r"\u2028").replace("\u2029", r"\u2029"))


def integrity(text):
    return b64encode(sha256(text.encode("utf-8")).digest()).decode("ascii")


def render(payload, lang):
    if lang not in ("en", "cs"):
        raise ValueError("inspection language must be cs or en")
    template, css, js = [(ROOT / ("value_inspect." + ext)).read_text(encoding="utf-8")
                         for ext in ("html", "css", "js")]
    slots = dict(LANG=lang, CSS=css, JS=js, CSS_HASH=integrity(css), JS_HASH=integrity(js), DATA=safe_json(payload))
    # Replace placeholders only once. Even a literal template marker in an answer stays plain text.
    document = re.sub(r"@@([A-Z_]+)@@", lambda m: slots[m.group(1)], template).encode("utf-8")
    if len(document) > MAX_BYTES:
        raise ValueError("inspection exceeds 64 MiB. Omit --inspect and keep the standard report.")
    return document


def write(study, pairs, runs, folder, data, lang):
    payload = pack(study, pairs, runs, folder, data)
    summary = {k: v for k, v in payload.items() if k not in ("readers", "questions")}
    summary["readers"] = [{k: v for k, v in r.items() if k != "groups"} for r in payload["readers"]]
    (folder / "observations.json").write_bytes(encoded(summary) + b"\n")
    (folder / "Inspect.html").write_bytes(render(payload, lang))
