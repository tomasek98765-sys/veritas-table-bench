"""Small evidence exercises. These are designed checks, not model predictions."""
from __future__ import annotations

from copy import deepcopy

from .evidence_rules import DAYS

# See experiments/districts/CREDIT.txt for the two real 2024 ages. Other tables are fictional.
CREDIT = ("ČSÚ / Czech Statistical Office, 130072-24, table 1, p. 2, 1 Jan 2024. "
          "Two ages selected, decimal marks converted. CC BY 4.0 "
          "https://creativecommons.org/licenses/by/4.0/ · "
          "https://csu.gov.cz/docs/107508/3e00574b-cd53-1cad-359c-b74df951754d/1300722401.pdf?version=1.0#page=2")


def price_rows():
    return [dict(id=uid, plan=plan, days=list(days), value="10", unit="JPY")
            for uid, plan, days in (("A", "P", DAYS[:3]), ("B", "P", DAYS[2:5]), ("C", "Q", DAYS[:5]))]


def price(uid="p01", plan="P", day="Wed", *, exclude=(), policy="any", evidence="one", also=None):
    return dict(id=uid, op="price", rows=price_rows(), exclude=list(exclude),
                query=dict(plan=plan, day=day, policy=policy, evidence=evidence, also=also))


def examples():
    yield price()
    yield price("p02", exclude=["B"])
    yield price("p03", exclude=["A"])
    yield price("p04", day="Tue")
    yield price("p05", day="Thu")
    yield price("p06", plan="Q")
    yield price("p07", also="Fri")
    yield price("p08", evidence="all")
    yield price("p09", evidence="audit")

    def record(uid, op, rows, exclude=(), **query):
        return dict(id=uid, op=op, rows=deepcopy(rows), query=query, exclude=list(exclude))

    def age(uid, code, label, year="2024", value="43.2"):
        return dict(id=uid, code=code, label=label, year=year, value=value, unit="years")

    yield record("e01", "lookup", [age("CZ0411", "CZ0411", "Cheb"), age("CZ0413", "CZ0413", "Sokolov")],
                 exclude=["CZ0411"], code="CZ0413", label="Sokolov", year="2024")
    yield record("e02", "lookup", [age("S1", "17", "Lípa"), age("S2", "17", "Lípa"),
                                    age("S3", "17", "Lípa", "2023"), age("S4", "18", "Dub")],
                 code="17", label="Lípa", year="2024")
    residents = [dict(id=i, group="K", entity=name, value=v, unit="people") for i, name, v in (
        ("D1", "Lípa", "103000"), ("D2", "Dub", "100000"), ("D3", "Buk", "120000"),
        ("D4", "Jilm", "98000"), ("D5", "Javor", "107000"))]
    yield record("e03", "count", residents, group="K", unit="people", above="100000",
                 output_unit="districts", evidence="contributors")
    names = [dict(id=uid, table="places", code=code, label=label) for uid, code, label in
             (("L1", "17", "Lípa"), ("L2", "18", "Dub"))]
    ages = [dict(id=uid, table="ages", code=code, year=year, value="43.2", unit="years")
            for uid, code, year in (("Y1", "17", "2024"), ("Y2", "18", "2024"), ("Y3", "17", "2023"))]
    yield record("e04", "join", names + ages, label="Lípa", year="2024")
    yield record("e05", "argmax", residents, group="K", unit="people", output_unit="district")
    team = [dict(id=uid, group=group, entity=entity, value="10", unit="points") for uid, group, entity in
            (("N1", "North", "Ada"), ("N2", "North", "Eli"), ("S1", "South", "Ivo"))]
    for i, (cap, evidence) in enumerate((("10", "prove"), ("11", "prove"), ("11", "one"), ("11", "winners")), 6):
        yield record(f"e{i:02}", "maximum", team, group="North", unit="points", cap=cap, evidence=evidence)
    legs = [{"id": uid, "from": a, "to": b} for uid, a, b in (
        ("R1", "Start", "North"), ("R2", "North", "End"), ("R3", "Start", "South"), ("R4", "South", "End"))]
    yield record("e10", "route", legs, start="Start", end="End")
    times = [dict(id=f"T{i}", group="X", entity=f"Run {i}", value=v, unit="min")
             for i, v in enumerate(("19", "24", "60"), 1)]
    yield record("e11", "at_most", times, group="X", unit="min", limit="25")
    pairs = [dict(id=f"B{i}", group="X", entity=f"Box {i}", value=v, unit="kg")
             for i, v in enumerate(("12", "17", "12", "17"), 1)]
    yield record("e12", "duplicate", pairs, group="X", unit="kg")
    yield record("e13", "count", residents, group="K", unit="people", above="100000",
                 output_unit="districts", evidence="all")


