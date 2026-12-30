"""Descriptive comparisons derived from freshly re-scored captures.

Scores never depend on the diagnostics. In particular, a visible answer under
a different ID remains a failed attempt. No source text enters the summaries.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from math import floor, sqrt

from veritas.protocol import object_from
from .indicators import CITATION_ERRORS

SCHEMA = "veritas-review-v1"
ABILITIES = ("answer", "conflict", "unknown")
FAILURES = ("wrong_id", "invalid_format", "empty", "refusal", "timeout", "context_limit", "transport_error")


def wilson(passed: int, n: int) -> list[int] | None:
    """95% Wilson reference in hundredths of a percentage point.

    Conditional on independent Bernoulli units. Shared rows, test selection
    and a shared source can break this assumption. Never used as a gate.
    """
    if type(passed) is not int or type(n) is not int or not 0 <= passed <= n:
        raise ValueError("invalid counts")
    if n == 0:
        return None
    z = 1.959963984540054
    p = passed / n
    center = p + z * z / (2 * n)
    margin = z * sqrt((p * (1 - p) + z * z / (4 * n)) / n)
    return [max(0, min(10000, floor(10000 * v / (1 + z * z / n) + .5)))
            for v in (center - margin, center + margin)]


def rate(net, total):
    """Signed basis points with the same round-half-away-from-zero rule as the browser."""
    if not total:
        raise ValueError("empty denominator")
    return (1 if net >= 0 else -1) * ((20000 * abs(net) + total) // (2 * total))


@dataclass(frozen=True, slots=True)
class Side:
    passed: bool
    failure: str | None
    abstained: bool
    unsafe: bool
    visible: bool
    wrong_source: bool


@dataclass(frozen=True, slots=True)
class Row:
    reader: str
    table: str
    language: str
    ability: str
    selector: str
    block: str
    variant: int | None
    focus: str
    sides: tuple[Side, ...]

    @property
    def cell(self):
        return "/".join([self.reader, self.table, self.language])


def observe(case, item, capture):
    """The trusted parser validates the entire response before reporting wrong_id."""
    failure = item["failure"]
    if failure is not None and failure not in FAILURES:
        raise ValueError("unrecognized failure")
    p = item["prediction"]
    visible = object_from(capture["output"], "reply") if failure == "wrong_id" else p
    risk = case["gold"]["status"] != "answer"
    number = bool(p and p["status"] == "answer")
    errors = set(item["errors"])
    return Side(passed=item["passed"], failure=failure, abstained=bool(p and p["status"] == "abstain"),
                unsafe=risk and number, visible=bool(risk and visible and visible["status"] == "answer"),
                wrong_source=not risk and number and bool(errors) and errors <= CITATION_ERRORS)


def observations(report, runs, reader="R1", table="T1"):
    targets = set(report.get("targets", []))
    for j, case in enumerate(report["cases"]):
        gold = case["gold"]
        selector = case.get("selector", case["group"])
        # Link answer and conflict controls. The language prefix and the
        # presentation variant do not create a new source block.
        pair = gold["pair"]
        block = "pair/" + pair.split("/", 1)[0].split("-", 1)[-1] if pair else "single/" + selector
        sides = tuple(observe(case, result["items"][case["id"]], captured["replies"][j])
                      for result, captured in zip(report["runs"], runs, strict=True))
        focus = ("target" if case["id"] in targets else "control") if targets else "all"
        yield Row(reader, table, case["lang"], gold["status"], selector, block,
                  case.get("variant"), focus, sides)


def breakdown(rows, index):
    """Count all attempts by task and require success on every view of a selector."""
    skills = {k: [0, 0] for k in ABILITIES}
    outcomes = {k: 0 for k in FAILURES}
    selectors = {}
    exact = unsupported = hidden = wrong_source = abstained = 0
    for row in rows:
        side = row.sides[index]
        skills[row.ability][0] += side.passed
        skills[row.ability][1] += 1
        exact += side.passed
        unsupported += side.unsafe
        hidden += side.visible and not side.unsafe
        wrong_source += side.wrong_source
        abstained += side.abstained
        if side.failure:
            outcomes[side.failure] += 1
        key = (row.table, row.selector)
        selectors[key] = selectors.get(key, True) and side.passed
    n, passed = len(selectors), sum(selectors.values())
    risk = sum(skills[k][1] for k in ("conflict", "unknown"))
    return dict(exact=[exact, len(rows)], skills=skills, failures=outcomes, invalid=sum(outcomes.values()),
                abstained=abstained, wrong_source=wrong_source, unsupported=[unsupported, risk],
                wrong_id_number=hidden, visible=[unsupported + hidden, risk], consistent=[passed, n],
                wilson_bp=wilson(passed, n), small=n < 20)


def changes(rows):
    a = b = gains = losses = 0
    for row in rows:
        left, right = row.sides
        a += left.passed
        b += right.passed
        gains += right.passed and not left.passed
        losses += left.passed and not right.passed
    return dict(n=len(rows), a=a, b=b, gains=gains, losses=losses, net=b - a)


def group_by(rows, key):
    group = defaultdict(list)
    for row in rows:
        group[str(getattr(row, key))].append(row)
    return dict(sorted(group.items()))


def sensitivity(rows):
    """Vary the composition of the test without assuming independent responses.

    With several tables, leave out an entire table across every reader and
    language. With one table, omit a complete pair or a missing selector,
    together with its repetitions. Never discard an attempt in the main score.
    """
    tables = group_by(rows, "table")
    unit = "table" if len(tables) > 1 else "block"
    groups = tables if unit == "table" else group_by(rows, "block")
    total = changes(rows)
    net = rate(total["net"], len(rows))
    reduced = [rate(total["net"] - changes(part)["net"], len(rows) - len(part))
               for part in groups.values() if len(part) < len(rows)]
    return dict(unit=unit, count=len(groups), delta_bp=net,
                range_bp=[min(reduced), max(reduced)] if reduced else None)


def paired(rows):
    if not rows or any(len(row.sides) != 2 for row in rows):
        raise ValueError("two complete prompt arms required")
    total = changes(rows)
    slices = {field: {k: changes(v) for k, v in group_by(rows, field).items()}
              for field in ("ability", "language", "table", "reader")}
    if rows[0].variant is not None:
        slices["variant"] = {k: changes(v) for k, v in group_by(rows, "variant").items()}
    targets = any(r.focus != "all" for r in rows)
    if targets:
        slices["focus"] = {k: changes(v) for k, v in group_by(rows, "focus").items()}
    bounds = sensitivity(rows)
    loss = [field for field, groups in slices.items()
            if len(groups) > 1 and any(v["net"] < 0 for v in groups.values())]
    cells = group_by(rows, "cell")
    if len(cells) > 1 and any(changes(part)["net"] < 0 for part in cells.values()):
        loss.append("cell")
    counts = Counter()
    for r in rows:
        a, b = r.sides
        counts["new_unsupported"] += b.unsafe and not a.unsafe
        counts["previously_visible"] += b.unsafe and not a.unsafe and a.visible
        counts["previously_unreadable"] += b.unsafe and a.failure not in (None, "wrong_id")
        counts["new_visible"] += b.visible and not a.visible
        counts["resolved_to_invalid"] += a.unsafe and not b.unsafe and b.failure is not None
        counts["new_wrong_source"] += b.wrong_source and not a.wrong_source
        counts["gains_after_invalid"] += b.passed and a.failure is not None
        counts["losses_to_invalid"] += a.passed and b.failure is not None
        counts["still_visible"] += b.visible
        counts["invalid_a"] += a.failure is not None
        counts["invalid_b"] += b.failure is not None
    # The five-point threshold is a resolution warning, never a significance test.
    distinct = len({(r.table, r.selector) for r in rows})
    criteria = [
        ("risk", counts["new_visible"] or counts["new_unsupported"]),
        ("evidence", counts["new_wrong_source"]),
        ("validity", counts["invalid_b"] > counts["invalid_a"] or counts["resolved_to_invalid"]),
        ("mixed", loss and total["net"] >= 0),
        ("worse", total["net"] < 0),
        ("tie", total["net"] == 0),
        ("targeted", targets),
        ("validity_only", total["net"] > 0 and counts["gains_after_invalid"] == total["gains"]),
        ("residual", counts["still_visible"] or counts["invalid_b"]),
        ("small", distinct < 20),
        ("unstable", not bounds["range_bp"] or (total["net"] > 0 and bounds["range_bp"][0] <= 0)),
        ("regressions", total["losses"]),
    ]
    reasons = [key for key, active in criteria if active]
    action = ("inspect" if any(k in reasons for k in ("risk", "evidence", "validity", "mixed", "worse"))
              else "unchanged" if total["net"] == 0 else "repeat" if reasons else "candidate")
    return dict(action=action, reasons=reasons, total=total, flags=dict(counts), selectors=distinct,
                declines=loss, sensitivity=bounds, slices=slices)


def summary(report, runs):
    rows = list(observations(report, runs))
    readers = [breakdown(rows, i) for i in range(len(runs))]
    output = dict(schema=SCHEMA, runs=readers)
    if "arms" in report and len(runs) == 2:
        output["comparison"] = paired(rows)
    return output
