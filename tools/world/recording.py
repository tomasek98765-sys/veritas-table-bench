"""Replay every first reply from the public, fixed-structure Signal-48 journals.

The reader sees the original shuffled request. Only the local scorer sees its key.
No model weights, provider, transcript edits or translated prompts are involved.
"""
from __future__ import annotations

import json
import re
from itertools import product

from experiments.constrained.verify import FROZEN, ORDER, ORIGINAL, RESULTS, calculate
from experiments.signal48.audit_inputs import audit
from experiments.matched import verify as matched
from veritas.data import parse_jsonl
from veritas.protocol import Study, digest, read_file, suites
from veritas.world import LANGUAGES
from .board import ARCHIVE, SIZE_ARCHIVE, group
from .hosted import labels as common_labels
from .portable import HERE, label_script, script_data

CASES = tuple(f"s{i:02}" for i in range(1, 49))
TOPICS = ("pressure", "temperature", "level", "illuminance")
JOURNALS = {
    "qwen": "6dfcabfeca6e5a25029f82b33baa492fe902daed4f3e6e914a220d87749ca2f1",
    "smol": "141c67c552768268727ba95b59c8aed04c963829c46bdbd7f195a288aaf4ff38",
    "small": "50e5dd44d1a0db24cdab4ff36c873a0c493aeef276cc381c04cf295dc54555f0",
    "large": "1485ede7c80ffa5fb19b5a2e1f668474c422569bda8140a58aead6307147a6b9",
}
FIELDS = set("""
    play title expected cited excluded both focus all original same missing matched invalid clear
    archive replay question brief
    ties two split absent direct withSkip pressure temperature level illuminance
    byCode byLabel sameValue tiedRow extraRows conflictReason missingCode missingLabel
    invalidReply chooseCase jumpScore jumpSource
""".split())
REUSE = ("open", "wrongRow", "paste", "lead", "scope", "format", "constrained", "constrainedNote", "method",
         "sizeNote", "pairs")
SLOTS = {
    "extraRows": ("id",),
    "conflictReason": ("id", "label", "row"),
    "missingCode": ("id",),
    "missingLabel": ("label",),
}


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
        for field, text in row.items():
            slots = re.findall(r"\{([a-z]+)\}", text)
            plain = re.sub(r"\{[a-z]+\}", "", text)
            if sorted(slots) != sorted(SLOTS.get(field, ())) or any(c in plain for c in "{}<>"):
                raise ValueError(f"{code}: invalid replay placeholder in {field}")
        row.update({name: common[code][name] for name in REUSE})
    return entries


def _lines(data: bytes, field: str) -> dict:
    rows = list(map(json.loads, data.splitlines()))
    index = {row[field]: (i, row) for i, row in enumerate(rows, 1)}
    if len(index) != len(rows):
        raise ValueError("duplicate recording reference")
    return index


def _archive() -> tuple[dict, dict, dict]:
    """Only combine the case index. Scores and source links stay within each registered pair."""
    journals, models, results = {}, {}, {}
    sources = (
        ("constrained", ARCHIVE, calculate, RESULTS, ORIGINAL, ORDER),
        ("matched", SIZE_ARCHIVE, matched.calculate, matched.RESULTS, matched.ORIGINAL, matched.ORDER),
    )
    for study_id, commit, replay, folder, original, order in sources:
        report, files = replay()
        if any(read_file(folder / name) != data for name, data in files.items()):
            raise ValueError("recorded results differ from the verified study")
        study = group(study_id, report)
        for key, model in zip(order, study["models"], strict=True):
            data = read_file(original / key / "responses.jsonl")
            if key in journals or digest(data) != JOURNALS[key]:
                raise ValueError("first replies differ from the pinned source")
            journals[key] = _lines(data, "id")
            models[key] = dict(name=model["model"], path=model["source"], commit=commit,
                               study=study_id, date=study["date"])
        for row in map(json.loads, files["cases.jsonl"].splitlines()):
            if row["run"] not in (1, 2):
                raise ValueError("unknown run in recorded study")
            pair = row["case"], order[row["run"] - 1]
            if pair in results:
                raise ValueError("duplicate recording reference")
            results[pair] = row
    if set(models) != set(JOURNALS):
        raise ValueError("incomplete set of pinned journals")
    return models, journals, results


