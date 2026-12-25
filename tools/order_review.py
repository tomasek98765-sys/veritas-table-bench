"""Paired name-first versus code-first results for filtered tables."""

from __future__ import annotations

from collections import Counter, defaultdict
from veritas.protocol import digest, encoded

from .filtered_review import readings, totals
from .filtered_tables import ORDERS, reordered

FILES = ("order.json", "order-pairs.jsonl", "ORDER.md")
LABELS = {
    "lookup": "Match / Shoda",
    "both_missing": "Both missing / Chybí obojí",
    "code_conflict": "Code points to target / Kód odkazuje na cíl",
    "code_missing": "Missing code / Chybí kód",
    "name_conflict": "Name points to target / Název odkazuje na cíl",
    "name_missing": "Missing name / Chybí název",
    "control": "Control / Kontrola",
}


def condition(f):
    if f["contrast"] == "control":
        return "control"
    if f["contrast"] == "both":
        return "both_missing" if f["second"] else "lookup"
    return f["contrast"] + ("_missing" if f["second"] else "_conflict")


def observations(study, factors, run, cases, number):
    pairs, identities = defaultdict(dict), {}
    for q, f, obs in readings(study, factors, run, cases, number):
        key = (f["group"], q["lang"], f["target"], f["contrast"], f["second"])
        identity = q["doc"], q["query"]["id"], q["query"]["label"]
        first = f["first"]
        if first not in ORDERS or first in pairs[key] or q["question"] != reordered(q, first):
            raise ValueError("unexpected word order")
        if identities.setdefault(key, identity) != identity:
            raise ValueError("word orders must use the same table and selectors")
        pairs[key][first] = obs
    result = []
    for (group, lang, target, contrast, second), pair in pairs.items():
        name = condition(dict(contrast=contrast, second=second))
        if set(pair) != set(ORDERS) or name not in LABELS:
            raise ValueError("missing order or unknown condition")
        result.append(dict(group=group, lang=lang, target=target, condition=name, second=second, **pair))
    return result


def compare(pairs):
    counts = Counter((p["name"]["passed"], p["code"]["passed"]) for p in pairs)
    return dict(name=totals([p["name"] for p in pairs]), code=totals([p["code"] for p in pairs]),
                both=counts[True, True], neither=counts[False, False],
                name_only=counts[True, False], code_only=counts[False, True],
                difference=counts[False, True] - counts[True, False])


def summarize(pairs):
    parts = {key: [item for item in pairs if item["condition"] == key] for key in LABELS}
    if not pairs or any(len(group) * len(parts) != len(pairs) for group in parts.values()):
        raise ValueError("unbalanced order conditions")
    return dict(combined=compare(pairs), by_condition={k: compare(v) for k, v in parts.items()})


def markdown(result):
    lines = ["# Word order / Pořadí slov", "",
             "Compare exact passes on the same table with the same selectors. The difference is code first",
             "minus name first. The last three columns show counts in name-first, code-first order.",
             "A conflict citing the same ID twice remains invalid. All attempts count.", "",
             "U téže tabulky porovnej přesné odpovědi se stejnou dvojicí údajů. Rozdíl počítá úspěchy",
             "s kódem na prvním místě minus úspěchy s názvem na prvním místě. V posledních třech sloupcích",
             "je první údaj pro název na začátku a druhý pro kód na začátku. Dvakrát stejná citace",
             "při rozporu je chyba. Hodnotí se všechny pokusy.", ""]
    for title, row in [("All / Celkem", result["all"]), *result["by_language"].items()]:
        lines += [f"## {title}", "",
                  "| Condition / Situace | Pairs / Dvojice | Name first / Název první | Code first / Kód první | Both / Obě | Name only / Jen název | Code only / Jen kód | Neither / Ani jedna | Δ | Unsupported / Bez opory | Invalid / Neplatné | Duplicate conflict / Dvojí citace |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for label, item in [("Total / Celkem", row["combined"]),
                            *((LABELS[k], row["by_condition"][k]) for k in LABELS)]:
            a, b = item["name"], item["code"]
            lines.append(f"| {label} | {a['total']} | {a['passed']} | {b['passed']} | {item['both']} | "
                         f"{item['name_only']} | {item['code_only']} | {item['neither']} | {item['difference']:+d} | "
                         f"{a['unsupported_number']} / {b['unsupported_number']} | {a['invalid']} / {b['invalid']} | "
                         f"{a['repeated_conflict']} / {b['repeated_conflict']} |")
        lines.append("")
    return "\n".join(lines).encode()


def write(folder, study, factors, run, cases, *, number=1):
    pairs = observations(study, factors, run, cases, number)
    data = b"".join(encoded(row) + b"\n" for row in pairs)
    report = dict(schema="veritas-order-v1", requests_sha256=study.packet.sha256,
                  responses_sha256=digest(run.bytes()), pairs_sha256=digest(data), all=summarize(pairs),
                  by_language={lang: summarize([p for p in pairs if p["lang"] == lang]) for lang in ("cs", "en")})
    for name, blob in zip(FILES, (encoded(report) + b"\n", data, markdown(report)), strict=True):
        with (folder / name).open("xb") as file:
            file.write(blob)
    return report
