"""Reproduce the exploratory observation on published Relay-48 first replies."""
from __future__ import annotations

from collections import Counter
import json

from experiments.relay import verify
from veritas.submission import parse_reply
from veritas.world import diagnostics, guided
from .receipts import expect


def count():
    totals = Counter()
    for raw in verify.checked()["sessions"].values():
        project, _, runs = guided.restore(raw)
        report = guided.evaluate(raw)[1]
        ids = {row["id"] for row in project.rows}
        for source, assessed in zip(runs, report["runs"], strict=True):
            for case, reply in zip(project.cases, source["replies"], strict=True):
                shown = case["echo"]
                _, error = parse_reply(dict(reply, id=shown))
                item = assessed["items"][case["id"]]
                expect(error == item["failure"], "older scorer does not match the recorded verdict")
                totals["replies"] += 1
                if error not in (None, "wrong_id"):
                    continue
                totals["schema"] += 1
                obj = json.loads(reply["output"])
                row = obj["id"] != shown and obj["id"] in ids
                question = shown in obj["citations"] and shown not in ids
                flags = diagnostics.patterns(case, project.rows, item, reply)
                expect(row == ("rowInId" in flags) and question == ("questionInCitations" in flags),
                       "pattern detector differs from direct string matching")
                totals["wrong_id"] += error == "wrong_id"
                totals["row_in_id"] += row
                totals["question_in_citations"] += question
                totals["both_patterns"] += row and question
    return dict(totals)


if __name__ == "__main__":
    print(json.dumps(count(), sort_keys=True))
