"""Link the public pilot's four related tables and two languages in the offline review."""

from __future__ import annotations

from collections import defaultdict

from .protocol import Study, digest, encoded
from .study_zip import pack
from .territories import PACKET, REFERENCES

DOCUMENTS = ("czso-2024-people", "czso-2025-people", "czso-2024-years", "czso-2025-years")


def navigation(study: Study, cases: list[dict], readers: int) -> tuple[dict, bytes]:
    """Only the exact public study may place a copy of the reader task in this page."""
    if (study.packet.sha256, study.references_sha256) != (PACKET, REFERENCES):
        raise ValueError("unexpected public pilot")
    groups = defaultdict(dict)
    equal = set()
    suite = study.collection["custom"]
    for q, gold in zip(suite.questions, suite.gold, strict=True):
        uid = study.ids["custom", q["id"]]
        groups[q["query"]["id"], q["query"]["label"]][q["lang"], q["doc"]] = uid
        if gold["status"] == "conflict":
            cells = {(row["value"], row["unit"]) for row in suite.documents[q["doc"]]
                     if row["id"] in gold["citations"]}
            if len(cells) == 1:
                equal.add(uid)
    tracks = [{lang: [g[lang, doc] for doc in DOCUMENTS] for lang in ("cs", "en")}
              for g in groups.values()]
    if len(tracks) != 10 or len(equal) != 16:
        raise ValueError("incomplete public pilot")
    summaries = []
    focus = []
    for i in range(1, readers + 1):
        passed = {c["request"] for c in cases if c["run"] == i and c["passed"]}
        full = sum(set(ids) <= passed for group in tracks for ids in group.values())
        summaries.append(dict(all_four=full, equal_conflicts=len(passed & equal)))
        focus.extend(c["request"] for c in cases if c["run"] == i and not c["passed"]
                     and "decision_correct" in c["weak_checks_passed"]
                     and {"missing_citations", "bad_citations"}.intersection(c["errors"]))
    prompts = b"".join(encoded(item) + b"\n" for item in study.packet.records)
    if digest(prompts) != PACKET:
        raise ValueError("modified pilot requests")
    data = pack({"TASK.txt": study.packet.instructions(), "packet.json": study.packet.metadata(),
                 "requests.jsonl": prompts})
    return dict(groups=tracks, scores=summaries, equal=sorted(equal), focus=min(focus, default=None)), data
