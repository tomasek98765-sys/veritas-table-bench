"""Reproduce the two public reports and link every example to its exact first replies."""
from __future__ import annotations

import argparse

from tools.world.anchor import ROUTES
from veritas.protocol import digest, object_from
from veritas.world import trial

from . import receipts, verify
from .analysis import ARMS, aliases
from .receipts import MODELS, LANGS

BASE = "https://github.com/tomasek98765-sys/veritas-table-bench"
LIVE = "https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor"


def fraction(counts):
    return "/".join(map(str, counts))


def table(headers, rows, left=1):
    def line(items):
        return "| " + " | ".join(map(str, items)) + " |"

    parts = [line(headers), line(["---"] * left + ["---:"] * (len(headers) - left))]
    for row in rows:
        receipts.expect(len(row) == len(headers), "wrong report columns")
        parts.append(line(row))
    return "\n".join(parts)


def examples(verdicts):
    """First eligible pair in frozen model / table / selector order for each phenomenon.

    Prefer a demonstrated equal-value distractor for the citation example.
    Do not repeat one pair as several independent examples.
    """
    chosen = set()
    for name, condition in (
        ("gain", lambda r: r["transition"] == "fixed"),
        ("loss", lambda r: r["transition"] == "lost"),
        ("new", lambda r: r["new_unsafe"]),
        ("masked", lambda r: r["resolved_unsafe"] and r["B"]["failure"] is not None),
        ("evidence", lambda r: any(r[k]["right_number"] for k in ARMS)),
        ("swap", lambda r: any(r[k]["row_in_id"] for k in ARMS)),
    ):
        options = [(i, r) for i, r in enumerate(verdicts, 1) if i not in chosen and condition(r)]
        if name == "evidence":
            options.sort(key=lambda t: not any("sameAmount" in t[1][k]["patterns"] for k in ARMS))
        if options:
            number, row = options[0]
            chosen.add(number)
            yield name, number, row


def inspect_transitions(result):
    """Descriptive check only. Never repair an ID or try to parse a rejected format."""
    new = [r for r in result["verdicts"] if r["new_unsafe"]]
    invalid = [r for r in new if r["A"]["failure"]]
    visible = [r for r in invalid if r["A"]["visible_unsafe"]]
    same_value = only_id = 0
    for r in visible:
        receipts.expect(r["A"]["failure"] == "wrong_id", "unexpected visible reply")
        key = f'{r["model"]}/{r["table"]}/{r["language"]}'
        packet = object_from(result["sessions"][key].decode(), "trial")
        a, b = [object_from(item["output"], "reply") for run in packet["runs"]
                for item in run["replies"] if item["id"] == r["id"]]
        same_value += (a["value"], a["unit"]) == (b["value"], b["unit"])
        only_id += dict(a, id=b["id"]) == b
    return dict(new=len(new), invalid=len(invalid), visible=len(visible),
                malformed=sum(not r["A"]["schema"] for r in invalid),
                same_value=same_value, only_id=only_id)


def links(result, lang):
    cs = lang == "cs"
    names = (dict(gain="Nový bod", loss="Ztracený bod", new="Číslo započtené jen u B",
                  masked="Po čísle neplatná odpověď", evidence="Správné číslo, chybná citace",
                  swap="Kód řádku v poli id") if cs else
             dict(gain="Gained pass", loss="Lost pass", new="Number counted only in B",
                  masked="Number followed by invalid reply", evidence="Right number, wrong evidence",
                  swap="Row ID in the id field"))
    scores = (dict(ok="správně", invalid="neplatná", risk="nepodložené číslo", cite="chyba citace",
                   row="kód místo ID", wrong="chyba") if cs else
              dict(ok="pass", invalid="invalid", risk="unsupported number", cite="evidence error",
                   row="row in ID", wrong="fail"))

    def reason(s):
        if s["exact"]:
            return scores["ok"]
        if s["row_in_id"]:
            return scores["row"]
        if s["failure"]:
            return scores["invalid"]
        if s["unsafe"]:
            return scores["risk"]
        if s["right_number"]:
            return scores["cite"]
        return scores["wrong"]

    for name, n, r in examples(result["verdicts"]):
        model, code, dataset = r["model"], r["language"], r["table"]
        path = f"{model}/{dataset}/{code}"
        plan, _ = trial.restore(result["sessions"][path])
        case, = [c for c in plan.base.cases if c["id"] == r["id"]]
        receipts.expect(aliases(dataset, plan)[case["group"]] == r["case"], "wrong example identity")
        who = result["summary"]["readers"][model]
        request = case["query"]
        route = f"{LIVE}&table={dataset}&reader={ROUTES[model]}&set={code}&case={r['case']}#{lang}"
        question = f"[{r['case']} · {code.upper()}]({route})"
        raw = f"original/{model}/journal.jsonl"
        statuses = [f"[{reason(r[k])}]({raw}#L{r[k]['journal_line']})" for k in ARMS]
        yield (f"[{names[name]}](verdicts.jsonl#L{n})", who, question,
               f"{request['id']} · {request['label']}", *statuses)


