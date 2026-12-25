"""Reconcile the single-file report with the raw evidence, without a browser."""

import base64
import hashlib
from html.parser import HTMLParser
import json
import unittest

from . import audit_inputs, page


class Report(HTMLParser):
    def __init__(self, blob):
        super().__init__()
        self.controls, self.selected, self.labels = set(), set(), set()
        self.replies = {}
        self.downloads = []
        self.tags = []
        self.pairs = 0
        self.key = None
        self.in_style = False
        self.css = ""
        self.policy = ""
        self.feed(blob.decode("utf-8"))
        self.close()

    def handle_starttag(self, name, attrs):
        self.tags.append(name)
        data = dict(attrs)
        if name == "style":
            self.in_style = True
        if "data-pair" in data:
            self.pairs += 1
        if "data-request" in data:
            self.uid = data["data-request"]
        if "data-reader" in data:
            self.key = (self.uid, data["data-reader"])
            if self.key in self.replies:
                raise ValueError("duplicated reply")
            self.replies[self.key] = ""
        if name == "meta" and data.get("http-equiv") == "Content-Security-Policy":
            self.policy = data["content"]
        if name == "input":
            self.controls.add(data["id"])
            if "checked" in data:
                self.selected.add(data["id"])
        if name == "label":
            self.labels.add(data["for"])
        if "href" in data:
            header, payload = data["href"].split(",", 1)
            self.downloads.append((header, data["download"], base64.b64decode(payload, validate=True)))
        if any(key.startswith("on") or key in ("src", "srcset", "action") for key in data):
            raise ValueError("unexpected script or external reference")

    def handle_endtag(self, name):
        if name == "pre":
            self.key = None
        if name == "style":
            self.in_style = False

    def handle_data(self, data):
        if self.key:
            self.replies[self.key] += data
        if self.in_style:
            self.css += data


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {lang: Report(page.render(lang)) for lang in ("cs", "en")}

    def test_all_original_json_including_invalid_replies_survives_html_escaping(self):
        expected = {(row["id"], model): row["output"] for model in ("window", "gru")
                    for row in audit_inputs.lines(page.ROOT / "original" / model / "responses.jsonl")}
        self.assertEqual(len(expected), 96)
        for report in self.pages.values():
            self.assertEqual(report.pairs, 24)
            self.assertEqual(report.replies, expected)

    def test_bilingual_controls_and_script_free_policy(self):
        for lang, report in self.pages.items():
            self.assertEqual(report.controls, {"langen", "langcs", "plain", "extra"})
            self.assertEqual(report.controls, report.labels)
            self.assertEqual(report.selected, {"lang" + lang, "extra"})
            self.assertNotIn("script", report.tags)
            self.assertIn("default-src 'none'", report.policy)
            fingerprint = base64.b64encode(hashlib.sha256(report.css.encode()).digest()).decode()
            self.assertIn(f"style-src 'sha256-{fingerprint}'", report.policy)
            for selector in ("#plain:checked~.after", "#extra:checked~.before",
                             "#langcs:checked~main .en", "#langen:checked~main .cs"):
                self.assertIn(selector, report.css)

    def test_embedded_packet_is_exactly_the_three_file_reader_zip(self):
        folder = page.ROOT / "frozen"
        task = (folder / "Signal-48.zip").read_bytes()
        self.assertEqual(hashlib.sha256(task).hexdigest(), json.loads((folder / "pins.json").read_bytes())["task"])
        for report in self.pages.values():
            self.assertEqual(report.downloads, [("data:application/zip;base64", "Signal-48.zip", task)])


if __name__ == "__main__":
    unittest.main()
