"""Local, deterministic PDF rendering for the redacted Studio projections only."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path

from .contracts import Invalid
from .reports import STATUSES, guidance, plural

GREEN = "#006757"
NAVY = "#132E30"
DIM = "#496360"
RULE = "#CCDCD8"
MINT = "#E8F6F1"
LIGHT = "#F5F9F8"
RED = "#A33528"
AMBER = "#834D0A"
STATUS = {"pass": GREEN, "fail": RED, "blocked": AMBER, "incomplete": AMBER}
RATE = "{:.1f}%"


def _pdf():
    try:
        import reportlab
        from reportlab.pdfgen.canvas import Canvas
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
    except ImportError as exc:
        raise Invalid("install reportlab to use --pdf") from exc
    fonts = Path(reportlab.__file__).resolve().parent / "fonts"
    for name, file in (("StudioVera", "Vera.ttf"), ("StudioVeraBold", "VeraBd.ttf")):
        path = fonts / file
        if not path.is_file():
            raise Invalid("this reportlab installation lacks its Vera fonts")
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(path)))
    buffer = BytesIO()
    canvas = Canvas(buffer, pagesize=(595, 842), pageCompression=1, invariant=1, lang="en")
    canvas.setTitle("Veritas Studio | Redacted evaluation")
    canvas.setAuthor("Veritas Table Bench")
    canvas.setCreator("Veritas Studio")
    return buffer, canvas


def _drawing(page):
    def bar(x, y, w, h, color):
        page.setFillColor(color)
        page.rect(x, 842-y-h, w, h, stroke=0, fill=1)

    def label(x, y, s, size=10, color=NAVY, bold=False, width=None):
        font = "StudioVeraBold" if bold else "StudioVera"
        s = str(s)
        if width and page.stringWidth(s, font, size) > width:
            size *= width / page.stringWidth(s, font, size)
            if size < 7:
                raise Invalid("report label exceeded printable space")
        page.setFont(font, size)
        page.setFillColor(color)
        page.drawString(x, 842-y, s)

    return bar, label


def _page(canvas, n, pages, total, title, caption):
    bar, label = _drawing(canvas)
    bar(0, 0, 595, 6, GREEN)
    bar(36, 31, 25, 25, GREEN)
    for i, size in enumerate((16, 11, 6)):
        bar(41+i*6, 36, 3.4, size, "#FFFFFF")
    label(72, 49, "Veritas Studio", 15, NAVY, True)
    label(432, 46, "REDACTED REPORT", 9.2, GREEN, True)
    bar(36, 71, 523, 1, RULE)
    label(36, 109, title, 23, NAVY, True, 523)
    label(36, 130, caption, 10.4, DIM, False, 523)
    bar(36, 772, 523, 1, RULE)
    label(36, 791, "Tables, answers, identifiers and prompts omitted. Row numbers refer to the private review.", 9.4, DIM)
    label(36, 811, "VERITAS TABLE BENCH", 8.3, GREEN, True)
    label(453, 811, f"{total} {plural(total)}   /   {n} of {pages}", 9, DIM, True, 106)
    return bar, label


def _pages(data, pair):
    buffer, canvas = _pdf()
    total = data["total"]
    batch = 19 if pair else 21
    pages = (total+batch-1)//batch
    for p in range(pages):
        if pair:
            title = {"model": "Two model configurations", "instruction": "Two instructions",
                     "repeat": "Repeated measurement"}[data["axis"]]
            origin = ("Scripted examples" if data["left"]["rows"][0]["origin"] == "scripted"
                      else "Recorded model replies")
            caption = (f"{origin}   /   {total} assigned {plural(total)}   /   Attempts per side  "
                       f"{data['repeats']}   /   First attempts scored")
        else:
            title = "Assessment overview"
            caption = (f"{total} {plural(total)}   /   {data['scored']} graded   /   "
                       "Missing evidence and blocked tasks are kept separate")
        bar, label = _page(canvas, p+1, pages, total, title, caption)
        if pair:
            for i, side in enumerate(("left", "right")):
                x = 36 + i*267
                row = data[side]
                cnt = row["counts"]
                bar(x, 153, 256, 83, MINT if i == 0 else LIGHT)
                label(x+12, 173, "A" if not i else "B", 11, GREEN, True)
                label(x+34, 190, f"{cnt['pass']} / {total} passed", 16, NAVY, True)
                a, b = [RATE.format(v/100) for v in row["wilson95_bp"]]
                label(x+12, 211, f"95% Wilson interval  {a} - {b}", 9.5, DIM)
                label(x+12, 226, f"{cnt['fail']} failed, {total-row['scored']} ungraded", 9.5, DIM)
            cross = data["paired"]
            label(36, 258, (f"Both passed  {cross['both']}     A only  {cross['left_only']}     "
                            f"B only  {cross['right_only']}     Neither  {cross['neither']}     "
                            f"Ungraded pairs  {cross['ungraded']}"), 10, NAVY, True, 523)
            label(36, 275, "Intervals describe sample size. Related cases can make these estimates optimistic.", 9.2, DIM)
            y = 294
            columns = [(44, "Case"), (82, "A"), (151, "First issue / step"), (324, "B"), (392, "First issue / step")]
        else:
            for i, status in enumerate(STATUSES):
                x = 36 + i*132
                bar(x, 153, 127, 66, MINT if i == 0 else LIGHT)
                label(x+12, 173, status.upper(), 9.2, STATUS[status], True)
                label(x+12, 206, data["counts"][status], 22, NAVY, True)
            label(36, 241, "Replay checks an existing record. Scripted inputs are demonstrations.", 9.5, DIM)
            y = 258
            columns = [(44, "Case"), (83, "Source"), (144, "Mode"), (201, "Result"), (269, "Step"),
                       (314, "First issue"), (519, "Gaps")]
        bar(36, y, 523, 24, NAVY)
        for x, name in columns:
            label(x, y+16, name, 9.2, "#FFFFFF", True)
        y += 24
        for index in range(p*batch, min((p+1)*batch, total)):
            if index % 2:
                bar(36, y, 523, 22, LIGHT)
            label(44, y+15, index+1, 9.4, DIM)
            if pair:
                for k, side in enumerate(("left", "right")):
                    r = data[side]["rows"][index]
                    reason = f"{r['first'].replace('_',' ')} / {r['step']}" if r["first"] else "-"
                    label(columns[1+k*2][0], y+15, r["status"], 9.4, STATUS[r["status"]], True, 63)
                    label(columns[2+k*2][0], y+15, reason, 9.3, width=158)
            else:
                r = data["rows"][index]
                label(83, y+15, r["origin"], 9.3, width=56)
                label(144, y+15, r["mode"], 9.3)
                label(201, y+15, r["status"], 9.3, STATUS[r["status"]], True)
                label(269, y+15, r["step"] or "-", 9.3)
                label(314, y+15, (r["first"] or "-").replace("_", " "), 9.3, width=196)
                label(519, y+15, r["gaps"], 9.3)
            y += 22
        bar(36, y, 523, 1, RULE)
        if total == 1:
            from reportlab.lib.utils import simpleSplit
            rows = [data[k]["rows"][0] for k in ("left", "right")] if pair else [data["rows"][0]]
            for i, row in enumerate(rows):
                y += 26
                bar(36, y, 523, 115, LIGHT)
                bar(36, y, 3, 115, STATUS[row["status"]])
                head = "What to check" if not pair else ("A" if i == 0 else "B") + "   /   " + row["status"]
                label(52, y+23, head, 12, NAVY, True)
                yn = lambda flag: "-" if flag is None else "yes" if flag else "no"
                if "citations_ok" in row:
                    detail = (f"Value correct  {yn(row['value_ok'])}      Unit correct  {yn(row['unit_ok'])}      "
                              f"Citations correct  {yn(row['citations_ok'])}")
                else:
                    detail = (f"Write attempts  {row['attempts']}      Successful  {row['writes']}      "
                              f"Final state correct  {yn(row['state_ok'])}")
                label(52, y+45, detail, 9.5, DIM, False, 487)
                for j, line in enumerate(simpleSplit(guidance(row), "StudioVera", 10.4, 480)):
                    label(52, y+70+15*j, line, 10.4)
                y += 115
            label(36, y+29, 'A dash means that the check could not be decided from the record.', 9.4, DIM)
        canvas.showPage()
    canvas.save()
    return buffer.getvalue()


def print_summary(summary):
    return _pages(summary, False)


def print_comparison(report):
    return _pages(report, True)
