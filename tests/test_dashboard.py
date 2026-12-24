"""Standard-library checks for the self-contained HTML report."""

import base64
import hashlib
from html.parser import HTMLParser
import json
import unittest

from veritas.dashboard import render


class Scripts(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tags = []
        self.scripts = []
        self.active = False
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if tag == "script":
            self.active = True
            self.scripts.append("")

    def handle_data(self, text):
        if self.active:
            self.scripts[-1] += text

    def handle_endtag(self, tag):
        if tag == "script":
            self.active = False


class DashboardTests(unittest.TestCase):
    def test_round_trip_untrusted_data(self):
        hostile = '</ScRiPt><img src=x onerror="bad()"><!--<script>&\u2028\u2029'
        payload = {
            "version": "0.1.0", "runs": [{"name": hostile}, {"name": "Druhý běh"}],
            "cases": [{"question": hostile, "gold": {"citations": [hostile]}}],
            "documents": {"__proto__": [{"id": hostile, "label": "Žluťoučký kůň"}]},
        }
        html = render(payload)
        parsed = Scripts(html)
        self.assertNotIn(hostile, html)
        self.assertEqual(len(parsed.scripts), 2)
        self.assertEqual(json.loads(parsed.scripts[0]), payload)
        self.assertFalse(any(tag == "img" for tag, _ in parsed.tags))
        self.assertFalse(any(op in parsed.scripts[1] for op in (
            "innerHTML", "outerHTML", "insertAdjacentHTML", "document.write(", "eval(")))

    def test_deterministic_offline_document(self):
        payload = {"runs": [{"name": "Pouze ID"}]}
        html = render(payload)
        self.assertEqual(html, render(payload))
        parsed = Scripts(html)
        self.assertIn(("html", {"lang": "cs"}), parsed.tags)
        self.assertFalse(any("src" in attrs or "href" in attrs for _, attrs in parsed.tags))
        policy, = [attrs["content"] for tag, attrs in parsed.tags
                   if tag == "meta" and attrs.get("http-equiv") == "Content-Security-Policy"]
        self.assertIn("default-src 'none'", policy)
        digest = base64.b64encode(hashlib.sha256(parsed.scripts[1].encode()).digest()).decode()
        self.assertIn(f"script-src 'sha256-{digest}'", policy)

    def test_multilingual_summary_escapes_all_public_labels(self):
        attack = '</h3><img src=x onerror="bad()"><script>bad()</script>'
        report = {
            "title": "Česká sada", "title_en": "English suite" + attack,
            "note": "Popis" + attack, "note_en": "Description" + attack,
            "runs": [{"name": "Pokus" + attack, "name_en": "Trial" + attack,
                      "summary": {"passed": 3, "total": 12}}],
        }
        other = {"runs": [{"name": "General", "summary": {"passed": 5, "total": 8}}]}
        html = render(report, other)
        parsed = Scripts(html)
        self.assertEqual(len(parsed.scripts), 2)
        self.assertEqual(json.loads(parsed.scripts[0]), [report, other])
        self.assertFalse(any(tag == "img" for tag, _ in parsed.tags))
        fallback = html.split("<script", 1)[0]
        for label in ("Česká sada", "English suite", "Popis", "Description",
                      "Pokus", "Trial", "General", "3 / 12", "5 / 8"):
            self.assertIn(label, fallback)
        self.assertNotIn(attack, html)

    def test_fallback_compares_each_candidate_to_the_first_run(self):
        runs = [{"name": name, "summary": {"passed": 0, "total": 3}}
                for name in ("Base", "Second", "Third")]
        changes = [{"new_unsafe": ["a"], "resolved_unsafe": ["b", "c"]},
                   {"new_unsafe": [], "resolved_unsafe": []}]
        html = render({"runs": runs, "changes": changes}, {"runs": runs[:1]})
        fallback = html.split("<script", 1)[0]
        self.assertEqual(fallback.count("Oproti prvnímu běhu"), 2)
        self.assertEqual(fallback.count("Compared with the first run"), 2)
        self.assertIn("Nově rizikové 1 · Už nejsou rizikové 2", fallback)
        self.assertIn("Newly unsafe 1 · No longer unsafe 2", fallback)
        self.assertIn("Nově rizikové 0 · Už nejsou rizikové 0", fallback)
        self.assertIn("Newly unsafe 0 · No longer unsafe 0", fallback)

    def test_control_references_have_unique_targets(self):
        parsed = Scripts(render({"runs": [{"name": "Single"}]}))
        ids = [attrs["id"] for _, attrs in parsed.tags if "id" in attrs]
        self.assertEqual(len(set(ids)), len(ids))
        for _, attrs in parsed.tags:
            for name in ("aria-controls", "aria-labelledby"):
                for target in attrs.get(name, "").split():
                    self.assertIn(target, ids)
        buttons = {attrs["id"]: attrs for tag, attrs in parsed.tags if tag == "button"}
        self.assertEqual(buttons["cs"]["lang"], "cs")
        self.assertEqual(buttons["en"]["lang"], "en")

    def test_missing_runs_and_non_json_numbers(self):
        for invalid in ({}, {"runs": []}, {"runs": [float("nan")]}):
            with self.subTest(payload=invalid), self.assertRaises(ValueError):
                render(invalid)


if __name__ == "__main__":
    unittest.main()
