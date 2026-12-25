"""Explicit CSV import settings. A suite always contains canonical UTF-8 CSV."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from .data import FIELDS, _text, validate_rows

DELIMITERS = {"comma": ",", "semicolon": ";", "tab": "\t"}
ENCODINGS = {"utf-8": "utf-8-sig", "cp1250": "cp1250"}


@dataclass(frozen=True)
class CsvFormat:
    delimiter: str = "comma"
    encoding: str = "utf-8"
    decimal_comma: bool = False
    columns: tuple[str, ...] | None = None

    def _positions(self, header: list[str] | None, path: Path) -> list[int]:
        if self.columns is None:
            if header != FIELDS:
                raise ValueError(f"{path}: expected columns {FIELDS}, or specify --columns")
            return list(range(len(FIELDS)))
        if len(self.columns) != len(FIELDS) or len(set(self.columns)) != len(FIELDS):
            raise ValueError("--columns requires four different names in ID, label, value, unit order")
        if not header or not all(_text(v) for v in header) or len(set(header)) != len(header):
            raise ValueError(f"{path}: expected unique, nonempty column names")
        for name in self.columns:
            if name not in header:
                raise ValueError(f"{path}: requested column {name!r} is missing")
        return [header.index(name) for name in self.columns]

    def read(self, path: Path) -> list[dict[str, str]]:
        if self.delimiter not in DELIMITERS or self.encoding not in ENCODINGS:
            raise ValueError("unsupported CSV delimiter or encoding")
        try:
            with path.open(encoding=ENCODINGS[self.encoding], newline="") as stream:
                reader = csv.reader(stream, delimiter=DELIMITERS[self.delimiter], strict=True)
                header = next(reader, None)
                positions = self._positions(header, path)

                def rows():
                    for number, row in enumerate(reader, 2):
                        if len(row) != len(header):
                            raise ValueError(f"{path}:{number}: expected {len(header)} columns")
                        cells = [row[i] for i in positions]
                        if self.decimal_comma:
                            if "." in cells[2]:
                                raise ValueError(f"{path}:{number}: expected a decimal comma, found a dot")
                            cells[2] = cells[2].replace(",", ".")
                        yield cells

                return validate_rows(rows(), str(path))
        except UnicodeDecodeError as exc:
            raise ValueError(f"{path}: invalid {self.encoding} input, check --encoding") from exc
        except csv.Error as exc:
            raise ValueError(f"{path}: invalid CSV record near line {reader.line_num}: {exc}") from exc


def document_names(count: int) -> list[str]:
    if count == 1:
        return ["custom"]
    width = max(2, len(str(count)))
    return [f"table-{i:0{width}d}" for i in range(1, count+1)]


def check_for_generation(rows: list[dict], origin: str) -> None:
    if len(rows) < 2:
        raise ValueError(f"{origin}: need at least two rows to generate conflicts")
    if any(any(c in row["label"] for c in '"„“”') for row in rows):
        raise ValueError(f"{origin}: labels for generated questions cannot contain double quotation marks")


def import_documents(tables: list[Path], *, sheet: str | None,
                     csv_format: CsvFormat, automatic: bool = True) -> dict[str, list[dict]]:
    """Read each source once, assigning portable document names in input order."""
    if not tables:
        raise ValueError("select at least one table")
    extensions = {p.suffix.casefold() for p in tables}
    if extensions & {".xls", ".xlsm", ".xlsb", ".ods"}:
        raise ValueError("save your table as .xlsx or CSV before importing")
    if sheet is not None and ".xlsx" not in extensions:
        raise ValueError("--sheet requires an .xlsx workbook")
    if extensions == {".xlsx"} and csv_format != CsvFormat():
        raise ValueError("CSV import options require a CSV input")

    documents = {}
    for doc, path in zip(document_names(len(tables)), tables, strict=True):
        if path.suffix.casefold() == ".xlsx":
            from .workbook import read_workbook

            rows = read_workbook(path, sheet=sheet)
        else:
            rows = csv_format.read(path)
        if automatic:
            check_for_generation(rows, str(path))
        documents[doc] = rows
    return documents
