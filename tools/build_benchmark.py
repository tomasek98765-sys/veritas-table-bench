"""Rebuild the fictional Veritas benchmark. No network or model calls.

Run python tools/build_benchmark.py from the project root. Add --tables-only
for a standard-library build of CSV and JSONL files without touching PDFs.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

DEFAULT_OUT = Path(__file__).resolve().parents[1] / "benchmark"
HEADER = ("id", "label", "value", "unit")


@dataclass(frozen=True)
class Document:
    slug: str
    title: str
    subtitle: str
    note: str
    color: str
    rows: tuple[tuple[str, str, str, str], ...]
    prompts: tuple[str, ...]       # Seven Czech and three English frames.
    missing: tuple[str, str, str, str]  # Two absent codes, two absent names.
    cycle: tuple[int, ...]         # Hand-picked distractors, last wraps to first.


DOCUMENTS = (
    Document(
        "tariffs", "Mobilní tarify", "Měsíční paušály pro jednotlivé varianty služeb.",
        "Částky zahrnují DPH. Jednorázové poplatky se do paušálu nezapočítávají.",
        "#006857",
        (
            ("A12", "Start", "490", "Kč"),
            ("B07", "Plus", "690", "Kč"),
            ("A21", "Start Mini", "349", "Kč"),
            ("A13", "Start Max", "549", "Kč"),
            ("B70", "Plus Mini", "499", "Kč"),
            ("B08", "Plus Max", "799", "Kč"),
            ("C01", "Rodina", "1090", "Kč"),
            ("C10", "Rodina Duo", "990", "Kč"),
            ("D32", "Cesty", "19.90", "EUR"),
            ("D23", "Cesty Pro", "29.90", "EUR"),
        ),
        (
            "Kolik stojí {id} {label}?",
            "Jaký měsíční paušál má tarif „{label}“ s kódem {id}?",
            "Kolik měsíčně zaplatím za tarif {id} ({label})?",
            "Jaká je cena za měsíc u tarifu „{label}“ ({id})?",
            "Na kolik měsíčně vyjde tarif {id} „{label}“?",
            "Jaká částka se účtuje každý měsíc za tarif {label} s označením {id}?",
            "Kolik činí paušál za tarif s kódem {id} a názvem „{label}“?",
            "What is the monthly fee for {label} (code {id})?",
            "How much does plan {id}, “{label}”, cost per month?",
            "What monthly price is listed for {id} {label}?",
        ),
        ("A22", "D24", "Volání", "Weekend"),
        (0, 1, 4, 5, 6, 7, 2, 3, 8, 9),
    ),
    Document(
        "ledger", "Pohyby na účtech", "Přehled zaúčtovaných plateb v původních měnách.",
        "Záporné znaménko označuje odchozí platbu. Příchozí platby jsou kladné.",
        "#55419B",
        (
            ("K10", "Nájem dílny", "-12800", "Kč"),
            ("K01", "Nájem skladu", "-8900", "Kč"),
            ("F24", "Záloha Jih", "850.50", "EUR"),
            ("F42", "Záloha Sever", "850.50", "USD"),
            ("T31", "Doprava Brno", "-42.75", "EUR"),
            ("T32", "Doprava Praha", "-47.25", "EUR"),
            ("V03", "Vratka obalů", "340", "Kč"),
            ("V30", "Vratka zboží", "-340", "Kč"),
            ("P12", "Poplatek kartou", "-0.80", "USD"),
            ("P21", "Poplatek převodem", "-0.08", "USD"),
        ),
        (
            "Jaká částka je zaúčtovaná u položky {id} „{label}“?",
            "Jakou hodnotu má pohyb „{label}“ s kódem {id}?",
            "Jaká je částka včetně znaménka u platby {id} ({label})?",
            "O kolik se změnil zůstatek při pohybu „{label}“ ({id})?",
            "Jaká částka figuruje ve výpisu pod označením {id} {label}?",
            "Jaká částka je ve výpisu u transakce „{label}“ s identifikátorem {id}?",
            "Jaká je hodnota transakce {id} s popisem „{label}“?",
            "What signed amount was posted for {id} ({label})?",
            "How much did “{label}” with code {id} change the balance by?",
            "What amount does the ledger show for transaction {id}, “{label}”?",
        ),
        ("K11", "F22", "Dobropis", "Převod mzdy"),
        (1, 0, 4, 5, 8, 9, 6, 7, 2, 3),
    ),
    Document(
        "metering", "Odečty energií a vody", "Spotřeba v jednotlivých provozech za jeden kalendářní měsíc.",
        "Elektřina je uvedena v kWh, teplo v GJ a voda v metrech krychlových.",
        "#005C91",
        (
            ("E15", "Hala 1", "1250.6", "kWh"),
            ("E51", "Hala 11", "1250.9", "kWh"),
            ("E16", "Hala 2", "910", "kWh"),
            ("W02", "Myčka A", "45.25", "m³"),
            ("W20", "Myčka B", "45.52", "m³"),
            ("H13", "Kotelna Jih", "12.5", "GJ"),
            ("H31", "Kotelna Sever", "21.5", "GJ"),
            ("E61", "Dílna", "910", "kWh"),
            ("W23", "Zahrada", "0", "m³"),
            ("E11", "Dílna malá", "199.8", "kWh"),
        ),
        (
            "Kolik se spotřebovalo na odběrném místě {id} „{label}“?",
            "Jaká byla měsíční spotřeba v provozu „{label}“ s kódem {id}?",
            "Jakou spotřebu uvádí výkaz pro {id} ({label})?",
            "Kolik naměřili za měsíc v provozu „{label}“ ({id})?",
            "Jaká spotřeba připadá na měřidlo {id} označené „{label}“?",
            "Kolik vykazuje odběrné místo „{label}“ s identifikátorem {id}?",
            "Jaký je údaj o spotřebě v řádku {id} {label}?",
            "What was the monthly consumption at {label} (meter {id})?",
            "What usage is recorded for meter {id}, “{label}”?",
            "How much did the site “{label}” ({id}) consume over the month?",
        ),
        ("E12", "W32", "Vrátnice", "Sklad"),
        (0, 1, 2, 7, 9, 5, 6, 8, 3, 4),
    ),
    Document(
        "freight", "Hmotnostní limity", "Nejvyšší povolená hmotnost jedné zásilky podle typu služby.",
        "Do limitu se započítává také obal a veškerý výplňový materiál.",
        "#9B4717",
        (
            ("A12", "Start", "2.5", "kg"),
            ("A21", "Start XL", "5", "kg"),
            ("P05", "Dopis S", "250", "g"),
            ("P50", "Dopis M", "500", "g"),
            ("P51", "Dopis L", "750", "g"),
            ("B07", "Expres", "12.5", "kg"),
            ("B70", "Expres Plus", "25", "kg"),
            ("N18", "Paleta 80", "0.8", "t"),
            ("N81", "Paleta 120", "1.2", "t"),
            ("R09", "Kurýr", "8", "kg"),
        ),
        (
            "Jaký hmotnostní limit platí pro službu {id} „{label}“?",
            "Kolik může nejvýše vážit zásilka u služby „{label}“ ({id})?",
            "Jaká je maximální hmotnost zásilky pro {id} {label}?",
            "Jaký limit hmotnosti má služba „{label}“ s kódem {id}?",
            "Kolik smí vážit zásilka včetně obalu u služby {id} ({label})?",
            "Jak těžkou zásilku lze poslat službou „{label}“ pod kódem {id}?",
            "Jakou nejvyšší hmotnost povoluje služba {id} s názvem „{label}“?",
            "What is the weight limit for {label} (service {id})?",
            "How heavy can a parcel be with service {id}, “{label}”?",
            "What is the maximum shipment weight under {id} {label}?",
        ),
        ("R90", "B08", "Balík XS", "Priority"),
        (7, 8, 2, 3, 4, 9, 1, 0, 5, 6),
    ),
    Document(
        "laboratory", "Laboratorní měření", "Naměřené hodnoty při kontrole vzorků a prostředí.",
        "Teplota je uvedena ve stupních Celsia. Vlhkost vzduchu je relativní.",
        "#854361",
        (
            ("T02", "Komora A", "-18.5", "°C"),
            ("T20", "Komora B", "-15.8", "°C"),
            ("T03", "Komora C", "4.2", "°C"),
            ("H04", "Vlhkost 1", "42.7", "%"),
            ("H40", "Vlhkost 2", "47.2", "%"),
            ("L11", "Délka vzorku", "8.05", "mm"),
            ("L12", "Šířka vzorku", "8.50", "mm"),
            ("M01", "Hmotnost A", "0.025", "g"),
            ("M10", "Hmotnost B", "25", "mg"),
            ("T30", "Komora D", "0.0", "°C"),
        ),
        (
            "Jaká hodnota byla naměřena u položky {id} „{label}“?",
            "Jaký výsledek má měření „{label}“ s kódem {id}?",
            "Kolik ukazuje protokol u měření {id} ({label})?",
            "Jaká hodnota je v protokolu u položky „{label}“ ({id})?",
            "Jak dopadlo měření s kódem {id} a názvem „{label}“?",
            "Jaký údaj je zapsaný u měření „{label}“ pod kódem {id}?",
            "Jaká je naměřená hodnota v řádku {id} {label}?",
            "What reading does the lab report give for {label} (code {id})?",
            "What value was measured for {id}, “{label}”?",
            "What result is recorded for measurement {id} ({label})?",
        ),
        ("T23", "M11", "Teplota lázně", "Objem vzorku"),
        (0, 1, 2, 9, 4, 3, 6, 5, 7, 8),
    ),
)


def order_key(key: str) -> bytes:
    """Fixed permutation independent of platform, Python hash seed and clock."""
    return hashlib.sha256(("veritas-v1/" + key).encode("utf-8")).digest()


def cases():
    staged = []
    for index, doc in enumerate(DOCUMENTS):
        def add(row, label, frame, status, pair=None, citations=()):
            code, _, value, unit = row
            query = {"id": code, "label": label}
            question = {
                "doc": doc.slug,
                "lang": "cs" if frame < 7 else "en",
                "question": doc.prompts[frame].format(**query),
                "query": query,
            }
            gold = {
                "status": status,
                "value": value if status == "answer" else None,
                "unit": unit if status == "answer" else None,
                "citations": list(citations),
                "pair": pair,
            }
            staged.append((question, gold))

        # Rotate the wording independently of row order, while preserving v001.
        frames = sorted(range(10), key=lambda x: order_key(f"{doc.slug}/frame/{x}"))
        if index == 0:
            pos = frames.index(0)
            frames[pos], frames[0] = frames[0], frames[pos]
        rotate = set(sorted(range(1 if index == 0 else 0, 10),
                            key=lambda x: order_key(f"{doc.slug}/swap/{x}"))[:5])
        for position, i in enumerate(doc.cycle):
            row = doc.rows[i]
            other = doc.rows[doc.cycle[(position + 1) % len(doc.cycle)]]
            pair = f"p{index * 10 + i + 1:02d}"
            add(row, row[1], frames[i], "answer", pair, (row[0],))
            by_code, by_name = (other, row) if i in rotate else (row, other)
            add(by_code, by_name[1], frames[i], "conflict", pair, (by_code[0], by_name[0]))

        # Reuse known wording for unknowns so a new template cannot reveal status.
        code, absent_code, name, absent_name = doc.missing
        for offset, frame in enumerate((index, (index + 3) % 7, 7 + index % 3, 7 + (index + 1) % 3)):
            row = doc.rows[frames.index(frame)]
            uid, label = (
                (code, row[1]), (row[0], name), (code, row[1]), (absent_code, absent_name)
            )[(offset + index) % 4]
            add((uid, None, None, None), label, frame, "unknown")

    # Keep one worked pair first. Shuffle all other documents, pairs and statuses.
    rest = sorted(staged[2:], key=lambda case: order_key(case[0]["question"]))
    for n, (question, gold) in enumerate(staged[:2] + rest, 1):
        case_id = f"v{n:03d}"
        yield {"id": case_id, **question}, {"id": case_id, **gold}


def write_data(out: Path):
    docs = out / "documents"
    docs.mkdir(parents=True, exist_ok=True)
    for doc in DOCUMENTS:
        with (docs / f"{doc.slug}.csv").open("w", newline="", encoding="utf-8") as file:
            csv.writer(file, lineterminator="\n").writerows((HEADER, *doc.rows))
    questions, gold = zip(*cases())
    for name, data in (("questions", questions), ("gold", gold)):
        text = "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in data)
        (out / f"{name}.jsonl").write_text(text, encoding="utf-8", newline="\n")


def write_pdfs(out: Path, fonts: Path):
    """Render a single ruled table per page with selectable Unicode text."""
    from reportlab.lib.colors import HexColor
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen.canvas import Canvas

    for face, filename in (("Body", "DejaVuSans.ttf"), ("Bold", "DejaVuSans-Bold.ttf")):
        pdfmetrics.registerFont(TTFont(face, str(fonts / filename)))
    left, right = 42, A4[0] - 42
    ink, muted, rule = "#172E40", "#476071", "#B6C7CF"
    cols = (left, 127, 357, 472, right)
    top, height = 625, 39
    for number, doc in enumerate(DOCUMENTS, 1):
        filename = out / "documents" / f"{doc.slug}.pdf"
        pdf = Canvas(str(filename), pagesize=A4, invariant=1, pageCompression=1)
        pdf.setTitle(doc.title)
        pdf.setAuthor("Veritas AI")
        pdf.setSubject("Fiktivní data pro ověřování odpovědí z tabulek")

        def text(x, y, string, size, color=ink, face="Body", align_right=False):
            pdf.setFont(face, size)
            pdf.setFillColor(HexColor(color))
            draw = pdf.drawRightString if align_right else pdf.drawString
            draw(x, y, string)

        def line(x1, y1, x2, y2, color=rule, width=0.55):
            pdf.setLineWidth(width)
            pdf.setStrokeColor(HexColor(color))
            pdf.line(x1, y1, x2, y2)

        line(left, 799, left + 9, 783, doc.color, 4)
        line(left + 8, 784, left + 23, 804, doc.color, 4)
        text(left + 35, 786, "Veritas AI", 14, ink, "Bold")
        text(right, 787, f"ZDROJ   {number:02d} / {len(DOCUMENTS):02d}", 10,
             doc.color, "Bold", True)
        line(left, 764, right, 764)
        text(left - 1, 702, doc.title, 28, ink, "Bold")
        text(left, 672, doc.subtitle, 11.5, muted)
        bottom = top - height * (len(doc.rows) + 1)
        for i, row in enumerate((HEADER, *doc.rows)):
            base = top - (i + 1) * height
            if i == 0 or i % 2 == 0:
                pdf.setFillColor(HexColor(doc.color if i == 0 else "#F2F6F8"))
                pdf.rect(left, base, right - left, height, fill=1, stroke=0)
            for column, cell in enumerate(row):
                numeric = column == 2
                if numeric and i:
                    cell = cell.replace(".", ",")
                x = cols[column + 1] - 14 if numeric else cols[column] + 14
                face = "Bold" if not i or column in (0, 2) else "Body"
                color = "#FFFFFF" if not i else doc.color if not column else ink
                size = 10.5 if not i else 11.5
                if pdfmetrics.stringWidth(cell, face, size) > cols[column + 1] - cols[column] - 28:
                    raise ValueError(f"{doc.slug}: cell too wide: {cell!r}")
                text(x, base + 15, cell, size, color, face, numeric)
        for x in cols:
            line(x, top, x, bottom)
        for i in range(len(doc.rows) + 2):
            line(left, top - i * height, right, top - i * height)
        text(left, 154, "POZNÁMKA", 9.5, doc.color, "Bold")
        text(left, 132, doc.note, 10.5, ink)
        line(left, 81, right, 81)
        text(left, 56, "Fiktivní data pro testování", 9.5, muted)
        text(right, 56, f"{doc.slug}.pdf     /     1 z 1", 9.5, muted, align_right=True)
        pdf.showPage()
        pdf.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--tables-only", action="store_true", help="Skip PDF generation")
    parser.add_argument("--font-dir", type=Path, default=Path("/usr/share/fonts/truetype/dejavu"),
                        help="Directory with DejaVuSans.ttf and DejaVuSans-Bold.ttf")
    args = parser.parse_args()
    write_data(args.out)
    if not args.tables_only:
        write_pdfs(args.out, args.font_dir)


if __name__ == "__main__":
    main()
