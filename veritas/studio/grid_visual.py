"""A visible, fixed-layout table profile. No embedded data or OCR answer corrections."""
from __future__ import annotations

from collections import defaultdict
from io import BytesIO
import os
from pathlib import Path
import shutil
import subprocess
import unicodedata

from .contracts import Invalid, check
from .grid_data import COLUMNS, LIMIT, checked

WIDTH = 840
START = 30
TOP = 82
STEP = 36
FOOT = 42
SCALE = 3
PER_PAGE = 16
WIDTHS = {"facts": (123, 242, 160, 119, 136), "mapping": (180, 218, 382)}
INK, TEAL, MUTED = "#122e30", "#075c50", "#405858"
PAPER, STRIPE, HEAD, RULE = "#ffffff", "#f2f7f5", "#d9eee6", "#d3e2dd"


class OpticalError(Invalid):
    """Image is present but its characters or structure could not be read reliably."""


def height(n):
    return TOP + (n+1)*STEP + FOOT


def count(size, scale):
    n = (size[1] // scale - TOP - FOOT) // STEP - 1
    check((WIDTH*scale, height(n)*scale) == size and 1 <= n <= PER_PAGE, "wrong visible grid geometry")
    return n


def bounds(table, i, j, scale=1):
    widths = WIDTHS[table]
    x = START + sum(widths[:j])
    y = TOP + i * STEP
    return tuple(n*scale for n in (x, y, x + widths[j], y + STEP))


def font_file(bold=False):
    candidates = []
    supplied = os.environ.get("VERITAS_FONT_DIR")
    if supplied:
        candidates.append(Path(supplied))
    candidates += [Path("/usr/share/fonts/truetype/dejavu"), Path("/usr/local/share/fonts"),
                   Path.home()/".fonts", Path("C:/Windows/Fonts")]
    filenames = ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSansMono-Bold.ttf")
    for base in candidates:
        file = base / filenames[int(bold)]
        if file.is_file():
            return file
    raise Invalid("install DejaVu Sans or set VERITAS_FONT_DIR")


def layout(table, rows, page, pages):
    """Positions are measured from the top left in points, independent of the output renderer."""
    checked(table, list(COLUMNS[table]), rows)
    check(1 <= len(rows) <= PER_PAGE, "too many visible rows")
    h = height(len(rows))
    rects = [(0, 0, WIDTH, h, PAPER), (START, 18, 5, 47, TEAL)]
    labels = [(45, 28, "VERITAS   /   TABLE STUDIO", 10, True, TEAL, 400),
              (45, 57, "Source rows" if table == "facts" else "Name mapping", 21, True, INK, 450),
              (677, 54, f"Sheet {page} / {pages}", 12, False, MUTED, 125),
              (START, h-16, "Empty cells have no recorded value.", 10, False, MUTED, 600),
              (674, h-16, "Grid profile 1", 10, False, MUTED, 125)]
    header = [s.upper() for s in COLUMNS[table]]
    for i, record in enumerate([header, *rows]):
        y = TOP + i*STEP
        rects.append((START, y, WIDTH-2*START, STEP, HEAD if i == 0 else STRIPE if i % 2 == 0 else PAPER))
        rects.append((START, y+STEP-1, WIDTH-2*START, 1, RULE))
        for j, value in enumerate(record):
            check(not any(unicodedata.category(c).startswith("C") or
                          unicodedata.bidirectional(c) in ("R", "AL", "AN") for c in value),
                  "unsupported text direction or invisible glyph")
            a, b, x, _ = bounds(table, i, j)
            if value:
                face, size = (1, 12) if not i else ((2, 16) if j == 0 else (0, 14))
                labels.append((a+10, b+23, value, size, face, INK, x-a-20))
    return rects, labels


def _pdf(table, rows, page, pages):
    from reportlab.lib.colors import HexColor
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen.canvas import Canvas

    fonts = ("VGridRegular", "VGridBold", "VGridId")
    for bold, name in enumerate(fonts):
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(font_file(bold))))
    rects, labels = layout(table, rows, page, pages)
    out = BytesIO()
    h = height(len(rows))
    canvas = Canvas(out, pagesize=(WIDTH, h), invariant=1, pageCompression=1)
    canvas.setCreator("Veritas Studio")
    canvas.setTitle("Veritas Studio | " + table)
    for x, y, w, rh, color in rects:
        canvas.setFillColor(HexColor(color))
        canvas.rect(x, h-y-rh, w, rh, fill=1, stroke=0)
    for x, y, s, size, bold, color, max_width in labels:
        name = fonts[bold]
        face = pdfmetrics.getFont(name).face
        check(all(ord(c) in face.charToGlyph for c in s), "missing glyph")
        while size >= 8 and pdfmetrics.stringWidth(s, name, size) > max_width:
            size -= 1
        check(size >= 8, "cell too wide for PDF layout")
        canvas.setFont(name, size)
        canvas.setFillColor(HexColor(color))
        canvas.drawString(x, h-y, s)
    canvas.showPage()
    canvas.save()
    return out.getvalue()


