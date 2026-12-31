"""Differential checks for CSV → tasks and the portable browser ZIP."""

import base64
import csv
import io
import json
import os
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from tools.prices import FORMAT, PRICES
from veritas import CLASSIC_VERSION
from veritas.archive import read_run
from veritas.data import load_suite
from veritas.datasets import create_suite, packet_guide
from veritas.ingest import CsvFormat
from veritas.packets import verify_export
from veritas.report import build_report
from veritas.scope import browser_index

ROOT = Path(__file__).resolve().parents[1]
NODE = os.environ.get("VERITAS_NODE") or shutil.which("node")


def request(*files, fmt=None, lang="both", track="text"):
    fmt = fmt or CsvFormat()
    return {"tables": [base64.b64encode(f).decode() for f in files],
            "version": CLASSIC_VERSION, "guide": packet_guide(track, "csv"),
            "columns": fmt.columns, "encoding": fmt.encoding, "delimiter": fmt.delimiter,
            "decimalComma": fmt.decimal_comma, "lang": lang, "track": track}


def browser(items):
    result = subprocess.run([NODE, str(ROOT / "tests/browser_build.cjs")],
                            input=json.dumps(items).encode(), capture_output=True,
                            timeout=60, check=False)
    if result.returncode:
        raise AssertionError(result.stderr.decode(errors="replace")[:2000])
    return json.loads(result.stdout)


