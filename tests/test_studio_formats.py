"""Interchange is an input check. A damaged cell never becomes an agent grade."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import BytesIO, StringIO
import importlib.util
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from veritas.studio import formats, grid_data, grid_visual, tables
from veritas.studio.cli import main
from veritas.studio.contracts import Invalid, digest, read, write

HAS_EXCEL = importlib.util.find_spec("openpyxl") is not None
HAS_PDF = (all(importlib.util.find_spec(k) for k in ("pdfplumber", "reportlab")) and
           Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf").exists())
HAS_PNG = (all(importlib.util.find_spec(k) for k in ("PIL", "fontTools")) and
           Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf").exists())


def sample(join=False, missing=True):
    rows = [tables.row("P1", "Aloe", "490", "CZK", "A"), tables.row("P2", "Aloe", "490", "CZK", "A"),
            tables.row("K8", "Aloe XL", "690", "CZK", "B"),
            tables.row("H7", "Mint", None if missing else "0", "CZK", "B")]
    if join:
        links = [dict(id="LA", key="A", label="North"), dict(id="LB", key="B", label="South")]
        return tables.task(rows, op="sum", selector="join", match="North", links=links)
    return tables.task(rows, selector="label", match="Aloe", proof="one", exclude=["P1"])


class Formats(unittest.TestCase):
    def verify_format(self, kind, join=True):
        case = sample(join)
        files, audit = formats.roundtrip(case, kind)
        self.assertEqual(audit["stage"], "ready", audit["problem"])
        self.assertEqual(audit["extracted_sha256"], digest(case))
        self.assertTrue(audit["comparable"] and audit["source_known"])
        self.assertEqual(audit["matched"], 26 if join else 20)
        self.assertEqual(len({x["cell"] for x in audit["cells"]}), audit["matched"])
        self.assertEqual(files, formats.export(case, kind))
        result = formats.check_response(case, kind, files, tables.response(case, tables.solution(case)))
        self.assertEqual((result["stage"], result["result"]["status"]), ("answer", "pass"))
        self.assertFalse(result["extraction"]["source_known"])
        return audit

    def test_equal_facts_stable_references(self):
        csv, document, sql = [self.verify_format(k) for k in ("csv", "json", "sqlite")]
        self.assertEqual([x["cell"] for x in csv["cells"]], [x["cell"] for x in sql["cells"]])
        self.assertEqual(csv["cells"][2]["location"], dict(line=2, column=3))
        self.assertEqual(document["cells"][2]["location"], dict(pointer="/rows/0/2"))
        self.assertEqual(sql["cells"][2]["location"], dict(table="facts", row=1, column="value"))
        self.assertEqual(formats.summary([csv, document, sql])["comparable"], 3)
        with self.assertRaises(Invalid):
            formats.summary([csv, csv])
        with self.assertRaises(Invalid):
            formats.summary([csv, self.verify_format("json", False)])

    def test_missing_is_not_zero_and_order_is_not_interchangeable(self):
        c = sample()
        valid = tables.response(c, tables.solution(c))
        for kind in ("csv", "json", "sqlite"):
            parts = formats.export(sample(missing=False), kind)
            record = formats.check_response(c, kind, parts, valid)
            self.assertEqual((record["result"], record["stage"]), (None, "equivalence"))
            difference = record["extraction"]["differences"]
            self.assertEqual(difference, [dict(cell="facts/H7/value", expected=None, actual="0")])
            renamed = deepcopy(c)
            renamed["rows"][0]["id"] = "Pl"
            renamed["exclude"] = ["Pl"]
            self.assertEqual(formats.audit(c, kind, formats.export(renamed, kind))["stage"], "equivalence")
            other = deepcopy(c)
            other["rows"].reverse()
            self.assertEqual(formats.audit(c, kind, formats.export(other, kind))["stage"], "equivalence")

    def test_read_conversion_task_and_response_are_separate(self):
        c = sample()
        src = formats.export(c, "csv")["facts.csv"]
        bad_answers = tables.response(c, dict(tables.solution(c), citations=["P1"]))
        for data, stage in ((b"x", "read"), (src.replace(b"490", b"49e1"), "conversion"),
                            (src.replace(b"690", b"691"), "equivalence"), (src, "answer")):
            out = formats.check_response(c, "csv", {"facts.csv": data}, bad_answers)
            self.assertEqual(out["stage"], stage)
            if stage != "answer":
                self.assertIsNone(out["result"])
            else:
                self.assertEqual(out["result"]["first"]["code"], "excluded_citation")
        c["exclude"] = ["P1", "P2"]
        out = formats.check_response(c, "csv", {"facts.csv": src}, tables.response(c, None))
        self.assertEqual((out["stage"], out["result"]), ("task", None))

    def test_sql_schema_and_csv_formula_defenses(self):
        case = sample()
        for value in ["=A1", "+012", "@field", "-1+2"]:
            case["rows"][0]["label"] = value
            files, err = formats.roundtrip(case, "csv")
            self.assertEqual((files, err["stage"], err["comparable"]), ({}, "export", False))
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "new.sqlite"
            path.write_bytes(formats.export(case, "sqlite")["facts.sqlite"])
            sql = sqlite3.connect(path)
            sql.execute("CREATE TABLE notes (note text)")
            sql.close()
            result = formats.audit(case, "sqlite", {"facts.sqlite": path.read_bytes()})
            self.assertEqual(result["stage"], "read")
            self.assertFalse(result["comparable"])

    @unittest.skipUnless(HAS_EXCEL, "optional openpyxl")
    def test_excel_cells_are_text_and_formulas_are_not_evaluated(self):
        import openpyxl
        audit = self.verify_format("xlsx")
        self.assertEqual(audit["cells"][2]["location"], dict(sheet="facts", cell="C2"))
        case = sample()
        case["rows"][2]["label"] = "=example"
        source = formats.export(case, "xlsx")
        self.assertTrue(formats.audit(case, "xlsx", source)["comparable"])
        wb = openpyxl.load_workbook(BytesIO(source["facts.xlsx"]))
        try:
            self.assertEqual(wb.active.cell(4, 2).data_type, "s")
            wb.active.cell(2, 3).value = "=1+2"
            out = BytesIO()
            wb.save(out)
            self.assertEqual(formats.audit(case, "xlsx", {"facts.xlsx": out.getvalue()})["stage"], "read")
        finally:
            wb.close()

    @unittest.skipUnless(HAS_PDF, "optional PDF renderer and fonts")
    def test_pdf_cell_boxes_and_pagination(self):
        pdf = self.verify_format("pdf")
        self.assertEqual(pdf["cells"][0]["location"], dict(page=1, unit="pt", box=[30, 118, 153, 154]))
        c = tables.task([tables.row(f"T{i}", "Česká řeka", str(-i), "m") for i in range(17)], op="sum")
        files, record = formats.roundtrip(c, "pdf")
        self.assertEqual(sorted(files), ["facts-001.pdf", "facts-002.pdf"])
        self.assertTrue(record["comparable"])
        self.assertEqual(record["cells"][80]["file"], "facts-002.pdf")
        self.assertEqual(record["cells"][80]["index"], 17)
        c["rows"][3]["label"] = "Long"*60
        self.assertEqual(formats.roundtrip(c, "pdf")[1]["stage"], "export")

    @unittest.skipUnless(HAS_PNG, "optional image renderer and fonts")
    def test_ocr_disagreement_withheld_without_clairvoyant_substitution(self):
        c = sample()
        files = formats.export(c, "png")
        answers = tables.response(c, tables.solution(c))
        with patch.object(grid_visual, "_recognize", return_value=[
            "ID", "LABEL", "VALUE", "UNIT", "GROUP", "Pl", "Aloe", "490", "CZK", "A",
            "P2", "Aloe", "490", "CZK", "A", "K8", "Aloe XL", "690", "CZK", "B",
            "H7", "Mint", "CZK", "B"]):
            trial = formats.check_response(c, "png", files, answers, known_hashes=formats._hashes(files))
            self.assertEqual((trial["stage"], trial["result"]), ("ocr", None))
            self.assertEqual(trial["extraction"]["differences"][0]["cell"], "facts/P1/id")
            self.assertEqual(formats.audit(c, "png", files)["stage"], "equivalence")
        with patch.object(grid_visual, "_recognize", side_effect=grid_visual.OpticalError("unavailable")):
            self.assertEqual(formats.check_response(c, "png", files, answers)["stage"], "ocr")

    @unittest.skipUnless(HAS_PNG and shutil.which("tesseract"), "optional local Tesseract")
    def test_real_ocr_must_match_or_withhold(self):
        for join in (True, False):
            case = sample(join)
            _, audit = formats.roundtrip(case, "png")
            self.assertIn(audit["stage"], ("ready", "ocr"))
            if audit["stage"] == "ready":
                self.assertEqual(audit["matched"], 26 if join else 20)
                self.assertTrue(audit["comparable"])
                self.assertEqual(audit["cells"][0]["location"]["unit"], "px")
            else:
                self.assertFalse(audit["comparable"])

    def test_cli_separates_sources_key_and_summary(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            case = root/"case.json"
            write(case, sample())
            with redirect_stdout(StringIO()):
                rc = main(["formats", str(case), "--kind", "csv", "--kind", "json", "--out", str(root/"result")])
            self.assertEqual(rc, 0)
            folder = root/"result"
            q = read(folder/"reader/question.json")
            self.assertFalse({"groups", "value", "answer", "links", "rows"} & q.keys())
            self.assertEqual(q["schema"], "veritas-grid-question-v1")
            self.assertEqual(read(folder/"audit/csv.json")["stage"], "ready")
            for f in (folder/"share").iterdir():
                self.assertNotIn(b"Aloe", f.read_bytes())
                self.assertNotIn(b"P1", f.read_bytes())
            with redirect_stdout(StringIO()):
                rc = main(["formats", str(case), "--kind", "csv", "--from-dir", str(folder/"reader/csv"),
                           "--out", str(root/"checked")])
            self.assertEqual(rc, 0)
            self.assertFalse((root/"checked/reader").exists())
            other = json.loads((root/"checked/share/summary.json").read_bytes())
            self.assertEqual(other["comparable"], 1)
