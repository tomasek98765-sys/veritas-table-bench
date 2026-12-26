"""Two intentionally ambiguous toy suites with the same packet and opposite verdicts on the review queue."""

from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas.review.queue_rules import screen
from veritas.data import load_suite, write_jsonl
from veritas.protocol import Study, encoded
from veritas.study import example_system
from veritas.study_metrics import score
from veritas.submission import Submission

TABLE = b"id,label,value,unit\nK-17,Elm,45.4,kg\nK-23,Maple,51.3,kg\n"


def suite(path, intended):
    """The task schema validates literal mentions. It cannot certify unambiguous human wording."""
    (path / "documents").mkdir(parents=True)
    (path / "documents/example.csv").write_bytes(TABLE)
    questions, references = [], []
    for i, code in enumerate(("K-17", "K-23", "X-10", "X-11")):
        uid = "case-" + str(i+1)
        word = "Elm or Ash" if i < 2 else "Ash"
        questions.append(dict(id=uid, doc="example", lang="en", question=f"Mass for {word} ({code})?",
                              query=dict(id=code, label=intended if i < 2 else "Ash")))
        if i < 2 and intended == "Elm":
            ref = (dict(status="answer", value="45.4", unit="kg", citations=["K-17"]) if i == 0 else
                   dict(status="conflict", value=None, unit=None, citations=["K-17", "K-23"]))
            references.append(dict(id=uid, pair="one", **ref))
        else:
            references.append(dict(id=uid, pair=None, status="unknown", value=None, unit=None, citations=[]))
    write_jsonl(path / "questions.jsonl", questions)
    write_jsonl(path / "gold.jsonl", references)
    return Study.create({"fixture": load_suite(path)})


def fixture(packet):
    records = []
    for q in packet.records:
        if "X-11" in q["prompt"]:
            body = dict(status="answer", citations=["K-17"], value="45.4", unit="kg")
        else:
            body = dict(status="unknown", citations=[], value=None, unit=None)
        records.append(dict(id=q["id"], prompt_sha256=q["prompt_sha256"], outcome="response",
                            output=encoded(dict(id=q["id"], **body)).decode()))
    info = dict(example_system("id"), date="2026-12-26", model="Handwritten ambiguity fixture",
                parameters={"method": "test fixture"})
    return Submission.create(packet, info, records)


def example():
    with TemporaryDirectory() as work:
        a, b = [suite(Path(work) / label, label) for label in ("Elm", "Ash")]
        if a.packet != b.packet or a.references_sha256 == b.references_sha256:
            raise ValueError("the fixture must have identical prompts and distinct references")
        run = fixture(a.packet)
        info, rows = screen(a.packet, run)
        if screen(b.packet, run) != (info, rows):
            raise ValueError("the review tool saw private data")
        bounds = info["totals"]
        scores = [score(study, [run])[0]["runs"][0]["counts"]["passed"] for study in (a, b)]
        if scores != [bounds["lower"], bounds["upper"]] or scores != [1, 3]:
            raise ValueError("the two references must attain both interval endpoints")
        return dict(fixture=True, requests_sha256=a.packet.sha256, responses_sha256=info["responses_sha256"],
                    references_sha256=[x.references_sha256 for x in (a,b)], scores=scores, totals=bounds)


if __name__ == "__main__":
    print(json.dumps(example(), indent=2))
