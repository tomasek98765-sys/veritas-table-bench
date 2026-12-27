"""Independent checks for translation review. This measures structure, never language quality."""
from __future__ import annotations

from collections import Counter
import json
import re

from veritas.data import key
from veritas.protocol import digest, encoded
from veritas.world import LANGUAGES, PROTOCOL
from veritas.world.catalog import CATALOG, instructions
from veritas.world.engine import Project, SAMPLE, build, parse_csv
from .review_fields import inventory, revision
from veritas.world.results import practice, report


def require(condition, label):
    if not condition:
        raise ValueError(f"language audit: {label}")


def _answer(rows: list[dict], query: dict) -> dict:
    by_id = [r for r in rows if r["id"] == query["id"]]
    by_label = [r for r in rows if key(r["label"]) == key(query["label"])]
    if not by_id or not by_label:
        return dict(status="unknown", value=None, unit=None, citations=[])
    if by_id == by_label:
        row, = by_id
        return dict(status="answer", value=row["value"], unit=row["unit"], citations=[row["id"]])
    return dict(status="conflict", value=None, unit=None, citations=sorted([by_id[0]["id"], by_label[0]["id"]]))


def verify(project: Project) -> None:
    seen, signatures = set(), {}
    requests = project.packet.records
    require(len(project.cases) == len(requests) == 3 * len(project.codes) * len(project.rows), "sample count")
    for case, request in zip(project.cases, requests, strict=True):
        uid = case["id"]
        require(set(request) == {"prompt", "id", "prompt_sha256"}, "reader envelope")
        require(request["id"] == uid and bool(re.fullmatch(r"w-[0-9a-f]{32}", uid)), "opaque identifier")
        require(uid not in seen and digest(request["prompt"].encode()) == request["prompt_sha256"], "request")
        seen.add(uid)
        intro, blob = request["prompt"].removesuffix("\n").rsplit("\n", 1)
        lang = case["lang"]
        active = lang if project.prompts == "match" else project.prompts
        require(intro == instructions(active, project.track), "instruction language")
        body = json.loads(blob)
        require(set(body) == {"rows", "questions", "document"} and body["document"] == "custom",
                "visible fields")
        row, = body["questions"]
        require(body["rows"] == project.rows and row["lang"] == lang and row["id"] == uid, "preserved data")
        fields = {"id", "lang", "question", "doc"}
        if project.track == "structured":
            fields.add("query")
        require(set(row) == fields and row["doc"] == "custom", "reader projection")
        # Parse only the text actually sent, before consulting the reference.
        terms = re.split(r"\{(?:id|label)\}", CATALOG[lang]["question"])
        pattern = r"(\S+?)".join(re.escape(s) for s in terms[:2]) + "(.+?)" + re.escape(terms[2])
        parsed = re.fullmatch(pattern, row["question"])
        require(parsed, "text selector")
        query = {"id": parsed[1], "label": parsed[2]}
        require(query == case["query"] == row.get("query", query), "selector mismatch")
        expected = _answer(project.rows, query)
        observed = {k: case["gold"][k] for k in expected}
        observed["citations"] = sorted(observed["citations"])
        require(expected == observed, "key disagrees with table")
        signature = signatures.setdefault(lang, {})
        require(encoded(query) not in signature, "duplicate selector")
        signature[encoded(query)] = encoded(observed)
    require(set(signatures) == set(project.codes), "coverage")
    require(all(v == next(iter(signatures.values())) for v in signatures.values()), "unpaired question")
    require(project.packet.sha256 == digest(project.requests()), "packet hash")


def matrix() -> dict:
    """Check all prompt choices in both tracks plus the two automatic mixed sets."""
    rows = parse_csv(SAMPLE)
    fields = inventory()
    condition_hashes = {}
    seen = set()
    for track in ("text", "structured"):
        matching = build(rows, track=track)
        verify(matching)
        matched = {req["id"] for req in matching.packet.records}
        require(not seen & matched, "track identifier collision")
        condition_hashes[track + "/match"] = matching.packet.sha256
        for prompts in LANGUAGES:
            project = build(rows, prompts=prompts, track=track)
            verify(project)
            ids = {req["id"] for req in project.packet.records}
            require(not ids & seen, "instruction identifier collision")
            require(ids & matched == {c["id"] for c in matching.cases if c["lang"] == prompts},
                    "matching prompts and fixed prompts disagree")
            seen.update(ids)
            condition_hashes[track + "/" + prompts] = project.packet.sha256
    project = build(rows)
    checks = report(project, practice())
    require([r["summary"]["passed"] for r in checks["runs"]] == [84, 168], "rule controls")
    counts = Counter(c["gold"]["status"] for c in project.cases)
    return dict(protocol=PROTOCOL, note="Mechanical checks only. No human approval or model measurement.",
                languages=list(LANGUAGES), tracks=["text", "structured"],
                guide_labels={code: len(fields[code]["guide"]) for code in LANGUAGES},
                replay_labels={code: len(fields[code]["replay"]) for code in LANGUAGES},
                interface_labels={code: len(fields[code]["interface"]) for code in LANGUAGES},
                web_labels={code: len(fields[code]["web"]) for code in LANGUAGES},
                question_instruction_track_combinations=len(LANGUAGES) ** 2 * 2,
                distinct_requests=len(seen), packet_sha256=condition_hashes,
                sample=dict(rows=len(rows), questions=len(project.cases), statuses=dict(counts),
                            pairs=len(checks["runs"][0]["pairs"]),
                            practice=[r["summary"] for r in checks["runs"]]),
                locale_sha256={c: revision(c, fields[c]) for c in LANGUAGES})


if __name__ == "__main__":
    print(json.dumps(matrix(), ensure_ascii=False, indent=2))
