"""Check the six-table design from saved cells and annotations, without model output."""

from __future__ import annotations

from collections import Counter, defaultdict
from decimal import Decimal

from veritas.languages import alignment
from veritas.protocol import Study
from .table_changes import FAMILIES, TEMPLATES, VERSIONS

ROLES = ("value", "updated", "split", "split_updated", "no_id", "no_label")
_TEMPLATES = {name: {"cs": cs, "en": en} for name, cs, en in TEMPLATES}


def _require(ok, text):
    if not ok:
        raise ValueError(f"table design: {text}")


def _changes(left, right):
    return {(i, k) for i, (a, b) in enumerate(zip(left, right, strict=True)) for k in a if a[k] != b[k]}


def _inspect(tables, selector):
    """Infer the active row from a one-cell change. A row number is never supplied as metadata."""
    _require(all(len(table) == 8 for table in tables.values()), "expected eight rows")
    base, update = tables["base"], tables["update"]
    _require(len({row["unit"] for row in base}) == 1, "expected a single unit")
    delta = _changes(base, update)
    _require(len(delta) == 1, "expected just one updated cell")
    primary, column = delta.pop()
    _require(column == "value" and len({Decimal(r["value"]) for r in base + update}) == 9,
             "expected a new, distinct numeric value")
    swapped = tables["swap"]
    difference = _changes(base, swapped)
    _require(len(difference) == 2 and (primary, selector) in difference, "expected a two-row selector swap")
    difference.remove((primary, selector))
    secondary, field = difference.pop()
    _require(field == selector and base[primary][field] == swapped[secondary][field]
             and base[secondary][field] == swapped[primary][field], "selectors were not exchanged")
    amended = tables["swap-update"]
    _require(_changes(swapped, amended) == {(primary, "value")}
             and amended[primary]["value"] == update[primary]["value"], "inconsistent value update")
    common = "id" if selector == "label" else "label"
    for role, key, rows in (("missing-common", common, (primary,)),
                            ("missing-options", selector, (primary, secondary))):
        subset = tables[role]
        _require(_changes(base, subset) == {(row, key) for row in rows}
                 and all(subset[row][key] not in {r[key] for r in base} for row in rows),
                 f"{role} must replace exactly the specified selectors with unused strings")
    return primary, secondary, common


def _check_pattern(template, lang, table, primary, secondary, query, text):
    choices = [row for i, row in enumerate(table) if i not in (primary, secondary)]
    pattern = _TEMPLATES[template][lang].format(**query)
    _require(any(pattern.replace("$code", a["id"]).replace("$name", a["label"])
                 .replace("$other", b["label"]) == text for a in choices for b in choices if a is not b),
             "question does not match the declared template and unchanged distractor rows")


def groups(study: Study, families: list[dict]) -> list[dict]:
    """Link every request exactly once. Never infer a role from a file position or a reader."""
    _require(set(study.collection) == {"custom"}, "expected one custom suite")
    suite = study.collection["custom"]
    _require(isinstance(families, list) and len(families) == FAMILIES, "expected 24 families")
    _require(len(suite.questions) == 576 and len(alignment(suite.questions)["pairs"]) == 288,
             "expected 288 complete Czech and English pairs")
    _require(Counter(ref["status"] for ref in suite.gold) == {"answer": 192, "conflict": 192, "unknown": 192}
             and len({ref["pair"] for ref in suite.gold if ref["pair"]}) == 192,
             "unbalanced decisions or minimal pairs")
    entries = defaultdict(dict)
    for q, ref in zip(suite.questions, suite.gold, strict=True):
        key = q["lang"], q["query"]["id"], q["query"]["label"]
        records = entries[q["doc"]]
        _require(key not in records, "duplicate selector in a document and language")
        records[key] = (q["question"], ref, study.ids["custom", q["id"]])
    result, seen_documents, texts, designs = [], set(), set(), Counter()
    for number, family in enumerate(families, 1):
        _require(isinstance(family, dict) and set(family) == {"family", "template", "selector", "documents"}
                 and type(family["family"]) is int and family["family"] == number, "invalid family record")
        docs, choice, style = family["documents"], family["selector"], family["template"]
        _require(choice in ("label", "id") and isinstance(style, str) and style in _TEMPLATES, "unknown design")
        designs[choice, style] += 1
        _require(isinstance(docs, dict) and set(docs) == set(VERSIONS)
                 and all(isinstance(doc, str) and doc in entries for doc in docs.values())
                 and len(set(docs.values()) - seen_documents) == 6, "expected six different document names")
        seen_documents.update(docs.values())
        tables = {role: suite.documents[doc] for role, doc in docs.items()}
        primary, secondary, common = _inspect(tables, choice)
        base = tables["base"]
        for option in (primary, secondary):
            selector = {common: base[primary][common], choice: base[option][choice]}
            known = (("base", "update", "swap", "swap-update") if option == primary
                     else ("swap", "swap-update", "base", "update"))
            missing = (("missing-common", "missing-options") if common == "id"
                       else ("missing-options", "missing-common"))
            for lang in ("cs", "en"):
                questions, requests = set(), {}
                key = lang, selector["id"], selector["label"]
                for role, version in zip(ROLES, known + missing, strict=True):
                    records = entries[docs[version]]
                    _require(key in records, "changed annotation or wrong scope")
                    text, ref, request = records[key]
                    questions.add(text)
                    expected = "unknown" if role in ROLES[4:] else "answer" if role in ROLES[:2] else "conflict"
                    _require(ref["status"] == expected, f"wrong status for {role}")
                    requests[role] = request
                _require(len(questions) == 1 and not questions & texts, "expected one unique, unchanged question")
                text = questions.pop()
                texts.add(text)
                _check_pattern(style, lang, base, primary, secondary, selector, text)
                result.append({"family": number, "template": style, "lang": lang, "selector": choice,
                               "requests": requests})
    _require(designs == {(field, name): 3 for field in ("id", "label") for name in _TEMPLATES},
             "expected three families per template and selector")
    _require(len(texts) == 96 and seen_documents == suite.documents.keys()
             and {q for g in result for q in g["requests"].values()} == set(study.ids.values()),
             "incomplete question or table coverage")
    return result
