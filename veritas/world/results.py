"""Re-score complete runs and compare chosen languages using the original scoring rules."""

from __future__ import annotations

from itertools import combinations
import re

from veritas.data import key, parse_jsonl
from veritas.languages import _differences
from veritas.protocol import digest, encoded, object_from
from veritas.scoring import evaluate, validate_prediction
from veritas.submission import parse_reply, validate_responses
from . import REPORT, SCHEMA
from .engine import MAX_OUTPUT, MAX_SAVE, Project, build

_FIELDS = {"id", "status", "value", "unit", "citations"}
_ENVELOPE = {"id", "prompt_sha256", "outcome", "output"}
PRACTICE = ("id", "both")


def rules(project: Project, mode: str) -> list[dict]:
    """Two deterministic controls on selectors. Neither reads gold or runs a model."""
    if mode not in PRACTICE:
        raise ValueError("use id or both")
    by_id = {r["id"]: r for r in project.rows}
    by_label = {key(r["label"]): r for r in project.rows}
    outputs = []
    for case in project.cases:
        query = case["query"]
        a, b = by_id.get(query["id"]), by_label.get(key(query["label"]))
        reply = dict(id=case["id"], status="unknown", value=None, unit=None, citations=[])
        if a and (mode == "id" or a is b):
            reply.update(status="answer", value=a["value"], unit=a["unit"], citations=[a["id"]])
        elif a and b:
            reply.update(status="conflict", citations=[a["id"], b["id"]])
        outputs.append(reply)
    return outputs


def _parse_case(case: dict, response: dict) -> tuple[dict | None, str | None]:
    if "echo" not in case:
        return parse_reply(response)
    # First validate the ID the model actually saw. Never accept a routing ID as the echo.
    value, failure = parse_reply(dict(response, id=case["echo"]))
    if value is not None:
        value = dict(value, id=case["id"])
    return value, failure


def _read(project: Project, raw: str) -> tuple[str, list[dict | None], list[str | None]]:
    if type(raw) is not str or len(raw.encode()) > MAX_OUTPUT:
        raise ValueError("expected at most 2 MiB of UTF-8 JSONL")
    lines = re.split(r"\r\n?|\n", raw.removeprefix("\ufeff"), maxsplit=len(project.cases) + 1)
    if lines[-1] == "":
        lines.pop()
    if len(lines) != len(project.cases):
        raise ValueError(f"expected exactly {len(project.cases)} lines")
    data = parse_jsonl(lines, "answers")
    if all(r.keys() == _ENVELOPE for r in data):
        checked = validate_responses(project.packet, data)
        values, failures = zip(*(_parse_case(c, checked[c["id"]]) for c in project.cases))
        return "raw", list(values), list(failures)
    if "echo" in project.cases[0]:
        raise ValueError("stability tests require complete captured responses")
    if not all(r.keys() == _FIELDS for r in data):
        raise ValueError("use one complete file of predictions or captured responses")
    by_id = {}
    for i, row in enumerate(data, 1):
        validate_prediction(row, f"line {i}")
        by_id[row["id"]] = row
    if set(by_id) != {c["id"] for c in project.cases}:
        raise ValueError("answer IDs do not match these requests exactly once")
    return "predictions", [by_id[c["id"]] for c in project.cases], [None] * len(data)


def _language(project: Project, predictions: list[dict | None], failures: list[str | None],
              indices: list[int]) -> tuple[dict, list[dict]]:
    gold = [project.cases[i]["gold"] for i in indices]
    # The frozen scorer expects a complete prediction list. A transient sentinel fails
    # a missing item and its pair. It is never counted or serialized as a real abstention.
    submitted = [predictions[i] or dict(id=project.cases[i]["id"], status="abstain",
                                        value=None, unit=None, citations=[]) for i in indices]
    assessed = evaluate(gold, submitted)
    totals = assessed["summary"]
    totals.update(invalid=0, decision_correct=0, citation_cases=0, grounded=0)
    for i, result in zip(indices, assessed["results"], strict=True):
        pred = predictions[i]
        ref = project.cases[i]["gold"]
        if failures[i]:
            totals["abstained"] -= 1
            totals["invalid"] += 1
            result["errors"] = [failures[i]]
        if ref["citations"]:
            totals["citation_cases"] += 1
        if pred and pred["status"] == ref["status"]:
            totals["decision_correct"] += 1
            if ref["citations"] and set(ref["citations"]) == set(pred["citations"]):
                totals["grounded"] += 1
        result.update(prediction=pred, failure=failures[i])
    return totals, assessed["results"]


