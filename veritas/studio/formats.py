"""Audit equivalent physical encodings before comparing or scoring a response."""

from __future__ import annotations

from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

from . import __version__, grid_data, grid_visual, tables
from .contracts import Invalid, canonical, check, digest
from .reference import verified

KINDS = ("csv", "xlsx", "pdf", "json", "sqlite", "png")
VISUAL = ("pdf", "png")
AUDIT = "veritas-extraction-v1"
SCHEMA = "veritas-format-matrix-v1"


def _spec(case, kind):
    check(kind in KINDS, "unknown format")
    for table, rows in (("facts", case["rows"]), ("mapping", case["links"])):
        if not rows:
            continue
        chunk = grid_visual.PER_PAGE if kind in VISUAL else len(rows)
        pages = (len(rows)+chunk-1)//chunk
        for offset in range(0, len(rows), chunk):
            page = offset//chunk+1
            base = f"{table}-{page:03d}" if pages > 1 else table
            yield f"{base}.{kind}", table, page, pages, offset, rows[offset:offset+chunk]


def export(case, kind):
    """Project only source facts. Never embed a private reference, question or raw workbook."""
    tables.validate(case)
    out = {}
    for name, table, page, pages, _, rows in _spec(case, kind):
        matrix = grid_data.flat(table, rows)
        if kind in VISUAL:
            out[name] = grid_visual.encode(kind, table, matrix, page, pages)
        else:
            out[name] = grid_data.encode(kind, table, matrix)
    return out


def load(case, kind, directory):
    """Read exactly the profile's expected files. Do not follow symlinks or open extra paths."""
    tables.validate(case)
    directory = Path(directory)
    check(not directory.is_symlink() and directory.is_dir(), "expected a grid directory")
    expected = {spec[0] for spec in _spec(case, kind)}
    check({p.name for p in directory.iterdir()} == expected, "wrong files for this grid")
    files = {}
    for name in sorted(expected):
        path = directory / name
        check(not path.is_symlink() and path.is_file(), "expected a regular file")
        with path.open("rb") as stream:
            files[name] = stream.read(grid_data.LIMIT+1)
        check(len(files[name]) <= grid_data.LIMIT, "grid file too large")
    return files


def _location(kind, table, i, j):
    if kind == "csv":
        return {"line": i+2, "column": j+1}
    if kind == "xlsx":
        return {"sheet": table, "cell": chr(65+j)+str(i+2)}
    if kind == "json":
        return {"pointer": f"/rows/{i}/{j}"}
    if kind == "sqlite":
        return {"table": table, "row": i+1, "column": grid_data.COLUMNS[table][j]}
    scale = grid_visual.SCALE if kind == "png" else 1
    return {"page": 1, "unit": "px" if kind == "png" else "pt",
            "box": list(grid_visual.bounds(table, i+1, j, scale))}


def _tools(kind):
    versions = {"studio": __version__, "python": sys.version.split()[0]}
    if kind == "sqlite":
        versions["sqlite"] = sqlite3.sqlite_version
    for package in {"xlsx": ("openpyxl",), "pdf": ("pdfplumber", "reportlab"),
                    "png": ("pillow", "fonttools")}.get(kind, ()):
        try:
            versions[package] = version(package)
        except PackageNotFoundError:
            versions[package] = "unavailable"
    if kind == "png":
        versions["ocr_language"] = "eng"
        versions["tesseract"] = "unavailable"
        if exe := shutil.which("tesseract"):
            try:
                output = subprocess.run([exe, "--version"], check=True, capture_output=True,
                                        timeout=5).stdout.decode(errors="replace").splitlines()
                if output:
                    versions["tesseract"] = output[0][:80]
            except (OSError, subprocess.SubprocessError):
                pass
    return versions


def _hashes(files):
    return {name: sha256(data).hexdigest() for name, data in files.items()}


def _start(case, kind):
    return dict(schema=AUDIT, format=kind, profile="grid-v1", case_sha256=digest(case), tools=_tools(kind),
                files={}, comparable=False, source_known=False, stage="read", problem=None, cells=[],
                differences=[], extracted_sha256=None, matched=0, expected_cells=sum(
                    len(rows)*len(grid_data.COLUMNS[table]) for _, table, _, _, _, rows in _spec(case, kind)))


def _convert(table, observed):
    names = grid_data.COLUMNS[table]
    out = []
    for record in observed:
        r = dict(zip(names, record, strict=True))
        if table == "facts":
            r["value"] = r["value"] or None
            r["group"] = r["group"] or None
        out.append(r)
    return out


