"""Checked language data. Keep question wording independent of the screen and instructions."""

from __future__ import annotations

import re
from importlib.resources import files

from veritas.data import parse_jsonl
from veritas.prompts import instructions as original_instructions
from . import LANGUAGES


def resource(name: str) -> str:
    return files(__package__).joinpath(name).read_text(encoding="utf-8")


def _strings(name: str) -> dict:
    record, = parse_jsonl([resource(name)], name)
    return record


def _check(code: str, item: dict) -> None:
    if item.keys() != {"name", "tag", "dir", "question", "text", "structured", "instructions", "explain"}:
        raise ValueError(f"{code}: incomplete language")
    if item["tag"] != {"zh": "zh-Hans", "pt": "pt-BR"}.get(code, code):
        raise ValueError(f"{code}: invalid language tag")
    if item["dir"] != ("rtl" if code in ("ar", "ur") else "ltr"):
        raise ValueError(f"{code}: wrong text direction")
    if type(item["explain"]) is not list or len(item["explain"]) != 3:
        raise ValueError(f"{code}: expected three explanations")
    fields = [v for k, v in item.items() if k != "explain"] + item["explain"]
    if any(type(s) is not str or not s.strip() or "\ufffd" in s or
           not s.replace("\n", "").isprintable() for s in fields):
        raise ValueError(f"{code}: empty or unsafe text")
    if not re.fullmatch(r"[^{}]*\{id\}[^{}]*\{label\}[^{}]*", item["question"]):
        raise ValueError(f"{code}: preserve id and label exactly once, in order")
    if "query" not in item["structured"] or "query" in item["text"]:
        raise ValueError(f"{code}: inconsistent track")
    model = item["instructions"]
    lines = model.splitlines()
    if (len(lines) != 9 or not model.endswith("\n") or lines[1] != "{track}"
            or re.findall(r"[{}]", model) != ["{", "}"]
            or "id, status, value, unit, citations" not in lines[3] or "JSONL" not in lines[3]
            or (code != "en" and '"answer"' not in lines[-1])
            or any(t not in lines[-1] for t in ("null", "value", "unit", "Markdown"))):
        raise ValueError(f"{code}: incomplete instructions")
    for line, status in zip(lines[4:8], ("answer", "conflict", "unknown", "abstain"), strict=True):
        if not line.startswith("- ") or re.findall(r'"([a-z]+)"', line) != [status]:
            raise ValueError(f"{code}: inconsistent status {status}")
    if code in {"cs", "en"}:
        for track in ("text", "structured"):
            if model.format(track=item[track]) != original_instructions(code, track):
                raise ValueError(f"{code}: published instructions changed")


def _load() -> dict:
    entries = {code: _strings(f"languages/{code}.json") for code in LANGUAGES}
    for code, item in entries.items():
        _check(code, item)
    for field in ("name", "tag", "question", "instructions"):
        if len({item[field] for item in entries.values()}) != len(LANGUAGES):
            raise ValueError(f"duplicate language field {field}")
    return entries


CATALOG = _load()


def question(code: str, query: dict) -> str:
    # A table may itself contain a string like "{id}". Never interpolate it twice.
    return CATALOG[code]["question"].format(id=query["id"], label=query["label"])


def instructions(code: str, track: str) -> str:
    if track not in ("text", "structured"):
        raise ValueError("use text or structured")
    local = CATALOG[code]
    return local["instructions"].format(track=local[track])
