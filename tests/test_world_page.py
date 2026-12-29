from __future__ import annotations

from base64 import b64encode
from hashlib import sha256
from html.parser import HTMLParser
import re
import unittest

from veritas.world import LANGUAGES
from veritas.world.catalog import CATALOG
from tools.world.page import SUPPORT, interface, page
from tools.world.portable import HERE, PAGE, ROOT, script_data
from tools.world.review_fields import check_terms, inventory
from tools.world.review_page import review


class Visitor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.details = []
        self.inline = []
        self.events = []
        self.network = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "details":
            self.details.append(attrs)
        if tag == "a":
            self.links.append(attrs)
        if tag in ("script", "style"):
            self.inline.append(tag)
        self.events.extend(k for k in attrs if k.startswith("on"))
        self.network.extend(k for k in attrs if k in {"href", "src", "action", "poster", "srcset"})


class WorldPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = page().decode("utf-8")
        cls.script, = re.findall("<script>(.*?)</script>", cls.html, re.S)
        cls.css, = re.findall("<style>(.*?)</style>", cls.html, re.S)
        cls.dom = Visitor()
        cls.dom.feed(cls.html)

    def test_hash_restricted_self_contained_html(self):
        self.assertEqual(self.html.encode(), page())
        self.assertEqual(page(), (ROOT / PAGE).read_bytes())
        self.assertEqual(self.dom.inline, ["style", "script"])
        self.assertEqual(self.dom.network, [])
        self.assertEqual(self.dom.events, [])
        self.assertIn("default-src 'none'", self.html)
        self.assertIn("connect-src 'none'", self.html)
        for tag, content in [("style", self.css), ("script", self.script)]:
            fingerprint = b64encode(sha256(content.encode()).digest()).decode()
            self.assertIn(f"{tag}-src 'sha256-{fingerprint}'", self.html)
        for forbidden in ("innerHTML", "insertAdjacentHTML", "document.write(", "eval(",
                          "new Function(", "XMLHttpRequest", "fetch(", "document.cookie", "indexedDB",
                          "sessionStorage", "navigator.sendBeacon", "clipboard.read"):
            self.assertNotIn(forbidden, self.script)
        locale = (HERE / "locale.js").read_text(encoding="utf-8")
        self.assertEqual(self.script.count(locale), 1)
        storage = (HERE / "history_store.js").read_text(encoding="utf-8")
        self.assertEqual(self.script.count(storage), 1)
        self.assertNotIn("localStorage", self.script.replace(locale, "").replace(storage, ""))
        self.assertIn('key="veritas-table-bench.history.v1"', storage)
        self.assertEqual(re.findall(r"localStorage\.(\w+)\(([^)]+)\)", storage),
                         [("getItem", "key"), ("setItem", "key,data"), ("removeItem", "key")])
        self.assertEqual(re.findall(r"localStorage\.(\w+)\(([^)]+)\)", locale),
                         [("getItem", "key"), ("removeItem", "key"), ("setItem", "key,choice")])
        hostile = "</script><svg onload='x'>\u2028\u2029"
        self.assertNotIn("<", script_data(hostile))
        self.assertNotIn("\u2028", script_data(hostile))

    def test_field_boundaries_and_small_text_have_sufficient_palette_contrast(self):
        palette = dict(re.findall(r"--([a-z]+):#([0-9a-f]{3,6})\b", self.css))

        def luminance(rgb):
            if len(rgb) == 3:
                rgb = "".join(x * 2 for x in rgb)
            self.assertEqual(len(rgb), 6)
            channels = [v / 255 for v in bytes.fromhex(rgb)]
            linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in channels]
            return sum(c * weight for c, weight in zip(linear, (.2126, .7152, .0722), strict=True))

        for foreground, threshold in (("soft", 4.5), ("ink", 4.5), ("green", 4.5), ("edge", 3), ("focus", 3)):
            for background in (palette["paper"], palette["bg"], palette["tint"], "f9fbfa"):
                low, high = sorted(map(luminance, (palette[foreground], background)))
                with self.subTest(foreground=foreground, background=background):
                    self.assertGreaterEqual((high + .05) / (low + .05), threshold)

    def test_hosted_links_are_localized_optional_and_isolated_from_the_offline_release(self):
        self.assertEqual(set(SUPPORT), set(LANGUAGES))
        self.assertNotIn("supportLinks", self.script)
        self.assertNotIn("class=\"support\"", self.html)
        html = page(hosted=True).decode()
        self.assertEqual(html.encode(), page(hosted=True))
        dom = Visitor()
        dom.feed(html)
        self.assertEqual(dom.events, [])
        self.assertEqual(dom.network, ["href"] * len(LANGUAGES))
        self.assertEqual(len(dom.links), len(LANGUAGES))
        repository = "https://github.com/tomasek98765-sys/veritas-table-bench"
        for code in LANGUAGES:
            label = SUPPORT[code]
            self.assertIn("GitHub", label)
            self.assertIn({"class": "support", "href": repository, "rel": "noopener noreferrer",
                           "target": "_blank", "title": label}, dom.links)
        self.assertEqual(dom.inline, ["style", "script"])
        self.assertIn("connect-src 'none'", html)
        self.assertIn('<meta name="referrer" content="no-referrer">', html)
        for tag in dom.inline:
            content, = re.findall(f"<{tag}>(.*?)</{tag}>", html, re.S)
            fingerprint = b64encode(sha256(content.encode()).digest()).decode()
            self.assertIn(f"{tag}-src 'sha256-{fingerprint}'", html)

    def test_static_review_every_language(self):
        self.assertEqual(len(set(self.dom.ids)), len(self.dom.ids))
        self.assertEqual(len(self.dom.details), 4 * len(LANGUAGES))
        for code, values in interface().items():
            lang, = [d for d in self.dom.details if d.get("id") == "lang-" + code]
            self.assertEqual(lang["dir"], CATALOG[code]["dir"])
            self.assertEqual(lang["lang"], CATALOG[code]["tag"])
            self.assertIn(values["title"], self.html.split("<script>")[0])
            self.assertIn(values["noscript"], self.html.split("<script>")[0])

    def test_review_copy_is_complete_and_local(self):
        data = review().decode()
        self.assertEqual(data, review().decode())
        dom = Visitor()
        dom.feed(data)
        self.assertEqual(dom.inline, ["style"])
        self.assertTrue(all(href in dom.ids for href in re.findall(r'href="#([^"]+)"', data)))
        self.assertEqual(data.count("href="), len(dom.network))
        self.assertNotRegex(data, r'href="(?!#)')
        self.assertEqual(set(dom.ids), {"top", *LANGUAGES})
        self.assertEqual(len(dom.details), 1 + 7 * len(LANGUAGES))
        fields = inventory()
        exercise = ["text", "structured"] + [
            f"{k}.{i}" for k in ("question", "alternate", "explain") for i in range(1, 4)]
        self.assertEqual(data.count('class="entry"'), len(LANGUAGES) * (130 + 51 + 43 + 174 + 11))
        for code in LANGUAGES:
            self.assertEqual(data.count(code + " · SHA-256 · "), 1)
            block = data.split(f'<section id="{code}">', 1)[1].split("</section>", 1)[0]
            actual = re.findall(r'<div class="entry"><code>([^<]+)</code>', block)
            expected = [f"{area}.{k}" for area, group in fields[code].items() for k in group]
            self.assertCountEqual(actual, exercise + expected, code)

    def test_translation_rejects_reversing_the_prompt_comparison(self):
        for code, fields in inventory().items():
            labels = fields["guide"]
            for first, last in (("invalidBefore", "invalidAfter"), ("newUnsafe", "resolvedUnsafe")):
                with self.subTest(code=code, field=first):
                    changed = dict(fields, guide={**labels, first: labels[last]})
                    with self.assertRaisesRegex(ValueError, "wrong comparison side"):
                        check_terms(code, changed)

    def test_assets_and_notices_present(self):
        for name in ("csv", "score", "build"):
            original = (ROOT / f"veritas/assets/{name}.js").read_text(encoding="utf-8")
            self.assertEqual(self.script.count(original), 1)
        self.assertIn((HERE / "vendor/NOTICE.txt").read_text(encoding="utf-8"), self.html)
        self.assertIn((ROOT / "LICENSE").read_text(encoding="utf-8"), self.html)
        self.assertIn("Copyright Fedor Indutny", self.html)
        self.assertIn("Copyright 2015 Calvin Metcalf", self.html)
        self.assertIn("Copyright (c) Isaac Z. Schlueter", self.html)


if __name__ == "__main__":
    unittest.main()