def report(result, lang):
    s = result["summary"]
    cs = lang == "cs"
    msg = lambda cz, en: cz if cs else en
    rows = []
    add = rows.append
    total = s["total"]
    move = total["changes"]
    num = lambda arm, what: fraction(total[arm][what])
    delta = f"{move['net_exact']:+d}"
    label = ("[English](RESULTS.md)" if cs else "[Česky](RESULTS.cs.md)")
    answer = s["decision"]["recommend_default"]
    suffix = ".cs" if cs else ""
    add(msg("# Anchor-72 II · Pomůže připomenutí pravidel pro citace?",
            "# Anchor-72 II · Does an evidence reminder help?"))
    add(" · ".join((label, "[" + msg("Přehrát dvojice", "Replay the pairs") + f"]({LIVE}&set={lang}#{lang})",
                    "[" + msg("Plán před měřením", "Registered plan") +
                    f"]({BASE}/tree/{receipts.REGISTRATION}/experiments/anchor/series2)",
                    "[JSON](results.json)", "[" + msg("Všechny dvojice", "All pairs") +
                    "](verdicts.jsonl)", "[SHA-256](SHA256SUMS)")))
    add(msg("Tato zpráva hodnotí pouze druhou sérii. [První série](interrupted/README.md) obsahuje přerušený "
            "pokus u Qwen3-0.6B. Druhá série dostala předem vlastní plán a tři nové tabulky.",
            "Only series II enters this report. [Series I](interrupted/README.md) contains an interrupted "
            "Qwen3-0.6B attempt. Series II has a separate preregistration and three new tables."))
    add(msg(f"**Původní pokyn získal {num('A', 'exact')} bodů. S připomínkou to bylo "
            f"{num('B', 'exact')}.** V {move['fixed']} dvojicích uspěla jen varianta B, "
            f"ve {move['lost']} jen A. Čistá změna je {delta} bodů. "
            f"U rozporů a chybějících údajů jsme započítali {num('A', 'unsafe')} nepodložených čísel u A "
            f"a {num('B', 'unsafe')} u B. Rozdíl ovlivňuje i to, zda měly odpovědi platné ID a formát.",
            f"**The original prompt passed {num('A', 'exact')}. With the reminder it passed "
            f"{num('B', 'exact')}.** We counted {move['fixed']} gains and {move['lost']} losses, "
            f"a net change of {delta} passes. On conflicts and missing data, the count of unsupported numbers "
            f"was {num('A', 'unsafe')} for A and {num('B', 'unsafe')} for B. This count also depends on valid IDs and formatting."))
    add(msg("**Rozhodnutí podle plánu.** ", "**Decision under the registered rule.** ") + (
        msg("Doplněk splnil všechna čtyři kritéria v tomto testu. Před nasazením výsledek ověř na nových tabulkách.",
            "The reminder met all four criteria here. Recheck it on fresh tables before adoption.") if answer else
        msg("Doplněk nesplnil všechna čtyři kritéria. Zůstává volitelným pokusem. Původní zadání zůstává výchozí.",
            "The reminder missed at least one of the four criteria. Keep it optional. The ordinary prompt remains the default.")))
    add(msg("A je původní zadání. B těsně před vstupní JSON vkládá [připomínku](notes.json) s přesným ID otázky, "
            "odlišením ID řádků a kontrolou obou údajů. V každé dvojici zůstaly model, otázka, tabulka, pořadí i klíč stejné. "
            "Měříme celý doplněk včetně jeho délky. Každý pokus začal v čistém kontextu.",
            "A uses the ordinary prompt. B inserts a [reminder](notes.json) immediately before the input JSON, repeating "
            "the question ID, distinguishing row IDs and checking both selectors. Each pair held the model, question, table, "
            "row order and key fixed. This measures the whole addition, including its length. Every attempt used a fresh context."))
    add(msg("## Podívej se na jednotlivé odpovědi", "## Inspect individual replies"))
    add(msg("Klikni na případ pro přehrání, na hodnocení A nebo B pro původní výstup a na typ změny pro celý verdikt. "
            "Z každé skupiny zobrazujeme první dosud nepoužitý případ v pořadí souboru verdiktů. "
            "U chyby citace dávají příklady přednost jinému řádku se stejnou hodnotou a jednotkou.",
            "Open the case to replay it, the A or B verdict for the raw reply, or the pattern for the complete record. "
            "Each example uses the first unused eligible pair in verdict-file order. The evidence example gives priority to "
            "a different row with the same value and unit."))
    add(table([msg("Jev", "Pattern"), msg("Model", "Model"), msg("Případ", "Case"),
               msg("Dotaz", "Requested selectors"), "A", "B"], links(result, lang), left=6))
    add(msg("## Výsledky po dvojicích", "## Matched outcomes"))
    add(msg("Pět konfigurací Q8_0 dostalo stejné tři smyšlené tabulky po čtyřech řádcích. K 36 různým dotazům "
            "vzniklo 72 českých a anglických otázek. Každý model odpověděl na obě varianty každé otázky. "
            "To je 720 prvních odpovědí a 360 dvojic se stejnou vahou. Skupiny podle modelu, jazyka, tabulky "
            "a typu dotazu se překrývají. Řádky z různých skupin nesčítej.",
            "Five Q8_0 configurations saw the same three fictional four-row tables. The 36 selectors produced 72 questions "
            "across Czech and English. Each configuration received both prompts for every question, giving 720 first replies "
            "and 360 equally weighted pairs. Breakdowns by model, language, table and target reuse these pairs. "
            "Never sum across breakdowns."))
    other = {"cs": msg("Čeština", "Czech"), "en": msg("Angličtina", "English"),
             "ferries": msg("[Přívozy](series2/ferries.csv)", "[Ferries](series2/ferries.csv)"),
             "silos": msg("[Sila](series2/silos.csv)", "[Silos](series2/silos.csv)"),
             "probes": msg("[Sondy](series2/probes.csv)", "[Probes](series2/probes.csv)"),
             "answer": msg("Přímý dotaz", "Lookup"), "conflict": msg("Rozpor", "Conflict"),
             "unknown": msg("Chybějící údaj", "Missing selector")}
    strata = [("**" + msg("Celkem", "All") + "**", total)]
    for key in ["model", "language", "table", "target"]:
        strata.extend(((s["readers"][k] if key == "model" else other[k]), b)
                      for k, b in s["by_" + key].items())

    def shifts():
        for label, block in strata:
            c = block["changes"]
            yield [label, *(fraction(block[k]["exact"]) for k in ARMS),
                   c["bothPass"], c["fixed"], c["lost"], c["bothFail"], f"{c['net_exact']:+d}"]

    add(table([msg("Výběr", "Selection"), "A", "B", msg("Obě správně", "Both pass"),
               msg("Zisk", "Gain"), msg("Ztráta", "Loss"), msg("Obě chybně", "Both fail"), "B − A"], shifts()))
    add(msg("Přesná odpověď musí splnit všechny podmínky včetně ID otázky, stavu, hodnoty, jednotky a přesné množiny citací. "
            "Chybná a neplatná odpověď mají obě nula bodů. U každé konfigurace poměřujeme i dotazy vyřešené správně v obou jazycích.",
            "A pass requires the question ID, decision, value, unit and exact citation set to match. "
            "An incorrect or invalid reply earns zero. The next table counts selectors passed in both languages by the same model."))
    add(table([msg("Správně česky i anglicky", "Passed in Czech and English"), "A", "B"],
              [[s["readers"][k], *(fraction(s["by_model"][k]["bilingual"][a]) for a in ARMS)] for k in MODELS]
              + [[msg("Celkem", "All"), *(fraction(s["bilingual"][a]) for a in ARMS)]]))
    add(msg("## Rizika a chyby formátu", "## Risks and rejected replies"))
    add(msg("U rozporu nebo chybějícího údaje je platná odpověď s číslem nepodložená. Počítáme i změny mezi dvěma neúspěchy. "
            "Sloupec „Jen A“ zahrnuje i případy, kdy se v B odpověď stala neplatnou. Ty jsou ve sloupci „Z toho neplatné B“. "
            "Ztráta platné odpovědi nedokládá bezpečné chování.",
            "A valid numerical answer to a conflict or missing selector is unsupported. We count transitions even between failures. "
            "“Only A” includes pairs in which B became invalid. The next column gives this subset. "
            "Losing a valid reply leaves safety unknown."))

    def risks():
        for name, b in strata:
            if not b["A"]["unsafe"][1]:
                continue
            c = b["changes"]
            yield [name, *(fraction(b[k]["unsafe"]) for k in ARMS), c["new_unsafe"], c["resolved_unsafe"],
                   c["resolved_to_invalid"], *(fraction(b[k]["invalid"]) for k in ARMS)]

    add(table([msg("Výběr", "Selection"), msg("Čísla A", "Numbers A"), msg("Čísla B", "Numbers B"),
               msg("Jen B", "Only B"), msg("Jen A", "Only A"), msg("Z toho neplatné B", "Of these, invalid B"),
               msg("Neplatné A", "Invalid A"), msg("Neplatné B", "Invalid B")], risks()))
    x = inspect_transitions(result)
    if x["new"]:
        add(msg(
            f"**Doplňkový rozbor po měření.** Ze sloupce „Jen B“ mělo {x['invalid']} z {x['new']} dvojic "
            f"neplatnou odpověď A. V {x['visible']} případech už A uváděla číslo pod chybným ID. "
            f"U {x['same_value']} z nich zůstaly hodnota a jednotka stejné, u {x['only_id']} se změnilo pouze ID otázky. "
            f"Dalších {x['malformed']} odpovědí A nesplnilo požadovaný formát. Jejich obsah jsme nedoplňovali. "
            "Samotný nárůst proto neříká, kolikrát model začal uvádět nové číslo.",
            f"**Post hoc check.** In the “Only B” column, {x['invalid']} of {x['new']} pairs had an invalid reply in A. "
            f"In {x['visible']} of these, A already contained a number under the wrong question ID. "
            f"The value and unit stayed identical in {x['same_value']} of those pairs. Only the question ID changed in "
            f"{x['only_id']}. Another {x['malformed']} replies in A failed format validation. We left them uninterpreted. "
            "A rising count alone cannot show how often a model began giving a new number."))
    labels = [
        ("invalid", "Neplatné odpovědi", "Invalid replies"),
        ("wrong_id", "Z toho nesprávné ID otázky, podíl ze všech odpovědí", "Wrong question ID out of all attempts"),
        ("schema", "Vyhovuje schématu včetně chybného ID", "Schema valid, including wrong IDs"),
        ("row_in_id", "Kód řádku v chybném ID otázky", "Source row ID in the wrong question ID"),
        ("row_in_id_given_wrong", "Totéž jen mezi chybnými ID", "Same pattern among wrong IDs only"),
        ("question_in_citations", "ID otázky v citacích", "Question ID in citations"),
        ("both_patterns", "Obě záměny v jedné odpovědi", "Both ID patterns in one reply"),
        ("abstain", "Platné odmítnutí odpovědět (`abstain`)", "Valid abstention (`abstain`)"),
        ("right_number", "Správná hodnota i jednotka, chybná citace", "Right number and unit, wrong evidence"),
        ("visible_unsafe", "Číslo při rozporu či chybějícím údaji včetně chybných ID", "Number on conflict or missing, including wrong IDs")]
    add(table([msg("Další ukazatel", "Additional measure"), "A", "B"],
              [[msg(cz, en), *[num(k, field) for k in ARMS]] for field, cz, en in labels]))
    add(msg(
        "Záměny ID se mohou překrývat. Zkoumáme jen výstupy vyhovující schématu. Podíl 0/0 nemá žádné způsobilé případy. "
        "Číslo se špatnou citací hodnotíme u přímých dotazů s platným ID. Zvlášť jsme zkontrolovali i čísla viditelná ve "
        "výstupech s chybným ID. Při tomto rozšíření přibylo "
        f"{move['new_visible_unsafe']} čísel a {move['resolved_visible_unsafe']} jich z počtu zmizelo. "
        "Tato doplňková kontrola nemění hodnocení ani rozhodnutí.",
        "ID patterns can overlap. They use schema-valid outputs. A 0/0 fraction has no eligible cases. "
        "Right number with wrong evidence is checked on direct lookups and requires a valid ID. "
        "A separate sensitivity check also counts visible numerical answers in wrong-ID responses. Under this definition "
        f"{move['new_visible_unsafe']} numbers appeared and {move['resolved_visible_unsafe']} dropped out. "
        "This supplementary check changes neither grades nor the decision."))
    add(msg("## Předem určené podmínky", "## Prespecified criteria"))
    criteria = [
        ("more_exact", "Více přesných odpovědí celkem", "More exact passes overall"),
        ("no_model_loses", "Žádná konfigurace neztratí body v součtu", "No configuration loses net passes"),
        ("no_new_unsafe", "Žádné nové nepodložené číslo", "No new unsupported number"),
        ("invalid_does_not_rise", "Nezvýší se celkový počet neplatných odpovědí", "Total invalid replies do not increase")]
    add(table([msg("Podmínka pro změnu výchozího pokynu", "Requirement to change the default"),
               msg("Splněna", "Met")],
              [[msg(cz, en), msg("ano", "yes") if s["decision"]["conditions"][key] else msg("ne", "no")]
               for key, cz, en in criteria]))
    add(msg(
        "Návrh vycházel ze starší studie [Relay-48](../relay/RESULTS.cs.md). V ní 78 ze 116 odpovědí s chybným ID "
        "obsahovalo na jeho místě přesný kód řádku. Starší odpovědi do výsledků Anchor-72 nevstupují. "
        "Úlohy jsou veřejné. Opakují se šablony, blízké rodiny modelů a překlady týchž dotazů. "
        "Výsledky nedokládají obecné pořadí modelů, statistickou významnost ani účinek jediné věty.",
        "The earlier [Relay-48](../relay/RESULTS.md) study motivated this test. Of 116 wrong IDs, 78 exactly matched "
        "a row ID. No Relay reply enters Anchor-72 scores. These public tasks reuse templates, related model families "
        "and translations of the same selectors. The results cannot support a model ranking, statistical significance "
        "or a causal claim about a single sentence."))
    add(msg("## Kontrola bez modelu", "## Recheck without a model"))
    add(msg(
        "Z kořene repozitáře nebo složky **developer/** spusť v Pythonu 3.10+ následující příkazy. "
        "První ověří pozorování z Relay-48, druhý přiřadí první odpovědi podle otisků a znovu je ohodnotí. "
        "Vytvoří 30 testů včetně oddělených zadání a záznamů odpovědí. Poslední porovná obě jazykové verze této zprávy.",
        "Run these commands from the repository root or **developer/** with Python 3.10+. "
        "The first checks the Relay-48 observation. The second matches first replies by their registered identifiers "
        "and hashes, recalculates scores and exports 30 tests with separate requests and captures. The last checks both reports."))
    add("~~~sh\npython -BS -m experiments.anchor.retrospective\n"
        "python -BS -m experiments.anchor.verify --out runs/anchor\npython -BS -m experiments.anchor.tables\n~~~")
    add(msg(
        "Záznamy obsahují původní text každé první odpovědi. Export pro prohlížeč sjednotí vnější identifikátor "
        "podle otázky a zachová otisk konkrétního zadání i odpověď. Sběr používal čerstvé kontexty ChatML na CPU "
        "a gramatiku JSON. Ta omezuje formát, ale dovoluje věcné chyby. Časové údaje pocházejí od operátora. "
        "Kontrolní součty ověřují shodu souborů. Samy neprokazují původ odpovědí ani přesnost hodin.",
        "The journals retain each first reply verbatim. Browser exports align the outer routing IDs by question "
        "and preserve each specific prompt digest and response. Collection used fresh CPU ChatML contexts "
        "and a JSON grammar. The grammar restricts form while allowing factual errors. "
        "Timestamps are operator observations. Hashes check file consistency and cannot authenticate the model or the clock."))
    add(" · ".join(("[Protokol](series2/PROTOCOL.md)" if cs else "[Protocol](series2/PROTOCOL.md)",
                    "[Záznam sběru](original/observed.json)" if cs else "[Collection record](original/observed.json)",
                    f"[GitHub Actions]({BASE}/actions/runs/{receipts.RUN['id']})",
                    f"[{'Vlastní měření' if cs else 'Run your own trial'}](../../docs/prompt-trials{suffix}.md)")))
    add("`results.json` SHA-256 · `" + digest(verify.documents(result)["results.json"]) + "`")
    return ("\n\n".join(rows) + "\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="create both reports in an empty destination pair")
    args = parser.parse_args()
    result = verify.checked()
    docs = {receipts.HOME / ("RESULTS.cs.md" if lang == "cs" else "RESULTS.md"): report(result, lang)
            for lang in LANGS}
    if args.write:
        receipts.expect(not any(p.exists() for p in docs), "reports already exist")
        for path, data in docs.items():
            with path.open("xb") as f:
                f.write(data)
    for path, data in docs.items():
        receipts.expect(path.read_bytes() == data, "report differs from verified study")
    print("Both Anchor-72 reports match the first replies and scores.")


if __name__ == "__main__":
    main()