@unittest.skipUnless(NODE, "requires Node.js")
class BrowserBuildTests(unittest.TestCase):
    def compare(self, entries):
        results = browser(entries)
        for i, (entry, output) in enumerate(zip(entries, results, strict=True)):
            with self.subTest(case=i), tempfile.TemporaryDirectory() as work:
                self.assertNotIn("error", output)
                base = Path(work)
                paths = []
                for n, data in enumerate(entry["tables"]):
                    table = base / f"private-{n}.csv"
                    table.write_bytes(base64.b64decode(data))
                    paths.append(table)
                fmt = CsvFormat(entry["delimiter"], entry["encoding"], entry["decimalComma"], entry["columns"])
                create_suite(paths, base, entry["lang"], csv_format=fmt)
                suite = load_suite(base)
                report = output["report"]
                self.assertEqual(report["documents"], suite.documents)
                self.assertEqual(report["cases"], [dict(q, gold=g) for q, g in zip(suite.questions, suite.gold)])
                self.assertEqual(output["index"], json.loads(json.dumps(browser_index(report))))
                self.assertEqual(report["track"], entry["track"])
                self.assertEqual(report["runs"][1]["summary"]["passed"], len(suite.questions))
                saved = base / "report.json"
                saved.write_text(json.dumps(report), encoding="utf-8")
                for run in report["runs"]:
                    track, name, predictions = read_run(saved, suite, run_name=run["name"])
                    rebuilt = build_report(suite, [(name, predictions)], track=track)
                    self.assertEqual(report["suite_sha256"], rebuilt["suite_sha256"])
                    for key in ("summary", "items"):
                        self.assertEqual(run[key], rebuilt["runs"][0][key])
                target = base / "packet"
                with ZipFile(io.BytesIO(base64.b64decode(output["zip"], validate=True))) as z:
                    self.assertIsNone(z.testzip())
                    self.assertEqual(set(z.namelist()), {"questions.jsonl", "TASK.txt"} |
                                     {f"documents/{name}.csv" for name in suite.documents})
                    self.assertNotIn(b"SECRET_IGNORED", b"".join(z.read(name) for name in z.namelist()))
                    z.extractall(target)
                verify_export(target, suite, entry["track"], None)

    def test_identical_czech_months_and_all_language_options(self):
        tiny = (ROOT / "examples/tiny.csv").read_bytes()
        entries = [request(tiny, lang=lang, track=track)
                   for lang in ("cs", "en", "both", "paired") for track in ("text", "structured")]
        entries.extend(request(*(p.read_bytes() for p in PRICES), fmt=FORMAT, track=track)
                       for track in ("text", "structured"))
        self.compare(entries)

    def test_shared_unknowns_avoid_ids_and_labels_in_each_document(self):
        table = b"id,label,value,unit\nQX0,qxx1,1,m\nqxxx2,Dva,2,m\nOther,Tri,3,m\n"
        other = table.replace(b"qxx1", b"One").replace(b"QX0", b"First")
        self.compare([request(table, other, lang="paired", track=track)
                      for track in ("text", "structured")])

    def test_encodings_escaped_data_casefold_and_absent_term_collisions(self):
        windows = ('Kód;Název;Cena;Měna;Poznámka\r\n001;"Čaj; s medem";-0,50;Kč;"SECRET_IGNORED\r\n'
                   '""extra"""\r\n002;Káva;2,00;Kč;x').encode("cp1250")
        a = ("id,label,value,unit\r\nNEUVEDENO0,UNLISTED0,0,g\r\nA,Straße,5.000000000000000000001,kg\n"
             'B,"Západ, II",-2,μg\r__proto__,</script><b>,3,Kč\nconstructor,🙂,4,h').encode("utf-8-sig")
        b = a.replace("Straße".encode(), b"STRASSE").replace(b"0001", b"0002")
        tab = "id\tlabel\tvalue\tunit\nİ\tışık\t0\tm\nA\tIŞIK\t2\tm\n".encode()
        quoted = 'id,label,value,unit\n"A""1",Káva,"-12,5",Kč\nB,Čaj,"0,001",Kč\n'.encode()
        self.compare([
            request(windows, fmt=CsvFormat("semicolon", "cp1250", True, FORMAT.columns)),
            request(a, b, a), request(tab, fmt=CsvFormat("tab")),
            request(quoted, fmt=CsvFormat(decimal_comma=True)),
        ])

    def test_seeded_generated_tables_agree_on_ids_order_and_decisions(self):
        rng = random.Random(631)
        cases = []
        for n in range(2, 20):
            buf = io.StringIO(newline="")
            out = csv.writer(buf)
            out.writerow(["id", "label", "value", "unit"])
            for i in range(n):
                label = rng.choice(["Říční, II", "východ", "🙂", "STRASSE", "Á  B", "sever + jih"])
                out.writerow([f"{i:04d}", f"{label} {i}", f"{rng.randint(-90, 90)}.{i:03d}", "m³"])
            cases.append(request(buf.getvalue().encode(), lang=rng.choice(["cs", "en", "both"])))
        self.compare(cases)

    def test_refuses_ambiguous_malformed_or_oversized_input(self):
        normal = b"id,label,value,unit\nA,Tea,1.0,kg\nB,Coffee,3,kg\n"
        variants = [
            (request(PRICES[0].read_bytes()), "separator"),
            (request(normal, normal.replace(b"B,Coffee", b"A,Coffee")), "duplicateId"),
            (request(normal.replace(b"Coffee", b"TEA")), "duplicateLabel"),
            (request(normal.replace(b"Coffee", b'"ok""yes"')), "label"),
            (request(normal.replace(b"value", b"unit")), "header"),
            (request(normal.replace(b",kg\n", b",kg,x\n")), "width"),
            (request(normal.replace(b"Tea", b" Tea")), "field"),
            (request(normal.replace(b"1.0", b"1e5")), "decimal"),
            (request(normal, fmt=CsvFormat(decimal_comma=True)), "comma"),
            (request(normal.replace(b"Coffee", b'"Coffee')), "quotes"),
            (request(normal.replace(b"Coffee", b'\x81'), fmt=CsvFormat(encoding="cp1250")), "encoding"),
            (request(normal.replace(b"Tea", b"\xff")), "encoding"),
            (request(normal, fmt=CsvFormat(columns=("id", "label", "value", "id"))), "mapping"),
            (request(normal, fmt=CsvFormat(columns=("id", "label", "value", "kg"))), "absent"),
            (request(normal, fmt=CsvFormat(delimiter="tab")), "separator"),
            (request(normal.split(b"B,")[0]), "short"),
            (request(*([normal]*21)), "large"),
            (request(normal.replace(b"Tea", b"a"*4097)), "large"),
            (request(b"id,label,value,unit\n"+b"".join(f"{i},Item {i},1,m\n".encode() for i in range(834))), "large"),
            (request(b"id,label,value,unit\n"+b"".join(f"{i},Item {i},1,m\n".encode() for i in range(834)),
                     lang="paired"), "large"),
        ]
        self.assertEqual([r.get("error") for r in browser([v[0] for v in variants])], [v[1] for v in variants])
