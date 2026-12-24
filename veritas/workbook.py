"""Read a small trusted .xlsx table without evaluating formulas or rounding data.

Use text for IDs, labels, units and exact decimal strings. Numeric values accept
General or a fixed pattern (0, 0.0, 0.00, ...), up to 15 significant digits.
For fixed patterns the value must fit exactly. Text preserves trailing zeros.
Only escaped literal _xHHHH_ strings are unambiguous. For other Excel escape
sequences use CSV to avoid changing the source text.
"""

from __future__ import annotations

from contextlib import closing
from decimal import Decimal
from pathlib import Path
import re
from xml.etree.ElementTree import fromstring, iterparse
from zipfile import ZipFile

from .data import FIELDS, validate_rows

_MAX_ROWS = 10_000
_MAX_BYTES = 32 * 1024 * 1024
_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_ESCAPE = re.compile(r"_x005[Ff](_x[0-9A-Fa-f]{4}_)|_x[0-9A-Fa-f]{4}_")


def _raw_text(element) -> str:
    """Concatenate plain text or rich text runs, excluding phonetic hints."""
    plain = element.findtext(_NS + "t")
    if plain is not None:
        return plain
    return "".join(run.findtext(_NS + "t", "") for run in element.iterfind(_NS + "r"))


def _shared_strings(archive: ZipFile) -> list[str]:
    # openpyxl 3.1.5 removes every 'x005F_' from shared strings, even if it
    # isn't part of an escape. Use the original XML for shared and inline text.
    from openpyxl.xml.constants import ARC_CONTENT_TYPES, SHARED_STRINGS

    manifest = fromstring(archive.read(ARC_CONTENT_TYPES))
    parts = [part.attrib["PartName"].lstrip("/") for part in manifest
             if part.get("ContentType") == SHARED_STRINGS]
    if not parts:
        return []
    if len(parts) != 1:
        raise ValueError("ambiguous shared string table, use CSV")
    strings = []
    with archive.open(parts[0]) as source:
        for _, element in iterparse(source):
            if element.tag == _NS + "si":
                strings.append(_raw_text(element))
                element.clear()
    return strings


def _decode(text: str, ref: str) -> str:
    def unescape(match):
        # A writer escapes a literal _x0041_ as _x005F_x0041_. Decode
        # exactly once so the result stays literal and never becomes 'A'.
        if match[1] is None:
            raise ValueError(f"{ref}: ambiguous Excel text escape, use CSV")
        return match[1]

    return _ESCAPE.sub(unescape, text)


def _hidden(element, size: str) -> bool:
    return element.get("hidden") in ("1", "true") or Decimal(element.get(size, "1")) <= 0


def _inspect(ws, shared: list[str]) -> tuple[int, dict[str, str]]:
    """Inspect metadata omitted by read-only mode and retain cell literals.

    openpyxl converts numeric cells to Python floats before exposing them.
    Check the actual XML, including cells outside stale worksheet dimensions.
    The private source accessor is isolated here for the pinned openpyxl version.
    """
    from openpyxl.utils.cell import coordinate_to_tuple, range_boundaries

    last = previous = 0
    literals = {}
    hidden = merged = _MAX_ROWS + 2
    with ws._get_source() as source:
        for _, element in iterparse(source):
            if element.tag == _NS + "sheetFormatPr":
                if element.get("zeroHeight") in ("1", "true"):
                    raise ValueError("worksheet has hidden rows by default")
            elif element.tag == _NS + "col":
                if int(element.attrib["min"]) <= 4 and _hidden(element, "width"):
                    raise ValueError("hidden column in A:D")
            elif element.tag == _NS + "mergeCell":
                col, row, _, _ = range_boundaries(element.attrib["ref"])
                if col <= 4:
                    merged = min(merged, row)
            elif element.tag == _NS + "row":
                row = int(element.attrib["r"])
                if row <= previous:
                    raise ValueError("invalid or duplicate row number")
                previous = row
                if _hidden(element, "ht"):
                    hidden = min(hidden, row)
                seen = set()
                for cell in element.iterfind(_NS + "c"):
                    ref = cell.attrib["r"]
                    index, col = coordinate_to_tuple(ref)
                    if index != row or col in seen:
                        raise ValueError(f"{ref}: inconsistent or duplicate cell")
                    seen.add(col)
                    if cell.find(_NS + "f") is not None:
                        raise ValueError(f"{ref}: formulas are not allowed")
                    literal = cell.findtext(_NS + "v")
                    inline = cell.find(_NS + "is")
                    if not literal and inline is None:
                        continue  # style only
                    if col > 4:
                        raise ValueError(f"{ref}: unexpected data outside A:D")
                    if row > _MAX_ROWS + 1:
                        raise ValueError(f"expected at most {_MAX_ROWS} data rows")
                    last = row
                    kind = cell.get("t", "n")
                    if kind == "s":
                        if not re.fullmatch(r"[0-9]+", literal) or int(literal) >= len(shared):
                            raise ValueError(f"{ref}: invalid shared string index")
                        literal = shared[int(literal)]
                    elif kind == "inlineStr":
                        literal = _raw_text(inline)
                    literals[ref] = literal
                element.clear()
    if hidden <= last:
        raise ValueError(f"hidden row {hidden}")
    if merged <= last:
        raise ValueError(f"merged cells in row {merged}")
    return last, literals