def _pairs(project: Project, items: dict) -> list[dict]:
    """Compare only valid answers for changes, retaining all cases for pass rates."""
    groups = {}
    for case in project.cases:
        group = groups.setdefault(case["group"], {})
        if case["lang"] in group:
            raise ValueError("repeated language in aligned group")
        group[case["lang"]] = items[case["id"]]
    if any(set(group) != set(project.codes) for group in groups.values()):
        raise ValueError("missing language in aligned group")
    pairs = []
    for a, b in combinations(project.codes, 2):
        metrics = dict(left=a, right=b, total=len(groups), both_passed=0, left_only=0, right_only=0,
                       both_failed=0, comparable=0, different=0, same_failed=0,
                       status_changed=0, value_changed=0, unit_changed=0, citations_changed=0)
        for group in groups.values():
            left, right = group[a], group[b]
            if left["passed"] and right["passed"]:
                metrics["both_passed"] += 1
            elif left["passed"] or right["passed"]:
                metrics["left_only" if left["passed"] else "right_only"] += 1
            else:
                metrics["both_failed"] += 1
            if left["failure"] or right["failure"]:
                continue
            metrics["comparable"] += 1
            changes = _differences(left["prediction"], right["prediction"])
            if changes:
                metrics["different"] += 1
                for field in changes:
                    metrics[field + "_changed"] += 1
            elif not left["passed"]:
                metrics["same_failed"] += 1
        pairs.append(metrics)
    return pairs


def check_sources(sources: list) -> None:
    if (type(sources) is not list or len(sources) > 2
            or any(type(s) is not dict for s in sources)):
        raise ValueError("expected zero, one or two sources")
    if sources and sources != practice() and not all(s.keys() == {"answers"} for s in sources):
        raise ValueError("keep rule examples separate from supplied output")


def practice() -> list[dict]:
    return [{"rule": name} for name in PRACTICE]


def score(project: Project, source: dict) -> dict:
    if source.keys() == {"rule"}:
        kind = source["rule"]
        predictions = rules(project, kind)
        failures = [None] * len(predictions)
    elif source.keys() == {"answers"}:
        kind, predictions, failures = _read(project, source["answers"])
    else:
        raise ValueError("unexpected source")
    by_language, items, total = {}, {}, {}
    for code in project.codes:
        indices = [i for i, c in enumerate(project.cases) if c["lang"] == code]
        summary, results = _language(project, predictions, failures, indices)
        by_language[code] = summary
        for k, count in summary.items():
            total[k] = total.get(k, 0) + count
        items.update({r["id"]: r for r in results})
    return dict(kind=kind, summary=total, languages=by_language, pairs=_pairs(project, items), items=items)


def report(project: Project, sources: list[dict]) -> dict:
    check_sources(sources)
    return dict(schema=REPORT, project=project.settings(), cases=project.cases,
                runs=[score(project, source) for source in sources])


def save(project: Project, sources: list[dict]) -> bytes:
    """Persist inputs only. Digests catch accidental drift, not intentional rewriting."""
    report(project, sources)
    payload = dict(schema=SCHEMA, project=project.settings(), sources=sources)
    result = encoded(dict(payload, sha256=digest(encoded(payload)))) + b"\n"
    if len(result) > MAX_SAVE:
        raise ValueError("session exceeds the 12 MiB limit")
    return result


def restore(data: bytes) -> tuple[Project, list[dict]]:
    if not isinstance(data, bytes) or len(data) > MAX_SAVE:
        raise ValueError("invalid session or file larger than 12 MiB")
    obj = object_from(data.decode("utf-8"), "workspace")
    settings = obj.get("project")
    if (obj.get("schema") != SCHEMA or type(settings) is not dict or "sources" not in obj
            or not {"rows", "languages", "prompts", "track"}.issubset(settings)):
        raise ValueError("expected a Veritas language workspace")
    project = build(settings["rows"], settings["languages"],
                    prompts=settings["prompts"], track=settings["track"])
    if data != save(project, obj["sources"]):
        raise ValueError("session bytes or request hashes differ")
    return project, obj["sources"]