def _png(table, rows, page, pages):
    from PIL import Image, ImageDraw, ImageFont
    from fontTools.ttLib import TTFont

    rects, labels = layout(table, rows, page, pages)
    paths = [font_file(i) for i in range(3)]
    glyphs = []
    for path in paths:
        with TTFont(path) as tt:
            glyphs.append(set(tt.getBestCmap()))
    fonts = {}
    out = BytesIO()
    img = Image.new("RGB", (WIDTH*SCALE, height(len(rows))*SCALE), PAPER)
    draw = ImageDraw.Draw(img)
    for x, y, w, h, color in rects:
        draw.rectangle((x*SCALE, y*SCALE, (x+w)*SCALE-1, (y+h)*SCALE-1), fill=color)
    for x, y, s, size, bold, color, max_width in labels:
        check(all(ord(c) in glyphs[bold] for c in s), "missing glyph")
        while size >= 8:
            if (size, bold) not in fonts:
                fonts[size, bold] = ImageFont.truetype(str(paths[bold]), size*SCALE)
            font = fonts[size, bold]
            if draw.textlength(s, font=font) <= max_width*SCALE:
                break
            size -= 1
        check(size >= 8, "cell too wide for image layout")
        draw.text((x*SCALE, y*SCALE), s, fill=color, font=font, anchor="ls")
    img.save(out, format="PNG")
    return out.getvalue()


def encode(kind, table, rows, page=1, pages=1):
    check(kind in ("png", "pdf") and table in COLUMNS, "unexpected visual source")
    try:
        data = (_pdf if kind == "pdf" else _png)(table, rows, page, pages)
    except ImportError as exc:
        raise Invalid("install the visual table extras") from exc
    check(len(data) <= LIMIT, "visible table too large")
    return data


def _read_pdf(table, raw):
    import pdfplumber

    with pdfplumber.open(BytesIO(raw)) as doc:
        check(len(doc.pages) == 1, "one sheet per file")
        page = doc.pages[0]
        n = count((page.width, page.height), 1)
        check(not page.images and not page.annots and page.rotation == 0, "unsupported visual contents")
        cells = defaultdict(list)
        for obj in page.chars:
            y = (obj["top"] + obj["bottom"]) / 2
            if y < TOP or y >= TOP + STEP*(n+1):
                continue
            i = int((y-TOP)//STEP)
            j = next((col for col in range(len(COLUMNS[table]))
                      if bounds(table, i, col)[0] <= obj["x0"] and
                      obj["x1"] <= bounds(table, i, col)[2]), None)
            check(j is not None and obj["upright"] and 7 <= obj["size"] <= 16.01, "outside grid")
            cells[i, j].append(obj)
        matrix = []
        for i in range(n+1):
            values = []
            for j in range(len(COLUMNS[table])):
                atoms = sorted(cells[i, j], key=lambda item: item["x0"])
                check(all(a["x1"] <= b["x0"] + 0.1 for a, b in zip(atoms, atoms[1:])), "overlapping glyphs")
                values.append("".join(item["text"] for item in atoms))
            matrix.append(values)
    check(matrix[0] == [s.upper() for s in COLUMNS[table]], "wrong PDF headers")
    return checked(table, list(COLUMNS[table]), matrix[1:])


def _recognize(images):
    """Tesseract receives only pixels. A multi-page TIFF preserves cell boundaries."""
    exe = shutil.which("tesseract")
    if not exe:
        raise OpticalError("local Tesseract required")
    if not images:
        return []
    buffer = BytesIO()
    images[0].save(buffer, format="TIFF", save_all=True, append_images=images[1:], compression="tiff_deflate")
    try:
        run = subprocess.run([exe, "stdin", "stdout", "-l", "eng", "--psm", "7", "--dpi", "216"],
                             input=buffer.getvalue(), capture_output=True, check=True, timeout=60,
                             env={**os.environ, "OMP_THREAD_LIMIT": "1"})
        result = run.stdout.decode("utf-8").split("\f")
    except (OSError, UnicodeError, subprocess.SubprocessError) as exc:
        raise OpticalError("OCR did not complete") from exc
    if result and not result[-1]:
        result.pop()
    if len(result) != len(images):
        raise OpticalError("unreadable cell boundaries")
    return [s.strip() for s in result]


def _read_png(table, raw):
    from PIL import Image, ImageOps

    with Image.open(BytesIO(raw), formats=("PNG",)) as image:
        n = count(image.size, SCALE)
        check(image.mode in ("L", "RGB") and not image.is_animated, "expected a flat image")
        image.load()
        grey = image.convert("L")
    matrix = [[""] * len(COLUMNS[table]) for _ in range(n+1)]
    positions, images = [], []
    for i in range(n+1):
        for j in range(len(COLUMNS[table])):
            a, b, x, y = bounds(table, i, j, SCALE)
            cell = grey.crop((a+3, b+4, x-3, y-6))
            mask = cell.point(lambda v: 255 if v < 160 else 0)
            content = mask.getbbox()
            if content:
                # The profile uses pale rules and a dark foreground. No source-specific substitutions.
                bw = cell.point(lambda v: 0 if v < 160 else 255).crop(content)
                images.append(ImageOps.expand(bw, border=24, fill=255))
                positions.append((i, j))
    for (i, j), value in zip(positions, _recognize(images), strict=True):
        if not value:
            raise OpticalError("empty OCR result for a visible cell")
        matrix[i][j] = value
    if matrix[0] != [s.upper() for s in COLUMNS[table]]:
        raise OpticalError("unrecognized table headers")
    return checked(table, list(COLUMNS[table]), matrix[1:])


def decode(kind, table, raw):
    check(kind in ("png", "pdf") and table in COLUMNS and 0 < len(raw) <= LIMIT, "bad visual input")
    return (_read_pdf if kind == "pdf" else _read_png)(table, raw)
