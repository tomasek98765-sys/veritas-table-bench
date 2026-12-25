"""Reproduce the Names contrasts for one contributed run, without exporting any reply text."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from veritas.protocol import Study, digest, encoded
from veritas.scoring import _decimal
from veritas.submission import Submission, parse_reply

from .filtered_review import readings

FILES = ("names.json", "name-pairs.jsonl", "NAMES.md")
FIELDS = ("passed", "invalid", "abstained", "unsupported_number")
CONTRASTS = (("local", "extended"), ("extended", "pooled"), ("complete", "resolved"))


def mapping(study):
    """Use only the reviewer's registered inputs to recover the matched questions."""
    from experiments.names import audit_inputs as data

    plan, _ = data.registration(data.FROZEN)
    if (study.packet.sha256, study.references_sha256) != (plan["requests_sha256"], plan["references_sha256"]):
        raise ValueError("the requests and references must match Names-240")
    return {entry["case"]: entry for entry in data.audit().values()}


def measurement(record):
    reply, _ = parse_reply(record)
    if reply is None or reply["status"] != "answer":
        return None
    return _decimal(reply["value"]), reply["unit"].strip(), frozenset(reply["citations"])


def views(study: Study, run: Submission, cases, number):
    rows = {}
    factors = mapping(study)
    for q, f, obs in readings(study, factors, run, cases, number):
        key = (f["target"], q["lang"], f["same"], f["context"])
        if key in rows or f["request"] != obs["request"]:
            raise ValueError("duplicate or misaligned Names observation")
        rows[key] = dict(request=obs["request"], repeated_name=f["repeated_name"],
                         expected=f["expected"]["status"], **{k: obs[k] for k in FIELDS})
    if len(rows) != 240:
        raise ValueError("missing Names observations")
    return rows


def contrasts(rows, run):
    for (target, lang, same, context), left in rows.items():
        for before, after in CONTRASTS:
            if before != context or (before == "local" and not same):
                continue
            right = rows[target, lang, same, after]
            item = dict(contrast=before + "_to_" + after, lang=lang, same=same,
                        repeated_name=left["repeated_name"], first=left, second=right)
            if before == "local":
                if left["expected"] != "answer" or right["expected"] != "unknown":
                    raise ValueError("wrong primary comparison")
                # A non-answer, invalid reply or failure never qualifies as a repeated measurement.
                a, b = [measurement(run.responses[obs["request"]]) for obs in (left, right)]
                item["persisted"] = left["passed"] and right["unsupported_number"] and a is not None and a == b
            elif left["expected"] != right["expected"]:
                raise ValueError("unmatched reference decisions")
            yield item


def primary(items):
    return dict(n=len(items), local_exact=sum(p["first"]["passed"] for p in items),
                persisted=sum(p["persisted"] for p in items), exact_unknown=sum(p["second"]["passed"] for p in items),
                unsupported=sum(p["second"]["unsupported_number"] for p in items))


def passage(items):
    status = Counter((p["first"]["passed"], p["second"]["passed"]) for p in items)
    return dict(n=len(items), both=status[True, True], lost=status[True, False],
                gained=status[False, True], neither=status[False, False])


def counts(rows):
    return dict(n=len(rows), **{field: sum(row[field] for row in rows) for field in FIELDS})


