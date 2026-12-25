"""The offline explorer must preserve the evidence it explains."""

import base64
from hashlib import sha256
import html
import json
import re
import shutil
import subprocess
import unittest
from zipfile import ZipFile

from experiments.cells.audit_inputs import ROOT as PILOT
from . import page
from .audit_inputs import ROOT, canon


def extract(text):
    return json.loads(text.split('<script type="application/json" id="data">', 1)[1].split('</script>', 1)[0])


class Walkthrough(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = page.dataset()
        cls.cs = page.render(data=cls.data).decode()
        cls.en = page.render("en", data=cls.data).decode()

    def test_both_languages_share_identical_evidence_and_offline_assets(self):
        self.assertEqual(self.cs.replace('<html lang="cs">', '<html lang="en">', 1), self.en)
        self.assertEqual(extract(self.cs), self.data)
        self.assertNotIn("@@", self.cs)
        self.assertIn("default-src 'none'", self.cs)
        self.assertIn("connect-src 'none'", self.cs)
        for tag in ("style", "script"):
            snippet, = re.findall(rf"<{tag}>(.*?)</{tag}>", self.cs, flags=re.DOTALL)
            checksum = base64.b64encode(sha256(snippet.encode()).digest()).decode()
            self.assertIn(f"{tag}-src 'sha256-{checksum}'", self.cs)
        self.assertEqual(self.cs.count("<script"), 2)
        self.assertNotRegex(self.cs, r"<\w+\b[^>]*\s(?:src|on\w+)=")
        self.assertNotRegex(self.cs, r"\b(?:fetch|eval|XMLHttpRequest|document\.write)\s*\(")
        self.assertNotIn("innerHTML", self.cs)
        credit = (PILOT / "CREDIT.txt").read_text(encoding="utf-8")
        self.assertIn(html.escape(credit), self.cs)
        links = re.findall(r'<a href="([^"]+)"', self.cs)
        self.assertEqual(len(links), 3)
        for href in links:
            self.assertIn(href, credit.splitlines())
        with self.assertRaises(ValueError):
            page.render("de", data=self.data)

    def test_every_visible_row_output_and_digest_matches_the_original_files(self):
        for folder, mode, reader, n in [(PILOT, "cells", "registration/reader-1", 576),
                                        (ROOT, "move", "window", 768)]:
            study = self.data[mode]
            self.assertEqual(canon(study["score"]) + b"\n", (folder / "results.json").read_bytes())
            with ZipFile(folder / "frozen" / reader / "Reader.zip") as z:
                stream = z.read("Reader/requests.jsonl").splitlines()
            self.assertEqual(len(stream), n)
            self.assertEqual(len(study["records"]), n)
            for original in map(json.loads, stream):
                rec = study["records"][original["id"]]
                self.assertEqual(rec["digest"], sha256(original["prompt"].encode()).hexdigest())
                intro, body, end = original["prompt"].rsplit("\n", 2)
                self.assertEqual(end, "")
                self.assertEqual(intro, self.data["instructions"][rec["lang"]])
                self.assertEqual(json.loads(body), dict(document=rec["doc"], rows=self.data["tables"][rec["doc"]],
                    questions=[dict(doc=rec["doc"], lang=rec["lang"], id=original["id"], question=rec["text"])]))
            for name in ("window", "gru", "both"):
                raw = (folder / "original" / name / "responses.jsonl").read_bytes()
                self.assertEqual({r["id"]: r["output"] for r in map(json.loads, raw.splitlines())},
                                 {k: v["answers"][name][0] for k, v in study["records"].items()})

    def test_inputs_stay_in_a_passive_json_block(self):
        item = '</scrIpt><script>alert("test")</script>&\u2028\u2029'
        result = page.render(data={"payload": item}).decode()
        self.assertEqual(extract(result), {"payload": item})
        self.assertEqual(result.lower().count("</script>"), 2)
        self.assertNotIn(item, result)

    @unittest.skipUnless(shutil.which("node"), "Node.js is optional")
    def test_client_rechecks_all_verdicts_evidence_and_navigation(self):
        result = subprocess.run(["node", str(ROOT / "check_cases.cjs")],
                                input=canon(extract(self.cs)), stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode()[:600])
        self.assertEqual(json.loads(result.stdout), {"graded": 4032, "choices": 192, "nav": 2880})
