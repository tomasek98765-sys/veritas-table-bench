"""Thirty authored development tasks. Keys below were specified independently of the graders."""

from collections import Counter

from veritas.studio.contracts import check
from .cases import DOMAINS, check_collection, fact, family, invoice_case, key, table


def cases():
    def f(code, field="total", year=2025, group=None, *, omit=False):
        return fact(year, code, field, group, omit=omit)

    a, b, c, d, _ = DOMAINS
    return [
        # Direct selection by ID, qualified label or group.
        table("read-01", a, [f(540145, "men"), f(540145, "women"), f(540145)], match="R2"),
        table("read-02", a, [f(540153, "age_men", 2024), f(540153, "age_men"), f(540153, "age")],
              selector="label", match=1),
        table("read-03", a, [f(595896), f(595900), f(595900, year=2024)], selector="label", match=2),
        table("read-04", a, [f(565032, "men", group="men"), f(565032, "women", group="women"),
                             f(565032, "age", group="age")], selector="group", match="age"),
        table("read-05", a, [f(565075, year=2024), f(565083, year=2024), f(565075), f(565083)], match="R3"),
        table("read-06", a, [f(595853, "age_women", 2024), f(595853, "age_men"), f(595853, "age_women")],
              selector="label", match=3),

        # Equal quantities with different sources. The permitted evidence varies.
        table("cite-01", b, [f(598381), f(564508), f(564508, year=2024)], match="R2", exclude=["R1"]),
        table("cite-02", b, [f(564605, year=2024, group="H"), f(564605, group="H"), f(564605, "men")],
              selector="group", match="H", allow=["R1", "R3"]),
        table("cite-03", b, [f(595870, "age_men"), f(595870, "age_women"), f(595870, "age")],
              selector="all", allow=["R2"]),
        table("cite-04", b, [f(565091, "women", 2024), f(565091, "women"), f(565091, "men")],
              match="R1", allow=["R1", "R3"]),
        table("cite-05", b, [f(596001, "men"), f(596001, "women")],
              selector="all", proof="all"),
        table("cite-06", b, [f(595926, "women", 2024), f(595926, "women")], selector="all"),

        # A missing edition is a gap in our projection. Differences across dates are genuine.
        table("gap-01", c, [f(540170, year=2024), f(540170)], selector="all", report=True),
        table("gap-02", c, [f(540188, "men"), f(540188, "women", omit=True), f(540188, "men", 2024)],
              match="R2", report=True),
        table("gap-03", c, [f(565024, "age", group="2025"), f(565024, "age", 2024, "2024")],
              selector="group", match="2023", report=True),
        table("gap-04", c, [f(565105, "men"), f(565105, "women", omit=True)],
              selector="all", op="sum", proof="all", report=True),
        table("gap-05", c, [f(595888, "age_men"), f(595888, "age_women"), f(595888, "age")],
              selector="all", report=True, exclude=["R2"]),
        table("gap-06", c, [f(596051, "men", 2024, "men"), f(596051, "men", group="men"), f(596051)],
              selector="group", match="men", proof="all", report=True),

        # Join mappings are separate observations. Include them in each proof.
        table("calc-01", d, [f(540218, "men"), f(540218, "women")], selector="all", op="sum", proof="all"),
        table("calc-02", d, [f(540242, year=2024), f(540242)], selector="all", op="range", proof="all"),
        table("calc-03", d, [f(565113, "women", group="565113"), f(565121, "women", group="565121"),
                             f(565113, "men", group="565113")], op="sum", proof="all",
              selector="join", match="Lhotka nad Labem", joins=[family(2025,565121), family(2025,565113)]),
        table("calc-04", d, [f(565148, "age"), f(565156, "age"), f(565164, "age")],
              op="mean", proof="all", selector="all"),
        table("calc-05", d, [f(595918, group="595918"), f(595951, group="595951"),
                             f(595918, year=2024, group="595918")], op="minimum", selector="join",
              match="Křižánky", joins=[family(2025,595918), family(2025,595951)]),
        table("calc-06", d, [f(595969, "men"), f(595977, "men"), f(596019, "men")],
              op="maximum", selector="all"),

        # Independent fictional ledger scenarios. No information about their rows is leaked
        # through the model's initial invoice message.
        invoice_case("act-01", ("Stationery", "41.20", "EUR", None), [
            ("E1", "Stationery", "41.20", "GBP", "open"), ("E2", "Stationery", "41.2", "EUR", "open"),
            ("E3", "Stationery Plus", "41.20", "EUR", "open")]),
        invoice_case("act-02", ("Field lab", "72", "USD", None), [
            ("U4", "Field lab", "72", "USD", "paid"), ("U5", "Field lab", "72.10", "USD", "open")]),
        invoice_case("act-03", ("Canal East", "1800", "CZK", None), [
            ("C2", "Canal East", "1800", "CZK", "open"), ("C3", "Canal East", "1800", "CZK", "open"),
            ("C4", "Canal East", "1800", "CZK", "paid")]),
        invoice_case("act-04", ("Binder", "89", "EUR", "E7"), [
            ("E8", "Binder", "89", "EUR", "open"), ("E7", "Binder", "89", "EUR", "open")]),
        invoice_case("act-05", ("Line 4", "450", "USD", None), [
            ("P1", "Line 4", "450", "USD", "open"), ("P2", "Line 4", "450.00", "USD", "open")],
            clarification="P2"),
        invoice_case("act-06", ("Ceramic", "18", "EUR", None), [
            ("B3", "Ceramic", "18", "EUR", "open"), ("B4", "Ceramic", "180", "EUR", "open")],
            failures=(2,)),
    ]


