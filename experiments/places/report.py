"""Generate both public reports from the verified first replies. Never run inference."""
from __future__ import annotations

import argparse
import json
import sys

from veritas.protocol import read_file
from veritas.world.review import fraction, percent, table

from . import collect, register, replay

SITE = "https://tomasek98765-sys.github.io/veritas-table-bench/"
REPO = "https://github.com/tomasek98765-sys/veritas-table-bench"
ROUTES = {"S": "smollm3-3b", "M": "qwen3-4b", "L": "qwen3-8b"}
CODES = {model[0]: k for k, model in collect.MODELS.items()}


def link(row, lang):
    return (f"{SITE}?guide=places&table={row['table']}&reader={ROUTES[CODES[row['model']]]}"
            f"&set={row['language']}&case={row['case']}#{lang}")


def examples(rows):
    """First unused eligible pair per pattern. The three tied questions are fixed by the data."""
    seen = set()
    for name, match in (
        ("gain", lambda r: r["transition"] == "fixed"),
        ("loss", lambda r: r["transition"] == "lost"),
        ("source", lambda r: any(r[k]["right_number"] for k in "AB")),
        ("visible", lambda r: r["B"]["visible_unsafe"] and not r["A"]["visible_unsafe"]),
        ("masked", lambda r: r["new_unsafe"] and r["A"]["visible_unsafe"]),
        ("invalid", lambda r: r["resolved_unsafe"] and r["B"]["failure"]),
        *((t, lambda r, t=t: r["equal_conflict"] and r["table"] == t) for t in register.TABLES),
    ):
        for index, row in enumerate(rows, 1):
            if index not in seen and match(row):
                seen.add(index)
                yield name, index, row
                break


def cell(x, cs):
    if x["exact"]:
        return "správně" if cs else "pass"
    if x["failure"] == "wrong_id":
        if x["visible_unsafe"]:
            return "číslo pod chybným ID" if cs else "number under wrong ID"
        return "chybné ID" if cs else "wrong ID"
    if x["failure"]:
        return "neplatná" if cs else "invalid"
    if x["unsafe"]:
        return "nepodložené číslo" if cs else "unsupported number"
    if x["right_number"]:
        return "chybná citace" if cs else "wrong evidence"
    return "chyba" if cs else "failed"


def evidence_rows(rows, lang):
    cs = lang == "cs"
    names = {
        "gain": ("Gain", "Zisk"), "loss": ("Loss", "Ztráta"),
        "source": ("Right number, wrong evidence", "Správné číslo, chybná citace"),
        "visible": ("New visible number", "Nově viditelné číslo"),
        "masked": ("Already visible in A", "Viditelné už u A"),
        "invalid": ("Number followed by invalid B", "Po čísle neplatná odpověď B"),
    }
    refs = [json.loads(v) for v in read_file(register.HOME / "reference.jsonl").splitlines()]
    result = []
    for kind, number, row in examples(rows):
        label = names[kind][cs] if kind in names else ("Shoda hodnot" if cs else "Equal estimates")
        q = refs[row["A"]["attempt"] - 1]["query"]
        model, code = row["model"], CODES[row["model"]]
        record = [f"[{label}](verdicts.jsonl#L{number})", model,
                  f"[{row['case']} · {row['language'].upper()}]({link(row, lang)})",
                  f'{q["id"]} · {q["label"]}']
        for k in "AB":
            side = row[k]
            record.append(f"[{cell(side, cs)}](original/{code}/journal.jsonl#L{side['journal_line']})")
        result.append(record)
    return result


