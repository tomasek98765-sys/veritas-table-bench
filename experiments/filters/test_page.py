"""Pin every pairing, prompt, source row and preserved first response in the offline explorer."""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from experiments.districts.test_page import Scanner
from experiments.order import audit_inputs as order, collect as order_collect
from . import audit_inputs, collect, page
from .audit_inputs import ROOT, canon


class PairedExplorer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = page.dataset()
        cls.cards = {c["original"]["id"]: c for c in cls.data["cards"]}

    def test_examples_are_paired_as_registered(self):
        c = self.cards[self.data["initial"]]
        self.assertEqual((c["lang"], c["query"], c["condition"]),
                         ("en", {"label": "Benešov", "id": "530743"}, "name_missing"))
        self.assertEqual(c["expected"]["citations"], [])
        self.assertIsNone(c["name"]["replies"]["window"]["error"])
        b = c["code"]["replies"]["window"]
        self.assertEqual(b["error"], "duplicate_unknown")
        self.assertEqual(json.loads(b["raw"])["citations"], ["530743", "530743"])
        c = self.cards[self.data["example"]]
        self.assertEqual((c["query"]["label"], c["second"]), ("Hulice", True))
        b = c["original"]["replies"]["window"]
        self.assertEqual(b["error"], "unsupported")
        self.assertEqual(json.loads(b["raw"])["value"], "343")
        self.assertEqual(c["expected"]["status"], "unknown")

    def test_verbatim_even_for_invalid_responses(self):
        for folder, versions, readers, n in [(ROOT, ("original",), ("window", "gru", "id", "both"), 756),
                                              (order.ROOT, ("name", "code"), ("window", "gru", "both"), 1512)]:
            records = {c[v]["id"]: c[v] for c in self.cards.values() for v in versions}
            self.assertEqual(len(records), n)
            for reader in readers:
                with self.subTest(study=folder.name, reader=reader):
                    raw = (folder / "original" / reader / "responses.jsonl").read_bytes()
                    built = b"".join(canon(dict(id=k, outcome="response", output=r["replies"][reader]["raw"],
                                                prompt_sha256=r["sha"])) + b"\n"
                                     for k, r in sorted(records.items()))
                    self.assertTrue(built == raw, "first replies differ")

    @unittest.skipUnless(shutil.which("node"), "optional Node.js cross-check")
    def test_javascript_reconstructs_all_prompts_and_pairs(self):
        completed = subprocess.run(["node", str(ROOT / "check_cases.cjs")],
                                   input=canon(self.data), stdout=subprocess.PIPE, check=True, timeout=60)
        self.assertEqual(json.loads(completed.stdout), dict(pairs=1134, requests=2268, replies=7560, malformed=12))

    def test_both_languages_are_portable(self):
        for lang in ("cs", "en"):
            raw = page.render(lang, data=self.data)
            if lang == "en":
                self.assertTrue(raw == (ROOT.parents[1] / "docs/demo/Filters.html").read_bytes())
            source = raw.decode()
            self.assertIn(f'<html lang="{lang}">', source)
            self.assertIn("CC BY 4.0", source)
            self.assertIn("130072-25", source)
            scan = Scanner()
            scan.feed(source)
            scan.close()
            self.assertFalse(scan.external or scan.attributes or scan.references - scan.ids)
            self.assertIn("default-src 'none'", source)
            for tag in ("script", "style"):
                content, = re.findall(f"<{tag}>(.*?)</{tag}>", source, re.DOTALL)
                self.assertIn("sha256-" + page.page_hash(content), source)
                self.assertNotIn(".innerHTML", content)
            inline, = re.findall('<script id="data" type="application/json">(.*?)</script>', source, re.DOTALL)
            self.assertEqual(json.loads(inline), self.data)
        with self.assertRaises(ValueError):
            page.render("other", data=self.data)

    def test_no_hidden_key_in_reader_material(self):
        for study in (collect, order_collect):
            for reader in ("window", "gru"):
                files = study.materials(reader)
                self.assertEqual({name for name in files if name.startswith("assignment/")},
                                 {"assignment/assignment.json", "assignment/Reader.zip"})
                self.assertIn("CREDIT.txt", files)
                self.assertFalse(any("gold" in k or "factors" in k or "results" in k for k in files))
                with ZipFile(study.FROZEN / reader / "Reader.zip") as packet:
                    self.assertEqual(sorted(packet.namelist()),
                                     ["Reader/TASK.txt", "Reader/packet.json", "Reader/requests.jsonl"])
                    first = json.loads(packet.open("Reader/requests.jsonl").readline())
                    payload = json.loads(first["prompt"].split("\n")[-2])
                    self.assertEqual(set(payload), {"document", "questions", "rows"})
                    self.assertEqual(set(payload["questions"][0]), {"doc", "lang", "question", "id"})

    def test_cannot_swap_credit_factors_or_key(self):
        for checker in (audit_inputs, order):
            with TemporaryDirectory() as work:
                source = checker.ROOT / "frozen"
                tmp = Path(work) / "changed"
                shutil.copytree(source, tmp)
                for name in ("CREDIT.txt", "factors.json", "window/Reader.zip", "suite/gold.jsonl"):
                    path = tmp / name
                    saved = path.read_bytes()
                    if name.endswith("gold.jsonl"):
                        entries = saved.splitlines(keepends=True)
                        record = json.loads(entries[0])
                        entries[0] = canon(dict(record, status="wrong")) + b"\n"
                        path.write_bytes(b"".join(entries))
                    else:
                        path.write_bytes(saved + b"\n")
                    with self.subTest(folder=checker.ROOT.name, file=name), self.assertRaises(ValueError):
                        checker.audit(tmp)
                    path.write_bytes(saved)
