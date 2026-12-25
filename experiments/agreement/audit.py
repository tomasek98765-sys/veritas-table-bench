"""Independent recount for the six archived pairs only. No imports from the scorer."""

from collections import Counter
from decimal import Decimal
import json
from unicodedata import normalize

from experiments.signal48.audit import verdict

LEVELS = ("decision_value", "same_citations", "row_check", "numeric_row", "one_id")


def _mentioned(text, code):
    """Literal search with manual boundaries as an independent check on the regex."""
    text, code = normalize("NFC", text), normalize("NFC", code)
    i = text.find(code)
    while i != -1:
        j = i + len(code)
        around = (text[i - 1] if i else " ") + text[j:j + 1]
        if all(not ch.isalnum() and ch != "_" for ch in around):
            return True
        i = text.find(code, i + 1)
    return False


def _measurement(obj):
    if obj["value"] is None:
        return None
    return Decimal(obj["value"]), obj["unit"]


def _classify(uid, gold, question, table, outputs):
    # The archived streams contain single-line JSON with canonical decimal strings.
    # The older Signal audit checks that assumption and scores each attempt directly.
    spec = dict(request=uid, expected=gold, rows=table, excluded=None)
    metrics = [verdict(spec, text)[0] for text in outputs]
    passing = [bool(m["passed"]) for m in metrics]
    if any(m["invalid"] or m["abstained"] for m in metrics):
        return passing, 0, None
    x, y = map(json.loads, outputs)
    kind = x["status"]
    if kind != y["status"] or _measurement(x) != _measurement(y):
        return passing, 0, None
    ids = sorted(x["citations"])
    if ids != sorted(y["citations"]):
        return passing, 1, None
    selected = [r for r in table if r["id"] in ids]
    if len(selected) != len(ids):
        return passing, 2, None
    if kind != "answer":
        return passing, (3 if len(ids) == (2 if kind == "conflict" else 0) else 2), None
    if len(selected) != 1 or _measurement(selected[0]) != _measurement(y):
        return passing, 2, None
    found = [r["id"] for r in table if _mentioned(question["question"], r["id"])]
    reason = None
    if gold["status"] != "answer":
        reason = "expected_" + gold["status"]
    elif _measurement(gold) != _measurement(selected[0]):
        reason = "wrong_measurement"
    elif ids != gold["citations"]:
        reason = "wrong_row"
    return passing, 4 + int(found == ids), reason


def audit(study, runs, report, rows):
    """Check all paired verdicts, numeric errors, rule decisions and aggregate counts."""
    by_id = {study.ids[slug, gold["id"]]: gold for slug, suite in study.collection.items() for gold in suite.gold}
    counts = Counter()

    def check(test, detail):
        if not test:
            raise ValueError(f"independent agreement audit failed at {detail}")

    for req, row in zip(study.packet.records, rows, strict=True):
        uid = req["id"]
        body = json.loads(req["prompt"].splitlines()[-1])
        q, = body["questions"]
        passing, level, reason = _classify(uid, by_id[uid], q, body["rows"],
                                           [run.responses[uid]["output"] for run in runs])
        check((row["request"], row["passed"], row["numeric_error"], row["lang"], row["expected"])
              == (uid, passing, reason, q["lang"], by_id[uid]["status"]), uid)
        check([k for k in LEVELS if row[k]] == list(LEVELS[:level]), uid)
        for group in ("all", q["lang"], by_id[uid]["status"]):
            counts[group, "total"] += 1
            counts[group, "both_correct"] += int(sum(passing) == 2)
            for pos, k in enumerate(LEVELS):
                if pos < level:
                    counts[group, k, "retained"] += 1
                    counts[group, k, ("both_wrong", "one_correct", "both_correct")[sum(passing)]] += 1
                    if reason is not None:
                        counts[group, k, reason] += 1
                else:
                    counts[group, k, "review"] += 1
                    counts[group, k, "both_correct_review"] += int(sum(passing) == 2)
    for group, stats in {"all": report["counts"], **report["by_language"], **report["by_expected"]}.items():
        for key in ("total", "both_correct"):
            check(stats[key] == counts[group, key], (group, key))
        for level in LEVELS:
            values = dict(stats["rules"][level])
            values.update(values.pop("errors", {}))
            for key, value in values.items():
                check(value == counts[group, level, key], (group, level, key))
