"""Deterministic tables for the English and Czech reports, from counts only."""
from __future__ import annotations

from .analysis import PAIRS
from .receipts import LANGS, LETTERS, expect


def ratio(pair):
    return f"{pair[0]}/{pair[1]}"


def table(head, rows):
    def row(items):
        return "| " + " | ".join(map(str, items)) + " |"

    lines = [row(head), row(["---"] + ["---:"] * (len(head) - 1))]
    for values in rows:
        expect(len(values) == len(head), "table width")
        lines.append(row(values))
    return "\n".join(lines)


def render(result, language):
    expect(language in LANGS, "unsupported report language")
    cs = language == "cs"
    exact, evidence, coverage, flips, matched, targets = [], [], [], [], [], []

    def changes(axis):
        return f"−{axis['losses']} / +{axis['gains']}"

    def different(axis):
        return ratio((axis["changed"], axis["comparable"])) if axis["comparable"] else "—"

    for k in LETTERS:
        blocks = [result[code]["models"][k] for code in (*LANGS, "combined")]
        exact.append([f"**{k}** · " + result["readers"][k],
                      *(ratio(m["scores"]["exact"]) for m in blocks),
                      ratio(blocks[2]["scores"]["invalid"])])
        for code, measured in zip(LANGS, blocks[:2], strict=True):
            scores = measured["scores"]
            group = f"**{k}** · {code.upper()}"
            evidence.append([group, *(ratio(scores[name]) for name in
                             ("decisions", "grounded", "unsafe", "citationsOff", "rightNumber", "invalid"))])
            parts = measured["by_target"]
            targets.append([group, *(ratio((parts[k][metric], parts[k]["total"])) for k, metric in
                            (("answer", "exact"), ("conflict", "exact"), ("unknown", "exact"),
                             ("conflict", "unsafe"), ("unknown", "unsafe")))])
            s = measured["stability"]
            coverage.append([group, s["all_passed"], s["mixed"], s["none_passed"]])
            order, wording = s["order"], s["wording"]
            expect(order["total"] == wording["total"] == 24 and s["groups"] == 12, "wrong stability denominator")
            flips.append([group, changes(order), changes(wording), different(order), different(wording)])
    for first, second in PAIRS:
        for code in (*LANGS, "combined"):
            label = code.upper() if code in LANGS else "CS + EN"
            counts = result[code]["pairs"][first + second]
            matched.append([f"{first}–{second} · {label}",
                            *(counts[k] for k in ("both", "only_first", "only_second", "neither"))])

    sections = [
        "<!-- relay:begin -->",
        "## Úplně správné odpovědi" if cs else "## Exact answers",
        ("Neplatné odpovědi zůstávají ve jmenovateli. Poslední sloupec je součástí 96 pokusů."
         if cs else "Invalid replies count as failures. The final column is a subset of the 96 attempts."),
        table(["Model", "CS", "EN", "Celkem" if cs else "Total", "Neplatné" if cs else "Invalid"], exact),
        "## Rozhodnutí a citace" if cs else "## Decisions and evidence",
        ("Správné rozhodnutí znamená správný stav. Sloupec **S citacemi** navíc vyžaduje přesnou sadu řádků "
         "u odpovědí a rozporů. Hodnotu a jednotku ověřuje až úplná správnost. **Bez opory** počítá číselné "
         "odpovědi při rozporu nebo chybějících údajích. **Jen citace** znamená správnou hodnotu i jednotku "
         "s chybějícím či nesprávným důkazem. Sloupce se překrývají. Méně odpovědí bez opory může také "
         "znamenat více neplatných výstupů."
         if cs else "A correct decision matches the required status. **With evidence** also requires the exact "
         "row set on lookups and conflicts. The exact score also checks values and units. **Unsupported** "
         "counts numeric answers on conflicts and missing selectors. **Evidence only** counts correct values "
         "and units with faulty or missing citations. Columns overlap. Fewer unsupported answers can also "
         "reflect more invalid replies."),
        table((["Model", "Rozhodnutí", "S citacemi", "Bez opory", "Chybné citace", "Jen citace", "Neplatné"]
               if cs else ["Model", "Decision", "With evidence", "Unsupported", "Citation errors",
                           "Evidence only", "Invalid"]), evidence),
        ("<details>\n<summary>Doplňkový rozpad podle typu otázky</summary>"
         if cs else "<details>\n<summary>Supplementary breakdown by required decision</summary>"),
        ("První tři sloupce uvádějí úplně správné odpovědi. Poslední dva ukazují, jak často model uvedl "
         "číslo při rozporu nebo chybějícím údaji. Jde o doplňkové členění stejných pokusů nad rámec "
         "původního plánu. Typ otázky vždy určuje předem daný klíč."
         if cs else "The first three columns count exact replies. The last two count numbers given on conflicts "
         "or missing data. This additional breakdown of the same attempts was outside the original analysis "
         "plan. The frozen key determines the group, regardless of the model's decision."),
        table((["Model", "Hodnota", "Rozpor", "Chybí údaj", "Číslo při rozporu", "Číslo při chybějícím údaji"]
               if cs else ["Model", "Lookup", "Conflict", "Missing", "Number on conflict", "Number on missing"]), targets),
        "</details>",
        "## Všechny čtyři varianty" if cs else "## All four variants",
        ("Každý řádek rozděluje 12 základních situací podle počtu zcela správných odpovědí."
         if cs else "Each row groups the 12 underlying selectors by the number of exact answers."),
        table(["Model", "4/4", "1–3/4", "0/4"], coverage),
        "## Co se při změně zadání změnilo" if cs else "## Sensitivity to the prompt",
        ("První dva sloupce změn ukazují ztráty a zisky správných odpovědí ve 24 párech na každou změnu, "
         "včetně neplatných pokusů. Poslední dva ukazují počet změn obsahu ze všech dvojic se dvěma platnými "
         "odpověďmi. Pořadí citací a zápis téhož čísla nehrají roli. Pomlčka značí, že chybí srovnatelný pár."
         if cs else "The first two change columns show losses and gains of exact passes over 24 pairs per "
         "change, including invalid attempts. The last two show different parsed answers over pairs with "
         "two valid replies. Citation order and equivalent decimal spellings do not matter. A dash means "
         "there were no comparable pairs."),
        table((["Model", "Pořadí −/+", "Znění −/+", "Jiný obsah · pořadí", "Jiný obsah · znění"]
               if cs else ["Model", "Order −/+", "Wording −/+", "Changed · order", "Changed · wording"]), flips),
        "## Párové srovnání v rámci rodiny" if cs else "## Matched comparisons within each family",
        ("Každé zadání započítáváme jednou pro daný pár. Společný řádek sčítá česká a anglická pozorování. "
         "Konfigurace E nemá předem určený protějšek."
         if cs else "Each prompt counts once for each registered comparison. The pooled row sums Czech and "
         "English observations. Configuration E has no registered counterpart."),
        table((["Pár", "Oba správně", "Jen první", "Jen druhý", "Ani jeden"]
               if cs else ["Pair", "Both pass", "First only", "Second only", "Neither"]), matched),
        "<!-- relay:end -->",
    ]
    return "\n\n".join(sections)
