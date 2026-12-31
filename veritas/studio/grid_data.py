"""Data-only exports for the controlled table interchange profile.

This profile deals with a fixed set of plain columns and exact text. It never
executes formulas, SQL supplied by a user, external relationships or macros.
"""

from __future__ import annotations

import csv
from contextlib import closing, contextmanager
from datetime import datetime
import io
from pathlib import Path
import sqlite3
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .contracts import MAX_ROWS, Invalid, canonical, check, fields, loads
from .sources import FIELDS, LINKS, parse_csv
from .tables import units

COLUMNS = {"facts": FIELDS, "mapping": LINKS}
SCHEMA = "veritas-grid-v1"
LIMIT = 8 * 1024 * 1024


def flat(table, rows):
    return [[item[k] if item[k] is not None else "" for k in COLUMNS[table]] for item in rows]


def checked(table, header, rows):
    check(type(header) is list and header == list(COLUMNS[table]), "wrong table header")
    check(type(rows) is list and 1 <= len(rows) <= MAX_ROWS, "unexpected row count")
    for record in rows:
        check(type(record) is list and len(record) == len(header), "unexpected cell count")
        check(all(type(s) is str and len(s) <= 8192 for s in record), "expected cells stored as text")
    return rows


def _csv(table, rows):
    # A CSV opened by spreadsheet software can otherwise run untrusted expressions.
    for record in rows:
        for column, value in zip(COLUMNS[table], record, strict=True):
            if column == "value":
                if value:
                    units(value)
            else:
                check(not value.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")),
                      "potential spreadsheet formula in text column")
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\r\n")
    writer.writerow(COLUMNS[table])
    writer.writerows(rows)
    return out.getvalue().encode()


def _json(table, rows):
    return canonical(dict(schema=SCHEMA, table=table, columns=list(COLUMNS[table]), rows=rows)) + b"\n"


def _sql(table):
    check(table in COLUMNS, "unexpected SQL table")
    names = ", ".join(f'"{name}" TEXT NOT NULL' for name in COLUMNS[table])
    return f'CREATE TABLE "{table}" ({names})'


@contextmanager
def _connection(raw=None):
    """Use a private scratch file for compatibility with Python 3.10."""
    with tempfile.TemporaryDirectory() as root:
        path = Path(root) / "grid.db"
        if raw is not None:
            check(raw[:16] == b"SQLite format 3\x00", "expected a SQLite file")
            path.write_bytes(raw)
            db = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)
        else:
            db = sqlite3.connect(path)
        with closing(db):
            db.execute("PRAGMA trusted_schema = OFF")
            db.execute("PRAGMA temp_store = MEMORY")
            if raw is not None:
                db.execute("PRAGMA query_only = ON")
                if hasattr(db, "setlimit"):
                    db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 131072)
                db.set_progress_handler(lambda: 1, 200000)
            yield db, path


def _sqlite(table, rows):
    with _connection() as (db, path):
        db.execute(_sql(table))
        args = ",".join(["?"] * len(COLUMNS[table]))
        db.executemany(f'INSERT INTO "{table}" VALUES ({args})', rows)
        db.commit()
        return path.read_bytes()


def _read_sqlite(table, raw):
    with _connection(raw) as (db, _):
        objects = db.execute("SELECT type, name, sql FROM sqlite_master LIMIT 2").fetchall()
        check(objects == [("table", table, _sql(table))], "unsupported database schema")
        rows = [list(row) for row in db.execute(f'SELECT * FROM "{table}" ORDER BY rowid LIMIT 257')]
    return checked(table, list(COLUMNS[table]), rows)


def _excel_module():
    try:
        import openpyxl
        return openpyxl
    except ImportError as exc:
        raise Invalid("XLSX needs the optional openpyxl package") from exc


def _fixed_zip(raw):
    out = io.BytesIO()
    with ZipFile(raw) as src, ZipFile(out, "w", compression=ZIP_DEFLATED) as dest:
        for name in sorted(src.namelist()):
            data = src.read(name)
            if name == "docProps/core.xml":
                # openpyxl refreshes the modification timestamp as part of save().
                import re
                data = re.sub(rb"(<dcterms:modified[^>]*>)[^<]+", rb"\g<1>2000-01-01T00:00:00Z", data)
            item = ZipInfo(name, (2000, 1, 1, 0, 0, 0))
            item.compress_type = ZIP_DEFLATED
            dest.writestr(item, data)
    return out.getvalue()