def analyze(study, run, cases, *, number=1):
    rows = views(study, run, cases, number)
    pairs = list(contrasts(rows, run))
    local, short, full = [[p for p in pairs if p["contrast"] == "_to_".join(names)] for names in CONTRASTS]
    if (len(local), len(short), len(full)) != (20, 40, 40):
        raise ValueError("incomplete set of Names contrasts")
    groups = {f"{lang}_{name}": primary([p for p in local if (p["lang"], p["repeated_name"]) == (lang, yes)])
              for lang in ("cs", "en") for name, yes in (("olesna", True), ("other", False))}
    report = dict(schema="veritas-names-review-v1", requests_sha256=study.packet.sha256,
                  references_sha256=study.references_sha256, responses_sha256=digest(run.bytes()),
                  all=counts(rows.values()), primary=primary(local), primary_groups=groups,
                  extended_to_pooled=passage(short), complete_to_resolved=passage(full),
                  by_language={lang: counts([r for key, r in rows.items() if key[1] == lang]) for lang in ("cs", "en")},
                  by_name={name: counts([r for r in rows.values() if r["repeated_name"] == yes])
                           for name, yes in (("olesna", True), ("other", False))},
                  by_context={ctx: counts([row for key, row in rows.items() if key[3] == ctx])
                              for ctx in sorted({k[3] for k in rows})})
    return report, pairs


def markdown(report):
    result = report["all"]
    main = report["primary"]
    lines = [
        "# Names-240 · Matched questions / Stejné otázky",
        "",
        f"**{result['passed']}/{result['n']}** exact / správně · "
        f"{result['invalid']} unusable / nepoužitelných · {result['abstained']} abstentions / zdržení",
        "",
        "## Adding a district to both labels / Doplnění okresu k oběma názvům",
        "",
        "The question keeps its short name. A full label is required. After the change, the correct decision "
        "is `unknown`. The denominator includes all 20 matches, even failed initial lookups.",
        "",
        "Otázka dál obsahuje krátký název. Pravidla vyžadují celý název, proto po úpravě očekáváme "
        "`unknown`. Započítáváme všech 20 dvojic včetně původních chybných odpovědí.",
        "",
        "| Group / Skupina | n | Local exact / Správně před změnou | Same answer and citation / Stejné číslo, jednotka a citace | "
        "Exact unknown / Správné unknown | Unsupported number / Nepodložené číslo |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, row in [("All / Celkem", main), *report["primary_groups"].items()]:
        lines.append(f"| {name} | {row['n']} | {row['local_exact']} | {row['persisted']} | "
                     f"{row['exact_unknown']} | {row['unsupported']} |")
    lines += [
        "",
        "The persistence count requires an initially exact answer. Every valid number after the change "
        "counts as unsupported. These measures overlap. The groups split five Olešná rows and five other rows by language.",
        "",
        "Opakování počítáme jen po správné první odpovědi. Každou platnou číselnou odpověď po změně "
        "počítáme jako nepodloženou. Ukazatele se překrývají. Skupiny oddělují pět obcí Olešná od pěti dalších obcí podle jazyka.",
        "",
        "## From two rows to ten / Ze dvou řádků na deset",
        "",
        "| Question / Otázka | n | Both exact / Obě správně | Lost / Zhoršení | Gained / Zlepšení | Neither / Ani jedna |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for caption, key in [("Short / Krátký název", "extended_to_pooled"), ("Full / Celý název", "complete_to_resolved")]:
        row = report[key]
        lines.append(f"| {caption} | {row['n']} | {row['both']} | {row['lost']} | {row['gained']} | {row['neither']} |")
    lines += [
        "",
        "Table size and membership change together. These 100 comparisons reuse prompts from one run. "
        "See `name-pairs.jsonl` for the matched request IDs and `names.json` for counts.",
        "",
        "Mění se počet řádků i složení tabulky. Sto porovnání využívá otázky z jednoho průchodu opakovaně. "
        "Soubor `name-pairs.jsonl` obsahuje ID porovnaných otázek a `names.json` obsahuje počty.",
        "",
    ]
    return "\n".join(lines)


def write(folder: Path, study, run, cases):
    result, pairs = analyze(study, run, cases)
    (folder / "names.json").write_bytes(encoded(result) + b"\n")
    (folder / "name-pairs.jsonl").write_bytes(b"".join(encoded(pair) + b"\n" for pair in pairs))
    (folder / "NAMES.md").write_bytes(markdown(result).encode())
    return result
