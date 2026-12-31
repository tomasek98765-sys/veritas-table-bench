"""Localization is an offline build invariant, including placeholders and data limits."""
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from veritas.world import LANGUAGES
from veritas.studio import webpage as web
from veritas.studio.contracts import Invalid, canonical


class Languages(unittest.TestCase):
    def test_complete_cover(self):
        labels = web.labels()
        self.assertEqual(set(labels), set(LANGUAGES))
        self.assertEqual(set(web.LOCALES), set(LANGUAGES))
        self.assertEqual(len(LANGUAGES), 14)
        self.assertGreaterEqual(len(labels["en"]), 407)
        self.assertEqual(
            {file.stem for file in (web.WEB / "locales").glob("*.json")},
            set(LANGUAGES) - set(web.CORE_LANGUAGES),
        )
        for code, values in labels.items():
            with self.subTest(code=code):
                self.assertEqual(set(values), set(labels["en"]))
                self.assertIn("P1", values["table_example_tip"])
                self.assertIn("Qwen2.5 Instruct Q8_0", values["bench_check"])
                self.assertIn("CC BY 4.0", values["bench_source"])
                if code != "en":
                    different = sum(v != labels["en"][k] for k, v in values.items())
                    self.assertGreater(different, len(values) * 0.9)

    def test_literal_ids_versions_and_counts(self):
        reference = "Task {n} · 490 CZK · 5,000 · P1 · 1.x · Qwen2.5 Instruct Q8_0"
        translation = "P1 · 490 Kč · 5\u202f000 · 1.x · Qwen2.5 Instruct Q8_0 · Úloha {n}"
        web._translation(reference, translation, "cs.test")
        for a, b in (("490", "49"), ("P1", "P2"), ("1.x", "1.9"), ("5\u202f000", "500"),
                     ("Q8_0", "Q4_0"), ("{n}", "{m}"), ("{n}", "{n}{n}"), ("{n}", "n}"),
                     ("Úloha", "\u202eÚloha"), ("Úloha", "\u2066Úloha"), ("Úloha", "Ú\nloha")):
            with self.subTest(a=a, b=b), self.assertRaises(Invalid):
                web._translation(reference, translation.replace(a, b), "cs.test")

    def test_missing_extra_or_corrupt_label_stops_build(self):
        sample = {"x": ["Sample {n}", "Příklad {n}"]}
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            (path / "locales").mkdir()
            (path / "sample.json").write_bytes(canonical(sample))
            target = path / "locales" / "de.json"
            with patch.object(web, "WEB", path), patch.object(web, "WORDS", ("sample",)), \
                    patch.object(web, "LOCALES", dict(en="English", cs="Čeština", de="Deutsch")):
                for data in ({}, dict(x="Beispiel {n}", y="extra"), dict(x="Beispiel"), dict(x=None)):
                    target.write_bytes(canonical(data))
                    with self.assertRaises(Invalid):
                        web.labels()
                target.write_bytes(canonical({"x": "Beispiel {n}"}))
                self.assertEqual(web.labels()["de"]["x"], "Beispiel {n}")
                (path / "sample.json").write_bytes(canonical({"x": ["Sample {n}", "Příklad"]}))
                with self.assertRaises(Invalid):
                    web.labels()

    def test_local_page_integrity(self):
        html = web.build().decode("utf-8")
        self.assertIn("connect-src 'none'", html)
        self.assertIn("default-src 'none'", html)
        self.assertNotIn("<script src=", html)
        self.assertNotIn("<link ", html)
        for tag in ("script", "style"):
            blocks = re.findall("<"+tag+">(.*?)</"+tag+">", html, re.S)
            self.assertEqual(len(blocks), 1)
            self.assertIn(tag+"-src 'sha256-"+web.pin(blocks[0])+"'", html)
        for language in web.LOCALES.values():
            self.assertIn(language, html)
        self.assertNotIn("?? labels.en[", html)
        self.assertEqual(web.build(), html.encode("utf-8"))
