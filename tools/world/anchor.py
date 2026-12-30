"""Bundle paired recordings without mixing studies or changing first replies."""
from __future__ import annotations

from veritas.protocol import digest, encoded
from veritas.world import diagnostics, indicators, review, trial
from veritas.world.reminders import REMINDERS

ROUTES = {"A": "qwen25-05", "B": "qwen25-15", "C": "qwen3-06", "D": "qwen3-17", "E": "smollm2-360"}
TABLES = ("ferries", "silos", "probes")


def pack_trials(result, *, readers, routes, tables):
    s = result["summary"]
    rows, records = {}, {}
    slots = {f"{k}/{table}/{code}" for table in tables for code in ("cs", "en") for k in routes}
    if (set(result["sessions"]) != slots or set(s["sessions"]) != slots or set(readers) != set(routes)
            or len(set(routes.values())) != len(routes) or len(tables) != 3):
        raise ValueError("all combinations of model, table and language are required")
    total = dict(A=0, B=0, fixed=0, lost=0, new_unsafe=0, new_from_invalid=0,
                 resolved_unsafe=0, resolved_to_invalid=0)
    for path, data in result["sessions"].items():
        model, table, code = path.split("/")
        plan, runs = trial.restore(data)
        if (len(runs) != 2 or len(plan.base.cases) != 12 or plan.mode != "all" or plan.targets
                or plan.base.codes[0] != code or plan.notes != ["", REMINDERS[code]]
                or runs[0]["name"] != readers[model]
                or rows.setdefault(table, plan.base.rows) != plan.base.rows or digest(data) != s["sessions"][path]):
            raise ValueError("unmatched study packet")
        outputs = [[r["output"] for r in run["replies"]] for run in runs]
        if not all(type(v) is str for items in outputs for v in items):
            raise ValueError("unrecorded attempt")
        _, report = trial.evaluate(data)
        figures = indicators.aggregate(report)["runs"]
        details = diagnostics.details(plan.base, runs, report)
        # Bind the displayed question-level labels as well as chart-level totals.
        proof = dict(figures=figures, cases=details["cases"])
        records[path] = dict(tests=digest(data), outputs=outputs, proof=digest(encoded(proof)))
        for k in total:
            if k in ("A", "B"):
                total[k] += figures["AB".index(k)]["scores"]["exact"][0]
            else:
                total[k] += details["changes"][k]
    all_pairs = s["total"]
    expected = dict(all_pairs["changes"])
    expected["new_from_invalid"] = sum(r["new_unsafe"] and r["A"]["failure"] is not None
                                       for r in result["verdicts"])
    count = 12 * len(slots)
    if (all_pairs["pairs"] != count or len(result["verdicts"]) != count
            or any(total[k] != expected[k] for k in total if k not in ("A", "B"))
            or any([total[k], count] != all_pairs[k]["exact"] for k in ("A", "B"))):
        raise ValueError("published and displayed results disagree")
    # Rebuild from the checked captures in route order so R1 and T1
    # refer to the displayed first reader and table. Preserve the old proof.
    summary = review.compare(result["sessions"][f"{k}/{table}/{code}"]
                             for k in routes for table in tables for code in ("cs", "en"))
    pair = summary["comparison"]
    if ([pair["total"][k.lower()] for k in "AB"] != [total[k] for k in "AB"]
            or pair["flags"]["new_unsupported"] != total["new_unsafe"] or pair["selectors"] != 36):
        raise ValueError("review and archive disagree")
    # JSON object keys sort alphabetically. Keep the study order separately so
    # e.g. R1 is SmolLM3 in Places, even though its letter S sorts after L.
    return dict(rows=rows, sessions=records, readers=readers, routes=routes, order=list(routes),
                tables=list(tables), total=total, comparison=pair)


def pack(result):
    return pack_trials(result, readers=result["summary"]["readers"], routes=ROUTES, tables=TABLES)


def build():
    from experiments.anchor.verify import checked
    return pack(checked())