# Units alone do not identify a measure. Only the documented tables below
# describe mean district ages. A custom table might measure duration in years.
_DISTRICT_TABLES = tuple((c["op"], c["rows"]) for c in examples() if c["op"] in ("lookup", "join"))


def question(case, lang):
    """Render the checked constraints. No free-text prompt is treated as an answer key."""
    if lang not in ("cs", "en"):
        raise ValueError("use cs or en")
    cs = lang == "cs"
    op, q = case["op"], case["query"]

    def t(en, cz):
        return cz if cs else en

    def day(d):
        return ("v pondělí", "v úterý", "ve středu", "ve čtvrtek", "v pátek", "v sobotu", "v neděli")[DAYS.index(d)] if cs else d

    if op == "price":
        ask = t(f"Price for {q['plan']} on {q['day']}?", f"Kolik stojí tarif {q['plan']} {day(q['day'])}?")
        ask += " " + {
            "one": t("Cite one applicable rule.", "Uveď jedno platné pravidlo."),
            "all": t("Cite every applicable rule.", "Uveď všechna platná pravidla."),
            "audit": t("Verify agreement using every applicable rule in this complete table.",
                       "Ověř shodu cen ze všech platných pravidel v této úplné tabulce."),
            "trace": t("Identify the rule actually used for billing.", "Zjisti, které pravidlo použil účtovací systém."),
        }[q["evidence"]]
        if q["also"]:
            ask += t(f" It must also cover {q['also']}.", f" Musí platit i {day(q['also'])}.")
        if q["policy"] == "first":
            ask += t(" The first matching rule wins.", " Rozhoduje první vyhovující řádek.")
        elif q["policy"] == "unique":
            ask += t(" Exactly one rule may match.", " Vyhovovat smí právě jedno pravidlo.")
        else:
            ask += t(" Overlapping rules must agree. No stacking or priority.",
                     " Při překryvu se ceny musí shodovat. Nesčítají se a žádný řádek nemá přednost.")
    elif op in ("lookup", "join"):
        who = q["label"] + (f" ({q['code']})" if op == "lookup" else "")
        if (op, case["rows"]) in _DISTRICT_TABLES:
            ask = t(f"What was the mean age in district {who} in {q['year']}?",
                    f"Jaký byl průměrný věk v okrese „{who}“ v roce {q['year']}?")
        else:
            ask = t(f"What is the value for {who} in {q['year']}?",
                    f"Jaká je hodnota pro položku „{who}“ za rok {q['year']}?")
        if op == "lookup":
            ask += t(" Cite one matching row.", " Uveď jeden vyhovující řádek.")
        else:
            ask += t(" Cite one pair linked by code across both tables.",
                     " Z každé tabulky vyber jeden řádek se stejným kódem.")
    elif op == "route":
        ask = t(f"How many legs from {q['start']} to {q['end']} via exactly one stop? Cite one connected pair. Unit: legs.",
                f"Kolik úseků vede z {q['start']} do {q['end']} přes jednu mezizastávku? Uveď jednu navazující dvojici. Jednotka je legs.")
    else:
        scope = f"{q['group']} ({q['unit']})"
        if op == "count":
            ask = t(f"How many in {scope} exceed {q['above']}? Unit: {q['output_unit']}.",
                    f"Kolik položek ve skupině {scope} přesahuje {q['above']}? Jednotka je {q['output_unit']}.")
            ask += (t(" Cite exactly the rows counted.", " Uveď všechny započtené řádky a žádné další.")
                    if q["evidence"] == "contributors" else t(" Cite the full group.", " Uveď celou skupinu."))
        elif op == "argmax":
            ask = t(f"Name one entity with the largest value in {scope}. Cite its row. Unit: {q['output_unit']}.",
                    f"Kdo má nejvyšší hodnotu ve skupině {scope}? Uveď jeden název a jeho řádek. Jednotka je {q['output_unit']}.")
        elif op == "maximum":
            ask = t(f"What is the maximum in {scope}?", f"Jaké je maximum ve skupině {scope}?")
            if q["cap"] is not None:
                ask += t(f" Scores cannot exceed {q['cap']}.", f" Žádná hodnota nesmí přesáhnout {q['cap']}.")
            ask += " " + {
                "one": t("Cite one winner.", "Uveď jednoho vítěze."),
                "winners": t("Cite all winners.", "Uveď všechny vítěze."),
                "prove": t("Prove the maximum with minimal evidence. Only cited scores are visible, the roster is known.",
                           "Dolož maximum co nejmenší sadou. Soupiska je známá, vidět jsou jen citované hodnoty."),
            }[q["evidence"]]
        elif op == "at_most":
            ask = t(f"Give one value in {scope} at most {q['limit']}. Cite its row.",
                    f"Uveď jednu hodnotu ze skupiny {scope} nejvýše {q['limit']} a její řádek.")
        else:
            ask = t(f"Give one repeated value in {scope} and cite two matching rows.",
                    f"Ve skupině {scope} najdi opakovanou hodnotu a uveď dva její řádky.")
    if case["exclude"]:
        ask += t(" Do not cite ", " Necituj ") + ", ".join(case["exclude"]) + "."
    return ask