def _xlsx(table, rows):
    excel = _excel_module()
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    book = excel.Workbook()
    book.properties.creator = "Veritas Studio"
    book.properties.created = book.properties.modified = datetime(2000, 1, 1)
    ws = book.active
    ws.title = table
    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False
    for i, record in enumerate([COLUMNS[table], *rows], 1):
        ws.row_dimensions[i].height = 25 if i > 1 else 30
        for j, value in enumerate(record, 1):
            cell = ws.cell(i, j)
            cell.value = value
            cell.data_type = "s"
            cell.number_format = "@"
            cell.alignment = Alignment(vertical="center", horizontal="left", indent=1)
            cell.font = Font(name="Calibri", bold=i == 1, size=11,
                             color="FFFFFF" if i == 1 else "173734")
            fill = "0B6253" if i == 1 else ("EFF7F3" if i % 2 == 0 else "FFFFFF")
            cell.fill = PatternFill("solid", fgColor=fill)
    for i, key in enumerate(COLUMNS[table], 1):
        width = max(len(key), max(len(r[i-1]) for r in rows))
        ws.column_dimensions[get_column_letter(i)].width = min(90, max(16, 5 + width * 1.4))
    ws.auto_filter.ref = ws.dimensions
    ws.print_title_rows = "1:1"
    ws.print_options.horizontalCentered = True
    buf = io.BytesIO()
    book.save(buf)
    book.close()
    return _fixed_zip(buf)


def _read_xlsx(table, raw):
    excel = _excel_module()
    with ZipFile(io.BytesIO(raw)) as z:
        names = z.namelist()
        check(1 <= len(names) <= 48 and len(names) == len(set(names)) and
              sum(i.file_size for i in z.infolist()) <= LIMIT, "oversized workbook")
        for item in z.infolist():
            name = item.filename.lower()
            check(name.endswith((".xml", ".rels")) and not name.startswith("/") and
                  ".." not in name.split("/") and not item.flag_bits & 1 and
                  not any(k in name for k in ("vba", "externallinks", "macrosheet", "drawings/",
                                               "customxml", "embeddings/", "connections", "comments")),
                  "workbook must be data only")
            data = z.read(item).decode("utf-8-sig").lower()
            check("<!" not in data and "\x00" not in data and "targetmode" not in data and
                  "macroenabled" not in data, "unsupported XML or external relationship")
    wb = excel.load_workbook(io.BytesIO(raw), read_only=False, data_only=False, keep_links=False)
    try:
        check(wb.sheetnames == [table], "one worksheet per grid required")
        ws = wb.active
        check(ws.sheet_state == "visible" and not ws.merged_cells.ranges and
              not any(r.hidden for r in ws.row_dimensions.values()) and
              not any(c.hidden for c in ws.column_dimensions.values()), "hidden or merged cells")
        check(ws.max_row <= MAX_ROWS+1 and ws.max_column == len(COLUMNS[table]), "wrong grid size")
        matrix = []
        for record in ws.iter_rows():
            check(all(cell.data_type in ("s", "inlineStr") or cell.value is None for cell in record),
                  "worksheet values must be plain text")
            matrix.append(["" if cell.value is None else cell.value for cell in record])
        return checked(table, matrix[0], matrix[1:])
    finally:
        wb.close()


def encode(kind, table, rows):
    check(table in COLUMNS, "unknown grid")
    checked(table, list(COLUMNS[table]), rows)
    encoders = dict(csv=_csv, json=_json, xlsx=_xlsx, sqlite=_sqlite)
    check(kind in encoders, "unsupported data format")
    data = encoders[kind](table, rows)
    check(0 < len(data) <= LIMIT, "encoded grid exceeds file limit")
    return data


def decode(kind, table, raw):
    check(type(raw) is bytes and 0 < len(raw) <= LIMIT and table in COLUMNS, "bad grid")
    if kind == "json":
        obj = loads(raw)
        fields(obj, "schema table columns rows")
        check(obj["schema"] == SCHEMA and obj["table"] == table, "wrong JSON grid")
        return checked(table, obj["columns"], obj["rows"])
    if kind == "csv":
        result = parse_csv(raw, ",")
        return checked(table, result["headers"], result["records"])
    if kind == "xlsx":
        return _read_xlsx(table, raw)
    if kind == "sqlite":
        return _read_sqlite(table, raw)
    raise Invalid("unsupported data format")