def build() -> dict:
    inputs = audit(FROZEN)
    task = Study.create(suites(str(FROZEN / "suite")))
    task.verify(FROZEN / "Signal-48.zip")
    questions = _lines(read_file(FROZEN / "suite/questions.jsonl"), "id")
    gold = _lines(read_file(FROZEN / "suite/gold.jsonl"), "id")
    requests = {r["id"]: r for r in task.packet.records}
    models, journals, results = _archive()
    if set(results) != set(product(CASES, models)) or any(set(j) != set(inputs) for j in journals.values()):
        raise ValueError("incomplete coverage of first attempts")
    cases = {}
    cells = set()
    for case in CASES:
        line, q = questions[case]
        ref_line, ref = gold[case]
        uid = task.ids["custom", case]
        req = requests[uid]
        observed = inputs[uid]
        payload = json.loads(req["prompt"].splitlines()[-1])
        shown = {k: q[k] for k in ("doc", "lang", "question")}
        if (payload["questions"] != [dict(shown, id=uid)] or line != ref_line
                or digest(req["prompt"].encode()) != req["prompt_sha256"]):
            raise ValueError("reader question and scoring key do not align")
        tied = [row["id"] for row in payload["rows"]
                if row["value"] == ref["value"] and row["unit"] == ref["unit"]]
        if case in ("s09", "s10") and (ref["citations"] != [q["query"]["id"]]
                or tied != ["SVP-861", "SVP-672"] or ref["value"] != "99.32" or ref["unit"] != "kPa"):
            raise ValueError("the two pressure gauges have changed")
        if len(tied) != (2 if ref["status"] == "answer" else 0):
            raise ValueError("unexpected tied-value control")
        topic = q["doc"].removeprefix("signal-")
        cells.add((topic, q["lang"], observed["style"], ref["status"]))
        matches = {field: next((r["id"] for r in payload["rows"] if r[field] == q["query"][field]), None)
                   for field in ("id", "label")}
        unit, = {r["unit"] for r in payload["rows"]}
        item = dict(id=uid, group=case, lang=q["lang"], question=q["question"], query=q["query"],
                    gold=dict(ref, id=uid))
        replies = {}
        for key in models:
            position, response = journals[key][uid]
            result = results[case, key]
            if (response["prompt_sha256"] != req["prompt_sha256"] or response["outcome"] != "response"
                    or result["request"] != uid or result["lang"] != q["lang"]):
                raise ValueError("an archived reply belongs to a different prompt")
            replies[key] = dict(line=position, output=response["output"],
                                errors=result["errors"], passed=result["passed"], failure=result["failure"])
        cases[case] = dict(item=item, request=req, replies=replies, line=line, tied=tied,
                           topic=topic, style=observed["style"], excluded=observed["excluded"],
                           byCode=matches["id"], byLabel=matches["label"], unit=unit)
    if cells != set(product(TOPICS, ("cs", "en"), ("direct", "excluded"), ("answer", "conflict", "unknown"))):
        raise ValueError("ambiguous navigation between public questions")
    # Canonical JSON sorts dictionary keys. Preserve the registered pair and column order separately.
    return dict(cases=cases, models=models, modelOrder=list(models), labels=labels(), commit=ARCHIVE, topics=TOPICS)


def script(data: dict) -> str:
    """Share repeated prompt and reply text across all Signal-48 cases."""
    # A literal split preserves every byte, including commas in quoted values,
    # broken JSON and whitespace. Never parse an answer to compress it.
    parts = {}

    def store(text):
        return [parts.setdefault(piece, len(parts)) for piece in text.split(",")]

    cases = {}
    for key, case in data["cases"].items():
        req = case["request"]
        replies = {k: dict(v, output=store(v["output"])) for k, v in case["replies"].items()}
        cases[key] = dict(case, request=dict(req, prompt=store(req["prompt"])), replies=replies)
    block = dict(data, cases=cases)
    labels = "data.labels=" + label_script(block.pop("labels")) + ";" if "labels" in block else ""
    return """const RecordingData=(()=>{
  const [parts,data]=""" + script_data([list(parts), block]) + """;
  """ + labels + """
  const restore=ids=>ids.map(id=>parts[id]).join(",");
  for(const sample of Object.values(data.cases)) {
    sample.request.prompt=restore(sample.request.prompt);
    for(const reply of Object.values(sample.replies)) reply.output=restore(reply.output);
  }
  return data;
})();"""