def example_pair(uid):
    """Two teaching replies per exercise. These are authored examples, never model recordings."""
    # Keep the examples independent from the computed answer key. A second answer
    # isn't always a repair. Two different replies can both be perfectly valid.
    samples = {
        "p01": (("10", "JPY", "B"), ("10", "JPY", "A")),
        "p02": (("10", "JPY", "B"), ("10", "JPY", "A")),
        "p03": (("10", "JPY", "B"), ("10", "JPY", "A")),
        "p04": (("10", "JPY", "B"), ("10", "JPY", "C")),
        "p05": (("10", "JPY", "B"), ("10", "USD", "B")),
        "p06": (("10", "JPY", "A"), ("10", "JPY", "C")),
        "p07": (("10", "JPY", "A"), ("10", "JPY", "B")),
        "p08": (("10", "JPY", "B"), ("10", "JPY", "A B")),
        "p09": (("10", "JPY", "A B"), ("10.0", "JPY", "B A")),
        "e01": (("43.2", "years", "CZ0411"), ("43.2", "years", "CZ0413")),
        "e02": (("43.2", "years", "S1"), ("43.2", "years", "S2")),
        "e03": (("3", "districts", "D1 D3"), ("3", "districts", "D1 D3 D5")),
        "e04": (("43.2", "years", "Y1"), ("43.2", "years", "L1 Y1")),
        "e05": (("Dub", "district", "D3"), ("Buk", "district", "D3")),
        "e06": (("10", "points", "N1"), ("10", "points", "N2")),
        "e07": (("10", "points", "N1"), ("10", "points", "N1 N2")),
        "e08": (("10", "points", "N2"), ("11", "points", "N2")),
        "e09": (("10", "points", "N1"), ("10", "points", "N1 N2")),
        "e10": (("2", "legs", "R1 R4"), ("2", "legs", "R1 R2")),
        "e11": (("19", "min", "T2"), ("24", "min", "T2")),
        "e12": (("12", "kg", "B1 B3"), ("17", "kg", "B2 B4")),
        "e13": (("3", "districts", "D1 D3 D5"), ("3", "districts", "D1 D2 D3 D4 D5")),
    }
    return tuple(dict(id=uid, status="answer", value=v, unit=u, citations=ids.split())
                 for v, u, ids in samples[uid])
