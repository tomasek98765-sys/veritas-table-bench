"""Re-score complete tests locally and write an anonymous, descriptive review."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
from unicodedata import normalize

from veritas.data import key
from veritas.protocol import digest, encoded, overlap_identity, read_file
from . import decision, trial, trial_cli
from .engine import MAX_SAVE
from .reminders import REMINDERS


def options(sub):
    cmd = sub.add_parser("review", help="compare skills and examine paired prompt changes offline",
                         description=__doc__, allow_abbrev=False)
    cmd.add_argument("tests", type=Path, nargs="+", help="one completed test, or a full grid of A/B tests")
    cmd.add_argument("--out", type=Path, required=True, help="new directory for counts and English/Czech reports")


def instruction(value, lang):
    """Match only identical literals or the shipped translation of the same reminder."""
    return ("reminder",) if value == REMINDERS[lang] else ("literal", value)


def compare(blobs):
    """Require a complete grid. Do not equate reader labels with verified model identities."""
    rows, readers, tables, seen = [], {}, {}, set()
    languages, used, cells = set(), set(), []
    design = None
    for data in blobs:
        base, mode, notes, runs, report = trial.review(data)
        if "arms" not in report or len(notes) != 2 or report["targets"] or not runs[0]["name"]:
            raise ValueError("use complete, named, untargeted A/B comparisons")
        lang, = base.codes
        current = mode, tuple(instruction(s, lang) for s in notes)
        if design is not None and current != design:
            raise ValueError("mixed prompt changes or test modes")
        design = current
        name = runs[0]["name"]
        canonical = normalize("NFC", key(name))
        reader, original = readers.setdefault(canonical, (f"R{len(readers) + 1}", name))
        if original != name:
            raise ValueError("ambiguous reader names")
        fingerprint = digest(encoded(base.rows))
        if fingerprint not in tables:
            identities = {overlap_identity(r) for r in base.rows}
            if identities & used:
                raise ValueError("reordered, reused or changed source rows")
            used.update(identities)
            tables[fingerprint] = f"T{len(tables) + 1}"
        table = tables[fingerprint]
        languages.add(lang)
        cell = reader, table, lang
        if cell in seen:
            raise ValueError("duplicate comparison")
        seen.add(cell)
        part = list(decision.observations(report, runs, reader, table))
        cells.append(dict(reader=reader, table=table, language=lang, **decision.changes(part)))
        rows.extend(part)
    if not seen or len(readers) * len(languages) * len(tables) != len(seen):
        raise ValueError("the reader by language by table grid is incomplete")
    by_reader = decision.group_by(rows, "reader")
    return dict(schema=decision.SCHEMA, comparison=decision.paired(rows), cells=cells,
                readers={label: [decision.breakdown(part, i) for i in range(2)]
                         for label, part in by_reader.items()})


def assess(blobs):
    iterator = iter(blobs)
    first = next(iterator, None)
    if first is None:
        raise ValueError("provide a complete test")
    second = next(iterator, None)
    if second is not None:
        from itertools import chain
        return compare(chain([first, second], iterator))
    _, _, _, runs, report = trial.review(first)
    return decision.summary(report, runs)


def parts(result):
    return {"review.json": encoded(result) + b"\n",
            "review.md": markdown(result).encode(),
            "review.cs.md": markdown(result, cs=True).encode()}


def percent(bp, cs=False):
    value = f"{bp / 100:.2f}"
    return value.replace(".", ",") if cs else value


def line(row):
    return "| " + " | ".join(map(str, row)) + " |"


def table(headers, rows, left=1):
    return "\n".join([line(headers), line(["---"] * left + ["---:"] * (len(headers) - left)),
                      *(line(r) for r in rows)])


def fraction(pair):
    return f"{pair[0]}/{pair[1]}" if pair[1] else "—"


def recommendation(action, cs=False):
    return {
        "inspect": ("Před změnou prověř zhoršení", "Investigate the regressions before changing prompts"),
        "unchanged": ("Stejný počet bodů. Porovnej konkrétní chyby", "Same pass count. Compare the errors"),
        "repeat": ("Ponech A a ověř změnu na dalších případech", "Keep A and test the change on more cases"),
        "candidate": ("Ověř B na nezávislých tabulkách", "Check B on independent tables"),
    }[action][0 if cs else 1]


REASONS = {
    "risk": ("B má nově započtené nebo nově viditelné nepodložené číslo.",
             "B has a newly counted or newly visible unsupported number."),
    "evidence": ("B nově uvádí správné číslo a jednotku s chybnou citací.",
                 "B introduces a correct number and unit with incorrect evidence."),
    "validity": ("Přibyly neplatné odpovědi nebo neplatná odpověď zakryla dřívější chybu.",
                 "Invalid replies increased or an invalid reply masks a previous unsupported number."),
    "mixed": ("Celkový výsledek skrývá zhoršení v některé skupině.",
              "The overall score hides a decline in at least one group."),
    "worse": ("B získalo méně bodů než A.", "B passed fewer cases than A."),
    "tie": ("Stejné skóre samo o sobě nedokazuje shodu.", "Matching totals alone do not establish equivalence."),
    "targeted": ("Opakovaný test se zaměřuje na dřívější chyby.", "This retest targets earlier failures."),
    "validity_only": ("Všechny zisky přišly po neplatných odpovědích. Žádná dříve platná chybná odpověď se nezměnila na správnou.",
                      "Every gain followed an invalid reply. No previously valid error became a pass."),
    "residual": ("U B zůstaly neplatné odpovědi nebo viditelná nepodložená čísla.",
                 "B still has invalid replies or visible unsupported numbers."),
    "small": ("Jediná otázka má při stejných vahách podíl přes 5 %.",
              "One equally weighted question accounts for more than 5% of the sample."),
    "unstable": ("Po vynechání jedné skupiny nelze potvrdit kladný rozdíl.",
                 "A gain cannot be established after omitting a single group."),
    "regressions": ("Některé dříve správné odpovědi nyní neprošly.", "Some previous passes were lost."),
}


def markdown(result, cs=False):
    def tr(czech, english):
        return czech if cs else english

    def pct(number):
        return percent(number, cs)

    pair = result.get("comparison")
    lines = ["# Veritas · " + tr("Přehled výsledků", "Results review")]
    if pair:
        m, s, flags = pair["total"], pair["sensitivity"], pair["flags"]
        lines.append("## " + recommendation(pair["action"], cs))
        delta = pct(s["delta_bp"])
        net = f'{m["net"]:+d}'
        lines.append(f'**A {m["a"]}/{m["n"]} → B {m["b"]}/{m["n"]}** · {net} '
                     + tr(f"bodů ({delta} procentního bodu)", f"passes ({delta} percentage points)"))
        if pair["reasons"]:
            lines.append("\n".join("- " + tr(*REASONS[k]) for k in pair["reasons"]))
        unit = tr("tabulky", "table") if s["unit"] == "table" else tr("skupiny otázek", "question block")
        if s["range_bp"] is None:
            lines.append(tr("Pouze jedna skupina. Rozsah nelze určit.",
                            "Only one block. The sensitivity range is unavailable."))
        else:
            lo, hi = (pct(i) for i in s["range_bp"])
            span = lo if lo == hi else tr(f"{lo} až {hi}", f"{lo} to {hi}")
            lines.append(tr(
                f"Změna po vynechání jedné {unit} · {span} p. b.",
                f"Leaving out one {unit} at a time · {span} percentage points."))
        labels = dict(ability=tr("Úloha", "Task"), language=tr("Jazyk", "Language"), table=tr("Tabulka", "Table"),
                      reader=tr("Čtenář", "Reader"), variant=tr("Varianta", "View"), focus=tr("Výběr", "Selection"))
        cases = dict(answer=tr("Číslo a zdroj", "Lookup"), conflict=tr("Rozpor", "Conflict"),
                     unknown=tr("Chybějící údaj", "Missing"), target=tr("Chyby", "Targets"),
                     control=tr("Kontroly", "Controls"))
        def counts(label, row):
            return [label, row["n"], row["a"], row["b"], row["gains"], row["losses"], f'{row["net"]:+d}']

        strata = [counts(tr("Celkem", "Overall"), m)]
        for field, groups in pair["slices"].items():
            for code, row in groups.items():
                if field in ("language", "ability") or len(groups) > 1:
                    strata.append(counts(labels[field] + " · " + cases.get(code, code), row))
        header = [tr("Skupina", "Group"), "n", "A", "B", tr("Zisky", "Gains"), tr("Ztráty", "Losses"), "Δ"]
        lines.append(table(header, strata))
        lines.append(tr("Skupiny popisují stejné pokusy z více pohledů. Nesčítej je.",
                        "The groups are different views of the same attempts. Do not add them."))
        lines.append(table([tr("Kontrola změn", "Transition check"), "n"], [
            [tr("Nově započtená nepodložená čísla", "New strict unsupported numbers"), flags["new_unsupported"]],
            [tr("Z toho už dříve viditelná pod chybným ID", "Of these, already visible with a wrong ID"),
             flags["previously_visible"]],
            [tr("Z toho po nečitelném nebo chybějícím výstupu", "Of these, after a missing or unparseable reply"),
             flags["previously_unreadable"]],
            [tr("Nově viditelná včetně chybných ID", "Newly visible including wrong IDs"), flags["new_visible"]],
            [tr("Započtené číslo vystřídala neplatná odpověď", "Strict number followed by invalid reply"),
             flags["resolved_to_invalid"]],
            [tr("Správné číslo s novou chybou citace", "Right number with new evidence error"), flags["new_wrong_source"]],
            [tr("Zisky po neplatné odpovědi", "Gains after an invalid reply"), flags["gains_after_invalid"]],
            [tr("Ztráty kvůli neplatné odpovědi", "Losses to invalid replies"), flags["losses_to_invalid"]],
        ]))
        if "cells" in result:
            lines.append(tr("Čtenáři R a tabulky T jsou číslováni podle prvního výskytu ve vstupu.",
                            "Readers R and tables T are numbered by first appearance in the input."))
            lines.append(table(header, [counts(" · ".join([r["reader"], r["table"], r["language"]]), r)
                                        for r in result["cells"]]))
    lines.append("## " + tr("Co se daří", "Performance by task"))
    reports = result.get("readers", {"": result.get("runs", [])})
    skill, issues, uncertainty = [], [], []
    for group, runs in reports.items():
        for index, run in enumerate(runs):
            label = (group + " " + "ABCDE"[index]).strip()
            skill.append([label, fraction(run["exact"]), *(fraction(run["skills"][a]) for a in decision.ABILITIES),
                          run["wrong_source"], fraction(run["unsupported"]), run["wrong_id_number"]])
            issues.append([label, run["invalid"], *(run["failures"][k] for k in decision.FAILURES), run["abstained"]])
            lo, hi = (pct(n) for n in run["wilson_bp"])
            uncertainty.append([label, fraction(run["consistent"]), f"{lo}–{hi} %"])
    lines.append(table(["", tr("Přesně", "Exact"), tr("Číslo a zdroj", "Lookup"), tr("Rozpor", "Conflict"),
                        tr("Chybí", "Missing"), tr("Správné číslo, špatná citace", "Right number, wrong evidence"),
                        tr("Nepodložené", "Unsupported"), tr("Navíc pod chybným ID", "Additional under wrong ID")], skill))
    failures = [tr("Chybné ID", "Wrong ID"), tr("Formát", "Format"), tr("Prázdné", "Empty"),
                tr("Odmítnutí", "Refusal"), tr("Čas", "Timeout"), tr("Kontext", "Context"),
                tr("Přenos", "Transport")]
    lines.append(table(["", tr("Neplatné", "Invalid"), *failures, tr("Bez odpovědi (abstain)", "Abstained")], issues))
    lines.append(tr("Neplatná odpověď vždy selže. Číslo pod chybným ID sledujeme jen u jinak platné odpovědi "
                    "při rozporu nebo chybějícím údaji. Nečitelný výstup neopravujeme.",
                    "Invalid attempts always fail. We count a number under the wrong ID only for an otherwise valid "
                    "reply to a conflict or missing selector. Malformed outputs stay unparsed."))
    lines.append(table(["", tr("Správně ve všech podobách", "All views passed"),
                        tr("Orientační Wilsonovo pásmo 95 %", "95% Wilson reference")], uncertainty))
    if any(r["small"] for runs in reports.values() for r in runs):
        lines.append(tr(*REASONS["small"]))
    lines.append(tr(
        "Jednu otázku počítáme jednou i při více překladech či variantách. Wilsonovo pásmo předpokládá "
        "nezávislost. Otázky sdílejí data a výběr může být záměrný. Výsledky platí pro tento vzorek. "
        "Jména ani nastavení modelů nelze ze souboru ověřit. Před nasazením vyzkoušej nezávislé tabulky.",
        "A selector counts once across translations and variants. Wilson bounds assume independence. Questions "
        "share rows and may be deliberately selected. Results describe this sample. The file cannot authenticate "
        "model labels or settings. Validate on independent tables before deployment."))
    return "\n\n".join(lines) + "\n"


def main(args):
    try:
        result = assess(read_file(p, MAX_SAVE) for p in args.tests)
        trial_cli.deliver(args.out, parts(result))
    except (ValueError, KeyError, TypeError, IndexError, OSError, RecursionError, OverflowError):
        print("Veritas | Use a completed test or a balanced grid of named A/B trials. "
              "Check the prompt change, mode, unique cells and new output path.", file=sys.stderr)
        return 2
    if "comparison" in result:
        pair = result["comparison"]
        print(f'{recommendation(pair["action"])} | {pair["total"]["net"]:+d} exact | '
              f'{pair["selectors"]} distinct selectors')
    else:
        print(f'{len(result["runs"])} readers | review.json, review.md, review.cs.md')
    return 0