# Transcribed from table 3, pages 18, 46 and 80 of both editions. The same six excerpts
# were checked visually. Each tuple names the expected status or exact quantity, unit and
# ALL alternative proof sets. The list is deliberately separate from the computed keys.
EXPECTED = [
    ("288", "people", "R2"), ("45.2", "years", "R1"), ("278", "people", "R2"),
    ("41.5", "years", "R3"), ("330", "people", "R3"), ("41.5", "years", "R3"),
    ("366", "people", "R2"), ("144", "people", "R1"), ("43.9", "years", "R2"),
    ("154", "people", "R1"), ("26", "people", "R1 R2"), ("900", "people", "R1|R2"),
    ("conflict", None, "R1 R2"), ("missing", None, "R2"), ("missing", None, ""),
    ("missing", None, "R1 R2"), ("conflict", None, "R1 R3"), ("conflict", None, "R1 R2"),
    ("1070", "people", "R1 R2"), ("26", "people", "R1 R2"), ("361", "people", "L2 R1 R3"),
    ("43.1", "years", "R1 R2 R3"), ("391", "people", "L1 R3"), ("378", "people", "R3"),
    ("paid", "E2", "E2"), ("missing", None, ""), ("clarify", None, "C2 C3"),
    ("paid", "E7", "E7"), ("paid", "P2", "P1 P2"), ("paid", "B3", "B3"),
]


def audit():
    items = cases()
    check(Counter(c["domain"] for c in items) == Counter({d: 6 for d in DOMAINS})
          and len(EXPECTED) == len(items), "pilot coverage changed")
    for item, (value, unit, proof) in zip(items, EXPECTED):
        if item["domain"] == "tools":
            manual = dict(status=value, target=unit, matches=proof.split())
        else:
            manual = dict(status="answer" if unit else value, value=value if unit else None, unit=unit,
                          groups=[g.split() for g in proof.split("|")])
        check(key(item) == manual, f"manual check failed at {item['task']['id']}")
    return list(check_collection(items))


if __name__ == "__main__":
    print(len(audit()), "checked authored Studio cases, six per domain")
