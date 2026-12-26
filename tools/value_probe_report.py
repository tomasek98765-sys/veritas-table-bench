"""Reconcile four matched views with the exact scorer, keeping unavailable controls explicit."""

from __future__ import annotations

from collections import Counter

from veritas.data import read_jsonl
from veritas.languages import _differences
from veritas.protocol import digest, encoded, unpack
from veritas.scoring import _decimal
from veritas.submission import parse_reply
from .value_cases import ARMS, STATES, validate

FLAGS = ("lost", "gained", "follows_excluded", "unstable", "unavailable", "comparable", "pass_all",
         "fail_all", "unknown_or_conflict_number", "within_shared_change", "within_distinct_change")
INTERPRETATION = {
    "lost": "Both shared controls passed and both distinct controls failed, including invalid attempts.",
    "follows_excluded": "Loss with four valid numeric replies, exact target citations and output following the excluded cell.",
    "unstable": "At least one valid repeat pair disagrees on decision, quantity, unit or cited IDs.",
    "unavailable": "At least one invalid or missing attempt. Never infer stability for an unusable repeat.",
}


def _change(first, second):
    if first is None or second is None:
        return None
    return bool(_differences(first, second))


def describe(pair, marks, responses, prompts):
    keys = [pair["ids"][arm] for arm in ARMS]
    correct = [marks[key]["passed"] for key in keys]
    replies = [responses[key] for key in keys]
    same, different = _change(*replies[:2]), _change(*replies[2:])
    comparable = None not in replies
    lost = correct == [True, True, False, False]
    follows = lost and comparable and pair["expected"] == "answer"
    if follows:
        for key, reply in zip(keys, replies, strict=True):
            rows = prompts[key][1]
            other, = [r for r in rows if r["id"] == pair["other"]]
            if (reply["status"] != "answer" or reply["citations"] != [pair["target"]]
                    or reply["unit"].strip() != other["unit"] or _decimal(reply["value"]) != _decimal(other["value"])):
                follows = False
                break
    return dict(group=pair["group"], lang=pair["lang"], expected=pair["expected"], ids=pair["ids"],
                passed=dict(zip(ARMS, correct, strict=True)),
                failure={arm: marks[key]["failure"] for arm, key in zip(ARMS, keys, strict=True)},
                lost=lost, gained=correct == [False, False, True, True], follows_excluded=follows,
                unstable=same is True or different is True, unavailable=not comparable, comparable=comparable,
                pass_all=all(correct), fail_all=not any(correct),
                unknown_or_conflict_number=any(marks[key]["unsupported_number"] for key in keys),
                within_shared_change=same, within_distinct_change=different)


def counts(records):
    flags = {key: sum(r[key] is True for r in records) for key in FLAGS}
    verdicts = Counter("".join("1" if row["passed"][arm] else "0" for arm in ARMS) for row in records)
    changed = ("within_shared_change", "within_distinct_change")
    denominators = {key + "_available": sum(r[key] is not None for r in records) for key in changed}
    return dict(groups=len(records), **flags, **denominators,
                patterns={f"{i:04b}": verdicts[f"{i:04b}"] for i in range(16)})


def review(study, pairs, run, primary, cases, number):
    validate(study, pairs)
    prompts = {r["id"]: unpack(r) for r in study.packet.records}
    rows = [r for r in cases if r["run"] == number]
    marks = {r["request"]: r for r in rows}
    if (len(rows) != len(marks) or marks.keys() != prompts.keys() or marks.keys() != run.responses.keys()
            or primary["manifest"] != run.manifest(run.bytes()) or run.requests_sha256 != study.packet.sha256):
        raise ValueError("the primary report and responses must cover the exact packet")
    replies = {}
    suite = study.collection["custom"]
    for q, gold in zip(suite.questions, suite.gold, strict=True):
        uid = study.ids["custom", q["id"]]
        reply, failure = parse_reply(run.responses[uid])
        mark = marks[uid]
        passed = reply is not None and not _differences(reply, gold)
        unsupported = bool(reply and reply["status"] == "answer" and gold["status"] != "answer")
        if (mark["failure"] != failure or mark["passed"] != passed or mark["lang"] != q["lang"]
                or mark["case"] != q["id"] or mark["suite"] != "custom" or mark["unsupported_number"] != unsupported):
            raise ValueError("control verdict differs from the original scorer")
        replies[uid] = reply
    if sum(r["passed"] for r in rows) != primary["counts"]["passed"] or primary["counts"]["total"] != len(rows):
        raise ValueError("primary totals differ")
    detail = [describe(pair, marks, replies, prompts) for pair in pairs]
    groups = {key: counts([r for r in detail if r["expected"] == key]) for key in STATES}
    by_lang = {lang: {key: counts([r for r in detail if r["expected"] == key and r["lang"] == lang])
                      for key in STATES} for lang in ("cs", "en")}
    first = next((r["ids"] for r in detail if r["follows_excluded"]), None)
    blob = b"".join(encoded(row) + b"\n" for row in detail)
    summary = dict(reader=number, responses_sha256=digest(run.bytes()), groups_sha256=digest(blob),
                   strict_passed=primary["counts"]["passed"], questions=len(rows), all=counts(detail),
                   by_status=groups, by_language=by_lang, first_match=first)
    return summary, blob


