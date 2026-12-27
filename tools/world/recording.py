"""Replay a pair of first replies from each public Signal-48 journal.

The reader sees the original shuffled request. Only the local scorer sees its key.
No model weights, provider, transcript edits or translated prompts are involved.
"""
from __future__ import annotations

import json

from experiments.constrained.verify import FROZEN, ORDER, ORIGINAL, RESULTS, calculate
from veritas.data import parse_jsonl
from veritas.protocol import Study, digest, read_file, suites
from veritas.world import LANGUAGES
from .board import ARCHIVE, group
from .hosted import labels as common_labels
from .portable import HERE

CASES = ("s09", "s10")
JOURNALS = {
    "qwen": "6dfcabfeca6e5a25029f82b33baa492fe902daed4f3e6e914a220d87749ca2f1",
    "smol": "141c67c552768268727ba95b59c8aed04c963829c46bdbd7f195a288aaf4ff38",
}
FIELDS = set("""
    play title expected cited excluded both focus all original same missing matched invalid clear
    archive replay question brief
""".split())
REUSE = ("open", "wrongRow", "paste", "lead", "scope", "format", "constrained", "constrainedNote", "method")


def labels() -> dict:
    entries, = parse_jsonl([read_file(HERE / "recording.json").decode()], "recording.json")
    common = common_labels()
    if set(entries) != set(LANGUAGES):
        raise ValueError("incomplete replay language list")
    for code, row in entries.items():
        if type(row) is not dict or set(row) != FIELDS or any(
                type(v) is not str or not v or not v.isprintable() or v != v.strip()
                or "\ufffd" in v for v in row.values()):
            raise ValueError(f"{code}: incomplete replay labels")
        row.update({name: common[code][name] for name in REUSE})
    return entries


def _lines(data: bytes, field: str) -> dict:
    rows = list(map(json.loads, data.splitlines()))
    index = {row[field]: (i, row) for i, row in enumerate(rows, 1)}
    if len(index) != len(rows):
        raise ValueError("duplicate recording reference")
    return index


def build() -> dict:
    report, files = calculate()
    if any(read_file(RESULTS / name) != data for name, data in files.items()):
        raise ValueError("recorded results differ from the verified study")
    study = group("constrained", report)
    task = Study.create(suites(str(FROZEN / "suite")))
    questions = _lines(read_file(FROZEN / "suite/questions.jsonl"), "id")
    gold = _lines(read_file(FROZEN / "suite/gold.jsonl"), "id")
    requests = {r["id"]: r for r in task.packet.records}
    results = {(r["case"], r["run"]): r for r in map(json.loads, files["cases.jsonl"].splitlines())}
    journals, models = {}, {}
    for key, model in zip(ORDER, study["models"], strict=True):
        data = read_file(ORIGINAL / key / "responses.jsonl")
        if digest(data) != JOURNALS[key]:
            raise ValueError("first replies differ from the pinned source")
        journals[key] = _lines(data, "id")
        models[key] = {"name": model["model"], "path": model["source"]}
    cases = {}
    for case in CASES:
        line, q = questions[case]
        ref_line, ref = gold[case]
        uid = task.ids["custom", case]
        req = requests[uid]
        payload = json.loads(req["prompt"].splitlines()[-1])
        shown = {k: q[k] for k in ("doc", "lang", "question")}
        if (payload["questions"] != [dict(shown, id=uid)] or line != ref_line
                or digest(req["prompt"].encode()) != req["prompt_sha256"]):
            raise ValueError("reader question and scoring key do not align")
        tied = [row["id"] for row in payload["rows"]
                if row["value"] == ref["value"] and row["unit"] == ref["unit"]]
        if (ref["citations"] != [q["query"]["id"]] or tied != ["SVP-861", "SVP-672"]
                or ref["value"] != "99.32" or ref["unit"] != "kPa"):
            raise ValueError("the two pressure gauges have changed")
        item = dict(id=uid, group=case, lang=q["lang"], question=q["question"], query=q["query"],
                    gold=dict(ref, id=uid))
        replies = {}
        for run, key in enumerate(ORDER, 1):
            position, response = journals[key][uid]
            result = results[case, run]
            if (response["prompt_sha256"] != req["prompt_sha256"] or response["outcome"] != "response"
                    or result["request"] != uid or result["lang"] != q["lang"]):
                raise ValueError("an archived reply belongs to a different prompt")
            replies[key] = dict(line=position, output=response["output"],
                                errors=result["errors"], passed=result["passed"], failure=result["failure"])
        cases[case] = dict(item=item, request=req, replies=replies, line=line, tied=tied)
    return dict(cases=cases, models=models, labels=labels(), commit=ARCHIVE)