def _read(case, kind, files, known, audit):
    expected = {spec[0] for spec in _spec(case, kind)}
    check(type(files) is dict and set(files) == expected, "unexpected file set")
    check(all(type(v) is bytes and 0 < len(v) <= grid_data.LIMIT for v in files.values()),
          "invalid file size")
    audit["files"] = _hashes(files)
    audit["source_known"] = audit["files"] == known
    child = dict(case, rows=[], links=[])
    for name, table, _, _, offset, rows in _spec(case, kind):
        audit["stage"] = "read"
        if kind in VISUAL:
            matrix = grid_visual.decode(kind, table, files[name])
        else:
            matrix = grid_data.decode(kind, table, files[name])
        check(len(matrix) == len(rows), "wrong number of rows")
        audit["stage"] = "conversion"
        actual = _convert(table, matrix)
        child["rows" if table == "facts" else "links"].extend(actual)
        for i, (row, observed) in enumerate(zip(rows, actual, strict=True)):
            for j, field in enumerate(grid_data.COLUMNS[table]):
                cell_id = table + "/" + row["id"] + "/" + field
                item = dict(cell=cell_id, index=offset+i+1, file=name, location=_location(kind, table, i, j),
                            match=observed[field] == row[field])
                audit["cells"].append(item)
                if item["match"]:
                    audit["matched"] += 1
                else:
                    audit["differences"].append(dict(cell=cell_id, expected=row[field], actual=observed[field]))
    audit["extracted_sha256"] = digest(child)
    if audit["differences"] and kind == "png" and audit["source_known"]:
        audit.update(stage="ocr", problem="changed_visible_cells")
        return None
    # A perfectly legal source ID may be different from an ID in the original
    # citation policy. Check cell types first. Bind the policy only after equality.
    tables.validate(dict(child, allow=None, exclude=[]))
    audit["stage"] = "equivalence"
    if audit["differences"] or case != child:
        audit["problem"] = "different_cells_or_order"
        return None
    audit.update(stage="ready", comparable=True)
    return child


def audit(case, kind, files, *, known_hashes=None):
    """Check all cells including distractors. Never repair extracted values using the key."""
    tables.validate(case)
    record = _start(case, kind)
    try:
        _read(case, kind, files, known_hashes, record)
    except grid_visual.OpticalError:
        record.update(stage="ocr", problem="unreadable_image_text")
    except ImportError:
        record.update(stage="read", problem="missing_optional_dependency")
    except Exception as exc:
        # Distinguish invalid source inputs from internal errors. Third-party parsers
        # can expose file contents in their exceptions, so return only a stable code.
        module = type(exc).__module__.split(".")[0]
        if not isinstance(exc, (Invalid, ValueError, OSError, EOFError, sqlite3.Error)) and module not in (
                "openpyxl", "pdfminer", "pdfplumber", "zipfile", "PIL", "lxml", "xml", "zlib", "struct"):
            raise
        record["problem"] = "invalid_cell_values" if record["stage"] == "conversion" else "unreadable_source"
    canonical(record)
    return record


def check_response(case, kind, files, response, *, known_hashes=None):
    """A model grade is produced only for a valid case and an exactly equivalent projection."""
    record = audit(case, kind, files, known_hashes=known_hashes)
    key = verified(case)
    if not record["comparable"]:
        return dict(stage=record["stage"], extraction=record, result=None)
    if key["state"] != "ready":
        return dict(stage="task", extraction=record, result=None)
    return dict(stage="answer", extraction=record, result=tables.score(case, response))


def roundtrip(case, kind):
    """Attempt a new, visible rendering and a read from its actual bytes."""
    tables.validate(case)
    try:
        files = export(case, kind)
    except (Invalid, ImportError, OSError, sqlite3.Error):
        record = _start(case, kind)
        record.update(stage="export", problem="profile_not_available_or_not_representable")
        return {}, record
    return files, audit(case, kind, files, known_hashes=_hashes(files))


def summary(records):
    rows = []
    for item in records:
        check(item["schema"] == AUDIT and item["format"] in KINDS, "invalid audit")
        rows.append({k: item[k] for k in ("format", "comparable", "stage", "problem", "matched", "expected_cells")})
    check(bool(rows) and len({r["format"] for r in rows}) == len(rows), "choose each format once")
    check(len({r["case_sha256"] for r in records}) == 1, "comparison requires identical tasks")
    return dict(schema=SCHEMA, formats=len(rows), comparable=sum(r["comparable"] for r in rows), rows=rows)