def guidance(summary, practice):
    text = ["# Excluded values · Vynechané hodnoty", ""]
    if practice:
        text += ["**Scripted rule demonstration · Ukázka se záměrnou chybou v pravidle.**",
                 "This exercise contains no model measurements. Ukázka neobsahuje měření modelů.", ""]
    text += ["[Inspect the original responses / Prohlédnout odpovědi](standard/review.html) · "
             "[CS/EN](standard/LANGUAGES.md) · [JSON](value-check.json)", "",
             "All tables are simulations. Each comparison uses four separate prompts. In the first two, the excluded "
             "row has the same numeric value as the target. In the other two, its number differs. The reference stays "
             "fixed. Document and request IDs vary. Repeat instability can also come from sampling.", "",
             "Všechny tabulky jsou simulace. Každé porovnání má čtyři samostatné otázky. V prvních dvou má vynechaný "
             "řádek stejnou číselnou hodnotu jako hledaný řádek, v dalších dvou jinou. Klíč zůstává stejný. "
             "ID dokumentů i požadavků se mění. Rozdíly uvnitř dvojice může způsobit také vzorkování.", "",
             "| Reader / Systém | Exact / Přesně | Lookups / Dotazy | Loss / Ztráta | Gain / Zisk | Follows / Sleduje | Unstable / Kolísá | Incomplete / Neúplné |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for reader in summary["readers"]:
        a = reader["by_status"]["answer"]
        n = reader["reader"]
        text.append(f"| [{n}](reader-{n}.jsonl) | {reader['strict_passed']}/{reader['questions']} | {a['groups']} "
                    f"| {a['lost']} | {a['gained']} | {a['follows_excluded']} | {a['unstable']} | {a['unavailable']} |")
    text += ["", "Exact uses all requests. The remaining columns count four-way numeric lookups. A loss means two "
             "passes followed by two failures. A gain is the reverse. ‘Follows’ is a subset of losses with four valid "
             "numeric responses, the right unit and the right citation every time, and numbers that track the excluded row. "
             "This is observed behavior. It cannot establish the model’s internal reasoning.", "",
             "Přesné skóre zahrnuje všechny požadavky. Další sloupce počítají čtveřice číselných dotazů. "
             "Ztráta znamená dva úspěchy a dvě chyby, zisk opačný výsledek. Sloupec Sleduje počítá pouze ztráty "
             "se čtyřmi platnými číselnými odpověďmi, správnou citací i jednotkou a číslem z vynechaného řádku. "
             "Zachycuje chování výstupu. Nelze z něj zjistit vnitřní postup modelu.", "",
             "Unstable means that comparable replies for an unchanged table disagree. Incomplete includes any missing or "
             "invalid attempt. These flags can overlap. Invalid replies fail the strict check. See the JSON for all "
             "16 pass patterns and separate conflict and missing-label counts.", "",
             "Kolísání znamená rozdílné platné odpovědi u stejné tabulky. Neúplná čtveřice má aspoň jednu chybějící "
             "nebo neplatnou odpověď. Příznaky se mohou překrývat. Neplatná odpověď neprojde. JSON obsahuje všech "
             "16 kombinací výsledků i samostatné počty pro rozpory a chybějící názvy.", ""]
    for entry in summary["readers"]:
        if entry["first_match"]:
            text += [f"### Reader / Systém {entry['reader']}", "",
                     "First matching lookup IDs in source order · ID první shody podle pořadí ve zdroji", ""]
            for arm in ARMS:
                text.append(f"- {arm} · `{entry['first_match'][arm]}`")
            text.append("")
    return "\n".join(text).encode()


def write(folder, study, pairs, runs, report, plan_pin, *, practice=False):
    data = dict(schema="veritas-value-check-v1", simulated=True, practice=practice, request_order=list(ARMS),
                plan_sha256=plan_pin, requests_sha256=study.packet.sha256, definitions=INTERPRETATION, readers=[])
    cases = read_jsonl(folder / "standard/cases.jsonl")
    if len(cases) != len(study.packet.records) * len(runs) or len(report["runs"]) != len(runs):
        raise ValueError("incomplete primary results")
    for pos, run in enumerate(runs, 1):
        row, lines = review(study, pairs, run, report["runs"][pos - 1], cases, pos)
        data["readers"].append(row)
        (folder / f"reader-{pos}.jsonl").write_bytes(lines)
    (folder / "value-check.json").write_bytes(encoded(data) + b"\n")
    (folder / "VALUES.md").write_bytes(guidance(data, practice))
    return data