def _number(cell, literal: str) -> str:
    number = Decimal(literal)
    if (not number.is_finite() or not -307 <= number.adjusted() <= 307
            or len(number.as_tuple().digits) > 15
            or number != Decimal(str(cell.value))):
        raise ValueError(f"{cell.coordinate}: unsupported numeric precision, use text")
    pattern = cell.number_format
    if pattern == "General":
        return format(number, "f")
    if not re.fullmatch(r"0(?:\.0{1,30})?", pattern):
        raise ValueError(f"{cell.coordinate}: unsupported number format, use General or text")
    result = format(number, f".{pattern.count('0') - 1}f")
    if Decimal(result) != number:
        raise ValueError(f"{cell.coordinate}: number format would round the value")
    return result


def _text(cell, literals: dict[str, str]) -> str:
    if cell.value is None:
        return ""  # the shared validator reports missing fields and interior gaps
    if cell.data_type == "s" and isinstance(cell.value, str):
        text = _decode(literals[cell.coordinate], cell.coordinate)
        if text.startswith("="):
            raise ValueError(f"{cell.coordinate}: formula-like text is not allowed")
        return text
    if cell.column == 3 and cell.data_type == "n":
        return _number(cell, literals[cell.coordinate])
    expected = "text or a plain number" if cell.column == 3 else "text"
    raise ValueError(f"{cell.coordinate}: expected {expected}")


def read_workbook(path: Path, sheet: str | None = None) -> list[dict[str, str]]:
    """Select one visible worksheet, validate the entire table and return rows."""
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise ValueError("XLSX import requires openpyxl==3.1.5") from exc

    path = Path(path)
    if path.suffix.lower() != ".xlsx":
        raise ValueError(f"{path}: expected an .xlsx file")
    try:
        with path.open("rb") as source:
            with ZipFile(source) as archive:
                if sum(member.file_size for member in archive.infolist()) > _MAX_BYTES:
                    raise ValueError("workbook exceeds 32 MiB uncompressed")
                shared = _shared_strings(archive)
            with closing(load_workbook(source, read_only=True, data_only=False,
                                       keep_links=False)) as book:
                matches = [ws for ws in book.worksheets if ws.sheet_state == "visible"
                           and (sheet is None or ws.title == sheet)]
                if len(matches) != 1:
                    if sheet is None:
                        raise ValueError("expected one visible worksheet, specify --sheet")
                    raise ValueError(f"no unique visible worksheet named {sheet!r}")
                ws = matches[0]
                last, literals = _inspect(ws, shared)
                cells = ws.iter_rows(min_row=1, max_row=max(last, 1), min_col=1, max_col=4)
                rows = ([_text(cell, literals) for cell in row] for row in cells)
                if next(rows, None) != FIELDS:
                    raise ValueError(f"expected columns {FIELDS} in A1:D1")
                return validate_rows(rows, ws.title)
    except Exception as exc:
        # ZIP, XML and workbook parsers raise several unrelated exception types.
        raise ValueError(f"{path}: XLSX import failed: {exc}") from exc
