"""XLSX import tests. The core suite can run without openpyxl."""

from datetime import date, time
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from veritas.workbook import read_workbook

try:
    from openpyxl import Workbook
except ImportError:
    Workbook = None


@unittest.skipIf(Workbook is None, "optional openpyxl dependency not installed")
class WorkbookTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "table.xlsx"
        self.book = Workbook()
        self.addCleanup(self.book.close)
        self.ws = self.book.active
        self.ws.title = "Přehled"
        self.ws.append(["id", "label", "value", "unit"])
        self.ws.append(["001", "Jih", 19.9, "Kč"])
        self.ws.append(["002", "Sever", "-0.010", "m"])

    def read(self, sheet=None):
        self.book.save(self.path)
        return read_workbook(self.path, sheet)

    def test_exact_values_and_trailing_styles(self):
        self.ws["C2"].number_format = "0.00"
        self.ws["XFD1048576"].number_format = "0.0000"
        self.ws.row_dimensions[10].hidden = True
        self.ws.merge_cells("F5:G6")
        self.assertEqual(self.read(), [
            {"id": "001", "label": "Jih", "value": "19.90", "unit": "Kč"},
            {"id": "002", "label": "Sever", "value": "-0.010", "unit": "m"},
        ])

    def test_general_and_high_precision_text(self):
        for i, value in enumerate([0, 490, 690, 349, -1.25, 1e-7, "0.1234567890123456789"]):
            self.ws.append([f"ID{i}", f"Item {i}", value, "kg"])
        self.assertEqual([r["value"] for r in self.read()][2:],
                         ["0", "490", "690", "349", "-1.25", "0.0000001", "0.1234567890123456789"])

    def test_only_exact_visible_worksheet(self):
        other = self.book.create_sheet("Other")
        other["A1"] = "=1+2"
        with self.assertRaisesRegex(ValueError, "visible worksheet"):
            self.read()
        self.assertEqual(len(self.read("Přehled")), 2)
        for hidden in ["hidden", "veryHidden"]:
            other.sheet_state = hidden
            self.assertEqual(len(self.read()), 2)
            for name in ["Other", "přehled", ""]:
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, "visible"):
                    self.read(name)

    def test_invalid_cells(self):
        for ref, replacement in [("A1", "ID"), ("D1", None), ("E1", "more"), ("Z3", 0),
                                 ("A2", 1), ("B2", False), ("D3", 5), ("B2", "=ROW()"),
                                 ("C2", "=100+2"), ("C2", "#N/A"), ("C2", date(2026, 1, 2)),
                                 ("C2", time(1, 2)), ("C2", True), ("C2", 1234567890123456),
                                 ("C2", "1e2"), ("C2", "2,3"), ("A3", "001"),
                                 ("B3", "JIH"), ("B3", "North "), ("D3", None)]:
            cell = self.ws[ref]
            original = cell.value
            with self.subTest(ref=ref, value=replacement), self.assertRaises(ValueError):
                cell.value = replacement
                self.read()
            cell.value = original
            cell.number_format = "General"

    def test_formula_like_text(self):
        self.ws["B2"] = "=1+2"
        self.ws["B2"].data_type = "s"
        with self.assertRaisesRegex(ValueError, "formula-like"):
            self.read()

    def read_xml_id(self, xml, shared):
        """Insert A2 directly as inline or shared text, without a second writer."""
        self.book.save(self.path)
        with ZipFile(self.path) as archive:
            parts = {name: archive.read(name) for name in archive.namelist()}
        ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
        sheet = "xl/worksheets/sheet1.xml"
        root = ET.fromstring(parts[sheet])
        target = root.find(".//{%s}c[@r='A2']" % ns)
        target.clear()
        target.set("r", "A2")
        if shared:
            target.set("t", "s")
            ET.SubElement(target, f"{{{ns}}}v").text = "1"
            parts["xl/sharedStrings.xml"] = (
                f'<sst xmlns="{ns}"><si><t>unused</t></si><si>{xml}</si></sst>'
            ).encode()
            name = "[Content_Types].xml"
            parts[name] = parts[name].replace(
                b"</Types>", b'<Override PartName="/xl/sharedStrings.xml" ContentType="application/'
                b'vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/></Types>')
            name = "xl/_rels/workbook.xml.rels"
            parts[name] = parts[name].replace(
                b"</Relationships>", b'<Relationship Id="rIdStrings" Target="sharedStrings.xml" '
                b'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
                b'sharedStrings"/></Relationships>')
        else:
            target.set("t", "inlineStr")
            target.append(ET.fromstring(f'<is xmlns="{ns}">{xml}</is>'))
        parts[sheet] = ET.tostring(root)
        with ZipFile(self.path, "w") as archive:
            for name, data in parts.items():
                archive.writestr(name, data)
        return read_workbook(self.path)[0]["id"]

    def test_literal_ids_in_shared_and_inline_xml(self):
        for shared in (False, True):
            for xml, expected in [
                ("<t>Partx005F_01</t>", "Partx005F_01"),
                ("<t>x005F_</t>", "x005F_"),
                ("<t>_x005F_x0041_</t>", "_x0041_"),
                ("<t>_x005F_x005F_x0041_</t>", "_x005F_x0041_"),
                ("<t>_x005F_x000D__x005F_x000a_</t>", "_x000D__x000a_"),
                ("<r><t>Čaj &amp; </t></r><r><t>Partx005F_01</t></r>", "Čaj & Partx005F_01"),
            ]:
                with self.subTest(shared=shared, xml=xml):
                    self.assertEqual(self.read_xml_id(xml, shared), expected)

    def test_ambiguous_escapes_and_formula_prefixes(self):
        for shared in (False, True):
            for value in ("_x0041_", "A_x000D_B", "_x003d_1+2", "_x005F_", "_xD800_"):
                with self.subTest(shared=shared, value=value), self.assertRaisesRegex(
                        ValueError, "A2: ambiguous Excel text escape, use CSV"):
                    self.read_xml_id(f"<t>{value}</t>", shared)
            with self.assertRaisesRegex(ValueError, "formula-like"):
                self.read_xml_id("<r><t>&#x3d;</t></r><r><t>SUM(C1:C3)</t></r>", shared)

    def test_ambiguous_number_display(self):
        for pattern in ["0%", "0.00%", "0", "0.00E+00", "mm-dd-yy", "#,##0.00", ";;;"]:
            self.ws["C2"].number_format = pattern
            with self.subTest(pattern=pattern), self.assertRaises(ValueError):
                self.read()

    def test_hidden_rows_and_columns(self):
        self.ws.sheet_format.zeroHeight = True
        with self.assertRaisesRegex(ValueError, "hidden rows"):
            self.read()
        self.ws.sheet_format.zeroHeight = False
        for row in [1, 2, 3]:
            self.ws.row_dimensions[row].hidden = True
            with self.assertRaisesRegex(ValueError, "hidden row"):
                self.read()
            self.ws.row_dimensions[row].hidden = False
        self.ws.column_dimensions.group("B", "D", hidden=True)
        with self.assertRaisesRegex(ValueError, "hidden column"):
            self.read()

    def test_merges_and_gaps(self):
        self.ws.merge_cells("D2:E2")
        with self.assertRaisesRegex(ValueError, "merged"):
            self.read()
        self.ws.unmerge_cells("D2:E2")
        self.ws.insert_rows(3)
        with self.assertRaisesRegex(ValueError, "Přehled:3: malformed"):
            self.read()

    def test_stale_dimensions_and_numeric_roundtrip(self):
        self.book.save(self.path)
        with ZipFile(self.path) as archive:
            parts = {name: archive.read(name) for name in archive.namelist()}
        member = "xl/worksheets/sheet1.xml"
        for before, after, reason in [
            (b">19.9<", b">19.9000000000000001<", "precision"),
            (b"<v>19.9", b"<f>1+2</f><v>19.9", "formula"),
            (b'r="D3"', b'r="E3"', "outside A:D"),
        ]:
            with self.subTest(reason=reason):
                with ZipFile(self.path, "w") as archive:
                    for name, data in parts.items():
                        if name == member:
                            self.assertIn(before, data)
                            data = data.replace(before, after)
                        archive.writestr(name, data)
                with self.assertRaisesRegex(ValueError, reason):
                    read_workbook(self.path)

    def test_empty_or_oversized(self):
        self.ws.delete_rows(2, 2)
        with self.assertRaisesRegex(ValueError, "no rows"):
            self.read()
        self.ws["A10002"] = "limit"
        with self.assertRaisesRegex(ValueError, "at most"):
            self.read()
        with patch("veritas.workbook._MAX_BYTES", 100), self.assertRaisesRegex(ValueError, "MiB"):
            self.read()

    def test_unreadable_workbook(self):
        for data in [b"not an Excel file", b"PK\\x05\\x06" + bytes(18)]:
            self.path.write_bytes(data)
            with self.assertRaisesRegex(ValueError, "XLSX import failed"):
                read_workbook(self.path)
        with self.assertRaisesRegex(ValueError, "xlsx"):
            read_workbook(self.path.with_suffix(".xls"))
