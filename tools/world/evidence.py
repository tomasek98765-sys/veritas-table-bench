"""Build a bilingual, offline evidence explorer from the same cases the CLI scores."""
from __future__ import annotations

import json

from tools.verify_release import EDIT_PINS
from veritas.evidence import keys
from veritas.evidence_examples import CREDIT, example_pair, examples, price, question
from veritas.protocol import digest, read_file
from .portable import HERE, ROOT, script_data


def _trials():
    """Design changes are kept apart from the 22 scoreable reader exercises."""
    withdrawn = price("withdrawn", day="Tue")
    withdrawn["rows"] = withdrawn["rows"][1:]
    conflict = price("conflict", exclude=["B"])
    conflict["rows"][1]["value"] = "11"
    trials = [price("ok"), price("banned", day="Tue", exclude=["A"]), withdrawn,
              price("missing", plan="R"), conflict, price("priority", policy="unique"),
              price("trace", evidence="trace")]
    return trials


def review():
    return {k["id"]: dict(state=k["state"], known=k["known"]) for k in keys(_trials())}


def _item(case):
    return dict(task=case, text={lang: question(case, lang) for lang in ("cs", "en")})


def data():
    exercises = list(examples())
    cases = {}
    for c, k in zip(exercises, keys(exercises), strict=True):
        if k["state"] != "ready":
            raise ValueError(f"{k['id']}: cannot build a blocked exercise")
        cases[c["id"]] = dict(**_item(c), key=k, pair=example_pair(c["id"]))
    folder = ROOT / "experiments/edits/results"
    saved = {}
    for filename, pin in EDIT_PINS.items():
        raw = read_file(folder / filename)
        if digest(raw) != pin:
            raise ValueError(f"the archived value edits have changed: {filename}")
        saved[filename] = raw
    summary = json.loads(saved["summary.json"])
    if summary["probes_sha256"] != EDIT_PINS["probes.jsonl"]:
        raise ValueError("the archived value edits have changed")
    records = [r for r in map(json.loads, saved["cases.jsonl"].splitlines())
               if r["case"] in ("d028", "d034")]
    if len(records) != 4 or {(r["lang"], r["reader"]) for r in records} != {
            (lang, reader) for lang in ("cs", "en") for reader in ("window", "gru")}:
        raise ValueError("incomplete Sokolov replay")
    return dict(cases=cases, review=review(), trials={c["id"]: _item(c) for c in _trials()},
                credit=CREDIT, probes=records, results=summary["readers"])


def script(*, direct=False):
    return "\n".join(("const EvidenceData=" + script_data(data()) + ";",
                      "const EvidencePreview=" + ("true" if direct else "false") + ";",
                      read_file(HERE / "evidence_score.js").decode(),
                      read_file(HERE / "evidence_compare.js").decode(),
                      read_file(HERE / "evidence_ui.js").decode()))
