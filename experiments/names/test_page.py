"""Static evidence and reader ZIP integrity on both offline Names pages."""

from base64 import b64decode
import html
import json
import re
import unittest
from zipfile import ZipFile

from tools.collection_links import Navigation
from . import audit, page
from .audit_inputs import ROOT, sha


class NamesPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = page.dataset()
        cls.pages = {k: page.render(k, data=cls.data) for k in ("cs", "en")}

    def test_self_contained_pages_and_attribution(self):
        for lang, raw in self.pages.items():
            nav = Navigation(raw)
            self.assertEqual((nav.lang, nav.scripts), (lang, 2))
            urls = {href for href, _ in nav.links if href.startswith("https:")}
            self.assertEqual(urls, {"https://creativecommons.org/licenses/by/4.0/",
                                    *(page.SOURCE + "#page=" + str(i) for i in [3, 20, 26, 71, 75])})
            text = raw.decode()
            self.assertIn("connect-src 'none'", text)
            self.assertNotIn(".innerHTML", text)
            self.assertIn(html.escape((ROOT / "CREDIT.txt").read_text(encoding="utf-8")), text)
            self.assertNotIn("@@", text)
            body = re.search('<script type="application/json" id="data">(.*?)</script>', text).group(1)
            self.assertEqual(json.loads(body), self.data)
            for tag in ("script", "style"):
                content, = re.findall(f"<{tag}>(.*?)</{tag}>", text, re.S)
                self.assertIn(tag + "-src 'sha256-" + page.page_hash(content) + "'", text)
            download, = [(href, name) for href, name in nav.links if name is not None]
            self.assertEqual(download[1], "Names-240.zip")
            self.assertEqual(b64decode(download[0].split(",", 1)[1], validate=True), page.PACKET.read_bytes())
        self.assertEqual(self.pages["en"], (ROOT.parents[1] / "docs/demo/Names.html").read_bytes())
        self.assertEqual(self.pages["en"], self.pages["cs"].replace(b'<html lang="cs">', b'<html lang="en">'))
        with self.assertRaises(ValueError):
            page.render("fr", data=self.data)

    def test_original_prompts_and_complete_first_replies(self):
        data = self.data
        self.assertEqual(len(data["order"]), 240)
        self.assertEqual(set(data["order"]), set(data["records"]))
        with ZipFile(page.PACKET) as archive:
            for line in archive.read("Reader/requests.jsonl").splitlines():
                entry = json.loads(line)
                item = data["records"][entry["id"]]
                self.assertEqual(item["prompt"], entry["prompt"])
                self.assertEqual(sha(item["prompt"].encode()), item["digest"])
        self.assertEqual(len(data["records"]), 240)
        for reader in audit.OUTPUTS:
            raw = (ROOT / "original" / reader / "responses.jsonl").read_bytes()
            for row in map(json.loads, raw.splitlines()):
                self.assertEqual(data["records"][row["id"]]["answers"][reader]["text"], row["output"])
            self.assertEqual(sum(r["answers"][reader]["passed"] for r in data["records"].values()),
                             data["results"][reader]["all"]["passed"])

    def test_summary_language_splits_and_matched_losses(self):
        data = self.data
        by_key = {(r["target"], r["lang"], r["context"], r["same"]): r for r in data["records"].values()}
        different = []
        losses = {}
        for (target, lang, context, same), row in by_key.items():
            a = row["answers"]
            if a["window"]["passed"] != a["gru"]["passed"]:
                different.append(lang)
            if context != "resolved":
                continue
            before = by_key[target, lang, "complete", same]
            texts = [json.loads(r["prompt"].splitlines()[-1])["questions"][0]["question"] for r in (before, row)]
            self.assertEqual(*texts)
            for reader in audit.RECEIPTS:
                if before["answers"][reader]["passed"] and not a[reader]["passed"]:
                    losses.setdefault(reader, set()).add(row["digest"])
        self.assertEqual((different.count("cs"), different.count("en")), (5, 12))
        self.assertEqual((len(losses["window"]), len(losses["gru"])), (16, 12))
        self.assertEqual(len(losses["window"] & losses["gru"]), 12)