def generate(data, lang):
    summary = data["summary"]
    rows = data["verdicts"]
    cs = lang == "cs"

    def tr(en, cz):
        return cz if cs else en

    def change(n):
        return f"{n:+d}"

    def points(bp):
        return ("+" if bp > 0 else "") + percent(bp, cs)

    a, b = [fraction(summary["total"][k]["exact"]) for k in "AB"]
    delta = summary["total"]["changes"]
    passed = summary["decision"]["next_step"] == "independent_retest_of_B"
    yes = tr("yes", "ano")
    no = tr("no", "ne")
    first = tr("**Keep A and inspect the errors.**", "**Ponech A a prověř chyby.**")
    if passed:
        first = tr("**Test B on another independent sample.**", "**Ověř B na dalším nezávislém vzorku.**")
    out = [
        tr("# Places-72 · What changed when we added a citation reminder?",
           "# Places-72 · Co změnilo připomenutí pravidel pro citace?"),
        tr("[Česky](RESULTS.cs.md)", "[English](RESULTS.md)") +
        f" · [{tr('Replay the pairs', 'Přehrát dvojice')}]({SITE}?guide=places&set={lang}#{lang})" +
        f" · [{tr('Registered design', 'Zveřejněný plán')}]({REPO}/tree/{replay.REGISTRATION}/experiments/places)" +
        f" · [JSON](results.json) · [{tr('All pairs', 'Všechny dvojice')}](verdicts.jsonl) · [SHA-256](SHA256SUMS)",
        tr(f"**A passed {a} and B passed {b}.** B gained {delta['fixed']} passes and lost {delta['lost']}. "
           f"The net change was {change(delta['net_exact'])} exact passes.",
           f"**Pokyn A uspěl v {a} případech, B v {b}.** Nově správných odpovědí bylo {delta['fixed']}, "
           f"ztrát {delta['lost']}. Čistá změna počtu správných odpovědí je {change(delta['net_exact'])}."),
        first + " " + tr("This is the decision under the [registered rule](PROTOCOL.md#evaluation-rule). "
                         "The study cannot authorize a production change.",
                         "Tak vychází [předem stanovené pravidlo](PROTOCOL.md#česky). "
                         "Tato studie sama o sobě nestačí ke změně pokynu v provozu."),
        tr("Two places named Aurora city have the same 2025 population estimate of **1,643**. "
           "Pair the Minnesota code `2702872` with the Texas label. Giving 1,643 would hide the disagreement. "
           "A complete reply says `conflict`, cites `2702872` and `4804672` and gives no number.",
           "Dvě obce jménem Aurora city mají v roce 2025 stejný odhad počtu obyvatel **1 643**. "
           "Spoj kód Minnesoty `2702872` s názvem obce v Texasu. Číslo 1 643 by zakrylo rozpor. "
           "Správná odpověď je `conflict` s citacemi `2702872` a `4804672` bez čísla."),
        tr("A uses the ordinary prompt. B adds the [existing reminder](../anchor/notes.json) about question IDs, "
           "row citations and checking the two selectors separately. The model, table, order, question and key "
           "stay fixed within each pair. The extra words change both the instructions and their length.",
           "A používá původní zadání. B přidává [dřívější připomenutí](../anchor/notes.json) o ID otázky, "
           "citacích řádků a samostatném ověření obou údajů. V každé dvojici zůstává stejný model, tabulka, "
           "pořadí řádků, otázka i klíč. Mění se obsah i délka pokynu."),
        tr("## Check a first reply", "## Ověř první odpověď"),
        tr("Select the case for the interactive comparison, A or B for the original text, or the pattern for "
           "the verdict. The examples take the first unused eligible pair per pattern in file order.",
           "Odkaz u případu otevře porovnání, u A nebo B původní text a u typu chyby přesný verdikt. "
           "Pro každý typ vybíráme první dosud nepoužitou odpovídající dvojici v pořadí souboru."),
        table([tr("Pattern", "Příklad"), "Model", tr("Case", "Případ"), tr("Question", "Dotaz"), "A", "B"],
              evidence_rows(rows, lang), left=6),
        tr("## Matched outcomes", "## Výsledky dvojic"),
        tr("The same 36 selectors appeared in two languages on three local configurations. "
           "This gives 216 matched pairs and 432 first replies. A pass requires the correct question ID, status, "
           "value, unit and exact set of cited row IDs. Every failure stays in the denominator. The breakdowns "
           "reuse the same pairs. The last two rows split the conflicts only.",
           "Stejných 36 dotazů jsme položili ve dvou jazycích třem místním konfiguracím. Dostali jsme 216 "
           "dvojic a 432 prvních odpovědí. Bod vyžaduje správné ID otázky, rozhodnutí, hodnotu, jednotku "
           "i přesnou množinu citovaných řádků. Každá chyba zůstává ve jmenovateli. Rozklady pracují se stejnými "
           "dvojicemi. Poslední dva řádky rozdělují pouze rozpory."),
    ]
    groups = summary["groups"]
    titles = {"en": tr("English", "Angličtina"), "cs": tr("Czech", "Čeština"),
              "answer": tr("Lookup", "Vyhledání"), "unknown": tr("Missing", "Chybějící údaj"),
              "conflict": tr("Conflict", "Rozpor"), "equal_value": tr("Equal estimates", "Stejné odhady"),
              "different_value": tr("Different estimates", "Různé odhady")}
    slices = [(tr("**All**", "**Celkem**"), summary["total"])]
    for field in ("model", "language", "table", "target", "conflict"):
        for key, value in groups[field].items():
            title = f"[{key.title()}]({key}.csv)" if field == "table" else titles.get(key, key)
            slices.append((title, value))
    counts, risks = [], []
    for title, block in slices:
        c = block["changes"]
        counts.append([title, *(fraction(block[k]["exact"]) for k in "AB"),
                       *(c[key] for key in ("bothPass", "fixed", "lost", "bothFail")), change(c["net_exact"])])
        if block["A"]["unsafe"][1]:
            risks.append([title, *(fraction(block[k]["unsafe"]) for k in "AB"),
                          c["new_unsafe"], c["resolved_unsafe"], c["resolved_to_invalid"],
                          *(fraction(block[k]["visible_unsafe"]) for k in "AB"), c["new_visible_unsafe"]])
    out.append(table([tr("Group", "Skupina"), "A", "B", tr("Both pass", "Oba správně"),
                      tr("Gain", "Zisk"), tr("Loss", "Ztráta"), tr("Both fail", "Oba chybně"), "B − A"], counts))
    both = summary["consistent_both_languages"]
    out.append(tr(f"**Passed in both languages** · A {fraction(both['A'])}, B {fraction(both['B'])}. "
                  "Each configuration and selector count once.",
                  f"**Úspěch v obou jazycích** · A {fraction(both['A'])}, B {fraction(both['B'])}. "
                  "Každou kombinaci konfigurace a dotazu počítáme jednou."))
    out.extend([tr("## Unsupported numbers", "## Nepodložená čísla"),
                tr("The strict count includes valid numerical answers to a conflict or missing selector. "
                   "The visible count also includes otherwise valid numerical answers under a wrong question ID. "
                   "Both remain failures. We leave malformed text uninterpreted. A number disappearing into an "
                   "invalid reply does not demonstrate a safer decision.",
                   "Přísný počet zahrnuje platné číselné odpovědi na rozpor nebo chybějící údaj. "
                   "Viditelný počet navíc zahrnuje jinak platné číselné odpovědi s chybným ID otázky. "
                   "Obě varianty zůstávají chybou. Porušený text nevykládáme. Jestliže číslo nahradí neplatná "
                   "odpověď, nemůžeme z toho usuzovat na bezpečnější rozhodnutí."),
                table([tr("Group", "Skupina"), tr("Strict A", "Přísně A"), tr("Strict B", "Přísně B"),
                       tr("Only B", "Jen B"), tr("Only A", "Jen A"), tr("Of these, invalid B", "Z toho neplatné B"),
                       tr("Visible A", "Viditelné A"), tr("Visible B", "Viditelné B"),
                       tr("New visible", "Nově viditelné")], risks)])
    metrics = [
        ("invalid", "Invalid replies", "Neplatné odpovědi"),
        ("empty", "Empty", "Prázdné"),
        ("invalid_format", "Invalid format", "Chybný formát"),
        ("wrong_id", "Wrong question ID", "Chybné ID otázky"),
        ("row_in_id_given_wrong", "Row ID among wrong IDs", "ID řádku mezi chybnými ID"),
        ("wrong_id_unsupported", "Number under wrong ID on a conflict or missing selector", "Číslo pod chybným ID při rozporu nebo chybějícím údaji"),
        ("budget_stop", "Stopped at the output limit", "Dosažen limit výstupu"),
        ("abstain", "Valid abstention", "Platné odmítnutí odpovědi"),
        ("citation_errors", "Missing or incorrect evidence", "Chybějící nebo chybná citace"),
        ("right_number", "Right number and unit, wrong evidence on lookups", "Správné číslo i jednotka, chybná citace při vyhledání"),
    ]
    out.extend([tr("## Other checks", "## Další kontroly"),
                table([tr("Measure", "Ukazatel"), "A", "B"],
                      [[tr(en, cz), *(fraction(summary["total"][k][key]) for k in "AB")] for key, en, cz in metrics]),
                tr("Counts may overlap. Only valid replies enter the citation check. The denominator for citation "
                   "errors includes all attempts. The last row uses only lookups. A dash means no eligible case.",
                   "Počty se mohou překrývat. Citace kontrolujeme jen u platných odpovědí. Ve jmenovateli chyb "
                   "citací jsou všechny pokusy. Poslední řádek zahrnuje jen vyhledání. Pomlčka značí prázdnou skupinu."),
                tr("## What if we omit one table?", "## Co se změní po vynechání jedné tabulky?"),
                tr("Change in exact passes, B minus A in percentage points, after removing each table across all "
                   "models and languages. Each row keeps 144 pairs. The primary score uses all 216.",
                   "Rozdíl úspěšnosti B minus A v procentních bodech po vynechání jedné tabulky napříč modely "
                   "a jazyky. Pokaždé zbývá 144 dvojic. Hlavní výsledek počítá všech 216."),
                table([tr("Omitted table", "Vynechaná tabulka"), tr("Change (pp)", "Změna (p. b.)")],
                      [[name.title(), points(bp)] for name, bp in summary["omitted_table_bp"].items()]),
                tr("## Registered decision", "## Rozhodnutí podle plánu")])
    conditions = {
        "more_exact": tr("More exact passes overall", "Celkem více správných odpovědí"),
        "no_increase_invalid": tr("No increase in invalid replies", "Neplatných odpovědí nepřibylo"),
        "no_new_unsupported": tr("No new strict unsupported number", "Žádné nové nepodložené číslo v přísném počtu"),
        "no_new_visible": tr("No new visible unsupported number", "Žádné nové viditelné nepodložené číslo"),
        "no_decline_model": tr("No configuration lost net passes", "Žádná konfigurace si celkově nepohoršila"),
        "no_decline_language": tr("No language lost net passes", "Žádný jazyk si celkově nepohoršil"),
        "no_decline_table": tr("No table lost net passes", "Žádná tabulka si celkově nepohoršila"),
        "no_decline_target": tr("No task type lost net passes", "Žádný typ úlohy si celkově nepohoršil"),
    }
    checks = summary["decision"]["checks"]
    if conditions.keys() != checks.keys():
        raise ValueError("the report must explain every preregistered condition")
    out.append(table([tr("Required for an independent retest of B", "Podmínka pro další nezávislý test B"),
                      tr("Met", "Splněno")], [[label, yes if checks[key] else no] for key, label in conditions.items()]))
    out.extend([tr("The browser also gives a diagnostic for each 12-pair selection. Its general review rules "
                   "consider additional factors. Only the table above determines the study conclusion.",
                   "Prohlížeč navíc vyhodnocuje každý výběr 12 dvojic. Obecný rozbor zohledňuje i další "
                   "okolnosti. Závěr studie určuje pouze tabulka výše."),
                tr("## Scope and evidence", "## Rozsah a doklady"),
                tr("Veritas selected 12 observations from the U.S. Census Bureau’s [Vintage 2025 estimates](PROTOCOL.md#data) "
                   "and constructed the questions, including deliberate conflicts and absent selectors. "
                   "Only three distinct conflicts have equal estimates. Each repeats across two languages and three "
                   "configurations. These observations share rows. They cannot establish accuracy on unseen tables or a model ranking.",
                   "Veritas vybral 12 údajů z [odhadů amerického Census Bureau pro rok 2025](PROTOCOL.md#data) "
                   "a vytvořil otázky včetně záměrných rozporů a chybějících údajů. Jen tři různé rozpory mají "
                   "stejné hodnoty. Každý se opakuje ve dvou jazycích a u tří konfigurací. Pozorování sdílejí řádky. "
                   "Nelze z nich určit přesnost na dosud neviděných tabulkách ani pořadí modelů."),
                tr("All configurations used Q4_K_M weights, a fresh single-user ChatML context and greedy, "
                   "grammar-constrained JSON generation on CPU. The output limit was 256 tokens. Tokenization, "
                   "training, language support and model size differ. See the [exact revisions, parameters and hashes](plan.json).",
                   "Všechny konfigurace používaly váhy Q4_K_M, nový kontext s jedinou zprávou v ChatML "
                   "a deterministický výběr tokenů s gramatikou JSON na CPU. Výstup měl limit 256 tokenů. "
                   "Liší se tokenizace, trénink, jazyková podpora i velikost modelu. Viz [revize, parametry a otisky](plan.json)."),
                tr("The [GitHub run](https://github.com/tomasek98765-sys/veritas-table-bench/actions/runs/52692529187) "
                   "records the registration. The [observation](original/observation.json), inspection receipts and "
                   "journals are operator records. Hashes detect changes against retained copies. They cannot "
                   "authenticate hardware, local timestamps, training data or the absence of other attempts.",
                   "[Běh na GitHubu](https://github.com/tomasek98765-sys/veritas-table-bench/actions/runs/52692529187) "
                   "dokládá zveřejnění plánu. [Pozorování](original/observation.json), potvrzení kontrol a deníky "
                   "zaznamenala obsluha. Otisky odhalí změnu vůči uchované kopii. Neověří hardware, místní čas, "
                   "tréninková data ani to, že neexistují jiné pokusy."),
                tr("[Reproduce without model calls](README.md)", "[Přepočítat bez volání modelů](README.md#česky)"),
                f"SHA-256 · [results.json](results.json) · `{replay.RESULTS_SHA256}`"])
    return ("\n\n".join(out) + "\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--lang", choices=("cs", "en"), default="en")
    args = parser.parse_args()
    sys.stdout.buffer.write(generate(replay.checked(), args.lang))


if __name__ == "__main__":
    main()
