"""Connect the public Places-72 records to the read-only browser comparison."""
from __future__ import annotations

from experiments.places import collect, register, replay
from experiments.places.report import ROUTES
from .anchor import pack_trials

TABLES = register.TABLES


def pack(result):
    summary = result["summary"]
    names = {code: model[0] for code, model in collect.MODELS.items()}
    if summary["plan"]["models"] != collect.MODELS or summary["evidence"]["plan_sha256"] != replay.PLAN:
        raise ValueError("unrecognized Places-72 configuration")
    data = pack_trials(result, readers=names, routes=ROUTES, tables=TABLES)
    if data["comparison"] != result["review"]["comparison"]:
        raise ValueError("group names or counts differ from the primary study order")
    ties = {}
    for table in TABLES:
        matched = [row for row in result["verdicts"] if row["table"] == table and row["equal_conflict"]]
        cases = {row["case"] for row in matched}
        if len(cases) != 1 or len(matched) != 2 * len(ROUTES):
            raise ValueError("unmatched equal-estimate comparison")
        ties[table], = cases
    return dict(data, ties=ties)


def build():
    return pack(replay.checked())
