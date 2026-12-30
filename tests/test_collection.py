"""Check offline entry points, Markdown projection, task links and the standalone verifier."""

import base64
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from tools import collection as kit, collection_guides as guides, collection_links as links
from tools import collection_verify as verify
from veritas.protocol import digest


class CollectionTests(unittest.TestCase):
    def test_checksum_verification_lists_only_delivered_files(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = {"index.html": b"en", "index.cs.html": b"cs", "verify.py": b"code",
                     "folder/čtení.txt": b"hello"}
            for name, data in files.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_bytes(data)
            manifest = kit.manifest(files)
            (root / "SHA256SUMS").write_bytes(manifest)
            (root / "other").write_bytes(b"local work")
            self.assertEqual(verify.verify(root, digest(manifest)), 4)
            with self.assertRaisesRegex(ValueError, "recorded digest"):
                verify.verify(root, "0" * 64)
            (root / "index.html").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "changed file"):
                verify.verify(root)
            (root / "index.html").write_bytes(files["index.html"])
            for bad in (manifest + manifest, manifest[:-1], kit.manifest({"../file": b""}),
                        kit.manifest({"folder\\a.txt": b""}), kit.manifest({"index.html": b"en"})):
                (root / "SHA256SUMS").write_bytes(bad)
                with self.assertRaises(ValueError):
                    verify.verify(root)

    def test_projection_rejects_hidden_source_changes_and_collisions(self):
        files = {"docs/guide.md": b"original"}
        for name in ("../secret", "guide.md", "..\\other", "/nested", "C:external"):
            with self.assertRaisesRegex(ValueError, "invalid or repeated"):
                kit.put(files, "docs", {name: b"extra"})
        self.assertEqual(files, {"docs/guide.md": b"original"})
        with self.assertRaisesRegex(ValueError, "incorrect original ZIP"):
            kit.reports(b"unknown", {})

    def test_guide_text_is_escaped_and_external_links_rejected(self):
        hostile = b"# Example\n\n</article><script>example</script>\n\n~~~sh\nx < y && y > z\n~~~\n"
        data = guides.render("operator", "en", hostile)
        self.assertNotIn(b"<script>", data)
        self.assertIn(b"&lt;script&gt;", data)
        self.assertIn(b"x &lt; y &amp;&amp; y &gt; z", data)
        for link in ("https://example.invalid", "file:///etc", "../../other.md", "bad.md"):
            with self.assertRaisesRegex(ValueError, "unrecognized link"):
                guides.inline(f"[More]({link})")

    def test_guides_preserve_code_and_only_local_links(self):
        from html import unescape

        for name in guides.GUIDES:
            for lang, suffix in (("en", ".md"), ("cs", ".cs.md")):
                source = (kit.ROOT / "docs" / (name + suffix)).read_bytes()
                document = guides.render(name, lang, source)
                self.assertEqual(links.Navigation(document).lang, lang)
                self.assertNotIn(b"<script", document)
                original = re.findall(r"~~~(?:python|sh)\n(.+?)\n~~~", source.decode(), re.S)
                shown = [unescape(s) for s in re.findall(r"<pre><code>(.+?)</code></pre>", document.decode(), re.S)]
                self.assertEqual(shown, original)
                self.assertGreaterEqual(len(shown), 2)
                self.assertNotIn("~~~", document.decode())

    def test_links_require_matching_pages_fragments_and_data(self):
        pages = {"audit/review.html": b"<body>test</body>", "explore/reader-tasks/task.zip": b"task"}
        for name in ("index", *("guides/" + n for n in guides.GUIDES)):
            for language, suffix in (("en", ""), ("cs", ".cs")):
                pages[name + suffix + ".html"] = f'<html lang="{language}"><main id="main"></main></html>'.encode()
        payload = base64.b64encode(b"task").decode()
        page = f'<a href="../index.html#main">Home</a><a download="task.zip" href="data:application/zip;base64,{payload}">Task</a>'
        pages["explore/test.html"] = page.encode()
        self.assertEqual(links.check(pages), (10, 1, 1, 1))
        for bad in ("../index.html#other", "../absent.html", "https://example.invalid",
                    "//example.invalid/index.html", "%2e%2e/%2e%2e/index.html"):
            with self.subTest(href=bad), self.assertRaises(ValueError):
                links.check({**pages, "explore/test.html": f'<a href="{bad}">bad</a>'.encode()})
        with self.assertRaisesRegex(ValueError, "embedded ZIP differs"):
            links.check({**pages, "explore/reader-tasks/task.zip": b"other"})
        with self.assertRaisesRegex(ValueError, "duplicate page ID"):
            links.Navigation(b'<p id="main">A</p><p id="main">B</p>')
        with self.assertRaisesRegex(ValueError, "resource"):
            links.Navigation(b'<img src="remote">')

        app = "languages/Veritas-Languages.html"
        for lang, suffix in (("en", ""), ("cs", ".cs")):
            guide = "guides/review" + suffix + ".html"
            case = "../" + app + links.REVIEW_EXAMPLE + lang
            for dest in (case, case.replace("f08", "f09"), case.replace("set=en", "set=cs"),
                         case.replace("case=", "extra=test&case="), case + "x"):
                link = f'<a href="{dest.replace("&", "&amp;")}">Example</a>'.encode()
                candidate = {**pages, app: f'<div id="{lang}"></div>'.encode(), guide: link}
                with self.subTest(path=guide, href=dest):
                    if dest == case:
                        self.assertEqual(links.check(candidate, extra_pages=(app, guide)), (12, 2, 2, 1))
                    else:
                        with self.assertRaisesRegex(ValueError, "unexpected guide link"):
                            links.check(candidate, extra_pages=(app, guide))
        pages[app] = b'<div id="en"></div><div id="cs"></div>'
        for suffix, valid in (("trial#en", True), ("anchor&amp;set=en#en", True), ("trial#cs", False),
                              ("anchor&amp;set=cs#en", False), ("anchor&amp;set=en&amp;name=x#en", False),
                              ("trial&amp;table=x#en", False), ("../other#en", False)):
            link = f'<a href="{app}?guide={suffix}">Open</a>'.encode()
            candidate = {**pages, "index.html": pages["index.html"] + link}
            with self.subTest(href=link):
                if valid:
                    self.assertEqual(links.check(candidate, extra_pages=(app,)), (11, 2, 2, 1))
                else:
                    with self.assertRaisesRegex(ValueError, "unexpected guide link"):
                        links.check(candidate, extra_pages=(app,))
        with self.assertRaisesRegex(ValueError, "unexpected guide link"):
            links.check({**pages, "explore/test.html": f'<a href="../{app}?guide=trial#en">x</a>'.encode()},
                        extra_pages=(app,))
