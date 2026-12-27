"""Pack first replies once. The browser rebuilds the exact prompts and complete private-test bytes."""
from __future__ import annotations

from veritas.protocol import digest, encoded
from veritas.world import guided, indicators


def pack(sessions: dict[str, bytes]) -> dict:
    if set(sessions) != {"cs", "en"}:
        raise ValueError("two registered languages required")
    common, groups, data = None, None, {}
    for code, raw in sessions.items():
        project, mode, runs = guided.restore(raw)
        if not (mode == "stress-all" and list(project.codes) == [code]
                and len(runs) == 5 and len(project.cases) == 48):
            raise ValueError("unexpected study dimensions")
        fields = dict(rows=project.rows, names=[r["name"] for r in runs])
        selectors = [(c["selector"], c["variant"]) for c in project.cases]
        if common is not None and (common != fields or groups != set(selectors)):
            raise ValueError("unmatched language blocks")
        common, groups = fields, set(selectors)
        scores = indicators.aggregate(guided.evaluate(raw)[1])
        outputs = [[r["output"] for r in run["replies"]] for run in runs]
        if not all(type(value) is str for items in outputs for value in items):
            raise ValueError("unrecorded output")
        data[code] = dict(tests=digest(raw), requests=project.packet.sha256, outputs=outputs,
                          figures=digest(encoded(scores["runs"])))
    return {**common, "languages": data}


def build():
    from experiments.relay.verify import checked
    from experiments.relay.receipts import LETTERS

    result = checked()
    for code, raw in result["sessions"].items():
        metrics = indicators.aggregate(guided.evaluate(raw)[1])["runs"]
        for k, row in zip(LETTERS, metrics, strict=True):
            checked_model = result["summary"][code]["models"][k]
            if any(row[key] != checked_model[key] for key in ("scores", "stability")):
                raise ValueError("published counts disagree")
    return pack(result["sessions"])
