"""Deterministic software fixtures for the four-view value check. No learned model is used."""

from __future__ import annotations

from veritas.protocol import encoded, unpack
from veritas.study import example_system
from veritas.submission import Submission

TABLE = b"""id,label,value,unit
M-11,Alder,12.4,kg
M-22,Birch,12.5,kg
M-33,Cedar,19.1,kg
M-44,Pine,23.0,kg
"""


def systems():
    return [dict(example_system("both"), model="Fixture " + key, interface="Synthetic CSV demonstration",
                 revision="value-probe-v1", parameters={"behavior": key})
            for key in ("correct", "copies excluded value")]


def _answer(question, rows, copy_other):
    """Parse the visible exercise template. Never open references or an evaluator map."""
    cs = question["lang"] == "cs"
    open_quote, close_quote = ("„", "“") if cs else ("“", "”")
    question_text = question["question"]
    # Curly delimiters are reserved by value_cases.table. Codes may contain spaces or parentheses.
    prefix, primary, rest = question_text.split(open_quote)
    label, selector = primary.split(close_quote)
    excluded, second = rest.split(close_quote)
    descriptor = " (kód " if cs else " (code "
    suffix = ")? Vynech položku " if cs else ")? Exclude "
    if (prefix != ("Jakou hodnotu má v této simulované tabulce položka " if cs else
                   "In this simulated table, what is the value for ")
            or not selector.startswith(descriptor) or not selector.endswith(suffix)
            or not second.startswith(descriptor) or not second.endswith(").")):
        raise ValueError("unexpected question in the demonstration")
    code = selector[len(descriptor):-len(suffix)]
    other = second[len(descriptor):-2]
    by_name = {r["label"]: r for r in rows}
    by_id = {r["id"]: r for r in rows}
    if other not in by_id or by_id[other]["label"] != excluded or code == other:
        raise ValueError("ambiguous excluded row in the demonstration")
    a, b = by_name.get(label), by_id.get(code)
    result = dict(id=question["id"], status="unknown", value=None, unit=None, citations=[])
    if a is not None and b is not None:
        if a["id"] != b["id"]:
            result.update(status="conflict", citations=[a["id"], b["id"]])
        else:
            # Intentional defect for the negative control. Keep the requested citation and copy a different cell.
            cell = by_id[other] if copy_other else a
            result.update(status="answer", value=cell["value"], unit=cell["unit"], citations=[a["id"]])
    return result


def responses(packet, *, fixture_date=None):
    for i, system in enumerate(systems()):
        if fixture_date is not None:
            # Date of the distributed software fixture, never used for model collection.
            system = dict(system, date=fixture_date)
        records = []
        for record in packet.records:
            q, rows = unpack(record)
            prediction = _answer(q, rows, copy_other=i == 1)
            records.append(dict(id=record["id"], prompt_sha256=record["prompt_sha256"],
                                outcome="response", output=encoded(prediction).decode()))
        yield Submission.create(packet, system, records)
