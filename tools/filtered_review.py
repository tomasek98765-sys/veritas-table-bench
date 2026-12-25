"""Measure how one changed row affects a reader, retaining every unavailable or invalid attempt."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas.protocol import Study, digest, encoded, object_from
from veritas.submission import Submission, parse_reply

from .filtered_tables import build, CONTRASTS

FILES = ("filters.json", "view-pairs.jsonl", "FILTERS.md")
METRICS = ("passed", "invalid", "abstained", "unsupported_number", "decision_correct", "repeated_conflict")


def factors_for(table: Path, study: Study, *, orders=False):
    """Regenerate the mapping rather than trust a sidecar supplied by an operator."""
    with TemporaryDirectory() as work:
        regenerated, factors = build(table, Path(work), orders=orders)
    if (regenerated.packet.sha256, regenerated.references_sha256) != (study.packet.sha256, study.references_sha256):
        raise ValueError("the filtered table does not reproduce the registered requests and references")
    return factors


def repeated_conflict(record):
    """Post-hoc flag only. Never change the score or treat duplicate evidence as valid."""
    if record["outcome"] != "response":
        return False
    text = record["output"].strip(" \t\r\n")
    if "\n" in text or "\r" in text:
        return False
    try:
        data = object_from(text, "reply")
    except ValueError:
        return False
    ids = data.get("citations")
    return (set(data) == {"id", "status", "citations", "value", "unit"} and data["id"] == record["id"]
            and data["status"] == "conflict" and data["value"] is data["unit"] is None
            and type(ids) is list and len(ids) == 2 and isinstance(ids[0], str) and bool(ids[0].strip())
            and ids[0] == ids[1])


def readings(study: Study, factors, run: Submission, cases, number):
    if list(study.collection) != ["custom"] or run.requests_sha256 != study.packet.sha256:
        raise ValueError("expected one matching filtered task")
    table = study.collection["custom"]
    by_id = {c["case"]: c for c in cases}
    if set(by_id) != set(factors) or len(by_id) != len(cases) or len(cases) != len(study.packet.records):
        raise ValueError("incomplete or duplicated case results")
    for q in table.questions:
        case, f = by_id[q["id"]], factors[q["id"]]
        uid = study.ids["custom", q["id"]]
        if case["request"] != uid or case["run"] != number or case["lang"] != q["lang"]:
            raise ValueError("case belongs to a different question or run")
        raw = run.responses[uid]
        answer, failure = parse_reply(raw)
        if case["failure"] != failure:
            raise ValueError("attempt availability differs from the verdict")
        obs = dict(request=uid, passed=case["passed"], invalid=failure is not None,
                   abstained=bool(answer and answer["status"] == "abstain"),
                   unsupported_number=case["unsupported_number"],
                   decision_correct="decision_correct" in case["weak_checks_passed"],
                   repeated_conflict=failure == "invalid_format" and repeated_conflict(raw))
        yield q, f, obs


def observations(study: Study, factors, run: Submission, cases, number):
    paired = defaultdict(dict)
    for q, f, obs in readings(study, factors, run, cases, number):
        key = (f["group"], q["lang"], f["target"], f["contrast"])
        side = "second" if f["second"] else "first"
        if side in paired[key] or f["contrast"] not in CONTRASTS:
            raise ValueError("invalid or duplicate table condition")
        paired[key][side] = obs
    result = []
    for (group, lang, target, contrast), pair in paired.items():
        if set(pair) != {"first", "second"}:
            raise ValueError("missing matched view")
        result.append(dict(group=group, lang=lang, target=target, contrast=contrast, **pair))
    return result


def totals(entries):
    return dict(total=len(entries), **{key: sum(item[key] for item in entries) for key in METRICS})


def summarize(pairs):
    groups, condition = {}, {}
    for contrast in CONTRASTS:
        matched = [p for p in pairs if p["contrast"] == contrast]
        first, second = ([p[side] for p in matched] for side in ("first", "second"))
        outcomes = Counter((x["passed"], y["passed"]) for x, y in zip(first, second, strict=True))
        groups[contrast] = dict(first=totals(first), second=totals(second), both=outcomes[True, True],
                                loss=outcomes[True, False], gain=outcomes[False, True], neither=outcomes[False, False])
        condition[contrast] = {(p["group"], p["lang"], p["target"]): p["second"]["unsupported_number"]
                               for p in matched}
        if not matched or len(condition[contrast]) != len(matched):
            raise ValueError("missing or duplicate matched pair")
    names, codes = condition["name"], condition["code"]
    if names.keys() != codes.keys() or names.keys() != condition["both"].keys() or len(names) != 2 * len(condition["control"]):
        raise ValueError("incomplete contrast coverage")
    cross = Counter((names[k], codes[k]) for k in names)
    primary = dict(total=len(names), name_only=cross[True, False], code_only=cross[False, True],
                   both=cross[True, True], neither=cross[False, False], difference=sum(names.values()) - sum(codes.values()))
    return dict(counts=totals([p[side] for p in pairs for side in ("first", "second")]),
                missing_numbers=primary, by_contrast=groups)


def markdown(report):
    result = ["# Matched table views / Porovnání výřezů tabulky", "",
              "Each row of the first table compares unsupported numbers on the same target and language.",
              "The difference is the count for a missing name minus the count for a missing code.",
              "Each pair contributes one outcome. The final category includes pairs without a number, even invalid attempts.",
              "Invalid replies remain failures, including conflicts citing the same ID twice.", "",
              "První tabulka porovnává čísla bez opory u stejného cíle a jazyka. Rozdíl počítá případy",
              "s chybějícím názvem minus případy s chybějícím kódem. Každá dvojice se započítá jednou.",
              "Mezi dvojicemi bez čísla mohou být i neplatné odpovědi. Rozpor se stejným kódem dvakrát je chyba.", "",
              "| Language / Jazyk | Pairs / Dvojice | Name only / Jen název | Code only / Jen kód | Both / Obojí | Neither / Ani jedno | Difference / Rozdíl |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    sections = [("All / Celkem", report["all"]), *report["by_language"].items()]
    for lang, counts in sections:
        p = counts["missing_numbers"]
        result.append(f"| {lang} | {p['total']} | {p['name_only']} | {p['code_only']} | {p['both']} | "
                      f"{p['neither']} | {p['difference']:+d} |")
    result += ["", "## Exact answers / Přesné odpovědi", "",
               "Read from the view containing the target to the one missing it. The control keeps the anchor",
               "in both views and compares left to right. Loss and gain refer to exact passes.",
               "The last columns count second-view attempts only.", "",
               "První výřez obsahuje cíl, ve druhém chybí. U kontroly se sledovaný řádek nemění a výřezy",
               "jsou v pořadí levý, pravý. Ztráty a zisky sledují přesné odpovědi. Poslední sloupce se týkají druhého výřezu.", ""]
    names = {"both": "Both missing / Chybí obojí", "code": "Missing code / Chybí kód",
             "name": "Missing name / Chybí název", "control": "Control / Kontrola"}
    for lang, section in sections:
        c = section["counts"]
        result += [f"### {lang} · {c['passed']}/{c['total']}", "",
                   "| Condition / Situace | Both pass / Obě správně | Loss / Ztráta | Gain / Zisk | Neither / Ani jedna | Exact / Přesně | Unsupported / Bez opory | Invalid / Neplatné | Duplicate conflict / Dvojí citace |",
                   "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for contrast, row in section["by_contrast"].items():
            y = row["second"]
            result.append(f"| {names[contrast]} | {row['both']} | {row['loss']} | {row['gain']} | {row['neither']} | "
                          f"{y['passed']}/{y['total']} | {y['unsupported_number']} | {y['invalid']} | "
                          f"{y['repeated_conflict']} |")
        result.append("")
    return "\n".join(result).encode()


def write(folder, study, factors, run, cases, *, number=1):
    pairs = observations(study, factors, run, cases, number)
    data = b"".join(encoded(row) + b"\n" for row in pairs)
    report = dict(schema="veritas-filtered-views-v1", requests_sha256=study.packet.sha256,
                  responses_sha256=digest(run.bytes()), pairs_sha256=digest(data), all=summarize(pairs),
                  by_language={lang: summarize([p for p in pairs if p["lang"] == lang]) for lang in ("cs", "en")})
    for name, blob in zip(FILES, (encoded(report) + b"\n", data, markdown(report)), strict=True):
        with (folder / name).open("xb") as file:
            file.write(blob)
    return report
