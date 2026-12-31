"""Keep published 1.x shortcuts usable without forwarding any free-form field."""

from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qsl, urlsplit

from tools.studio import site
from veritas.studio import webpage

ROOT = Path(__file__).resolve().parents[1]
HOST = "https://tomasek98765-sys.github.io/veritas-table-bench/"


def published():
    docs = [*ROOT.glob("README*.md"), *(ROOT/"docs").rglob("*.md"), *(ROOT/"experiments").rglob("*.md")]
    links = set()
    for path in docs:
        for link in re.findall(re.escape(HOST) + r'(\?[^\\\s\)"<>]+)', path.read_text(encoding="utf-8")):
            links.add(link)
    return sorted(links)


def shortcuts(links):
    data = {"options": site.options(), "cases": [list(urlsplit(x)[3:]) for x in links]}
    js = """
        require('./tools/studio/shortcuts.js');
        const {options, cases} = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
        const results=cases.map(([s,h])=>VeritasShortcut('?'+s,h?'#'+h:'',options));
        process.stdout.write(JSON.stringify(results));
    """
    raw = subprocess.check_output(["node", "-e", js], cwd=ROOT, input=json.dumps(data).encode(), timeout=20)
    return json.loads(raw)


class WebEdition(unittest.TestCase):
    def test_self_contained_offline_edition_and_strict_web_hashes(self):
        offline = webpage.build().decode("utf-8")
        web = site.hosted().decode("utf-8")
        for token in ("VeritasShortcut", "classic.html?", "site-download", "site-classic", "/releases/latest"):
            self.assertNotIn(token, offline)
            self.assertIn(token, web)
        self.assertIn("connect-src 'none'", web)
        self.assertEqual(len(site.LINKS), 14)
        self.assertEqual(set(site.LINKS), set(webpage.LOCALES))
        for page in [offline, web]:
            policy, = re.findall(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)">', page)
            for tag in ("script", "style"):
                content, = re.findall(f"<{tag}>(.*?)</{tag}>", page, re.S)
                self.assertIn(f"{tag}-src 'sha256-{webpage.pin(content)}'", policy)
            self.assertNotIn("'unsafe-inline'", policy)
        for js, css in [("bad</SCRIPT>", ""), ("", "bad</STYLE>"), ("a\r\n", "")]:
            with self.assertRaises(ValueError):
                webpage.document(js, css)

    @unittest.skipUnless(shutil.which("node"), "needs Node.js")
    def test_every_documented_classic_deep_link(self):
        links = published()
        self.assertGreater(len(links), 65)
        for original, target in zip(links, shortcuts(links), strict=True):
            with self.subTest(original=original):
                before, after = urlsplit(original), urlsplit(target)
                self.assertEqual((after.scheme, after.netloc, after.path), ("", "", "classic.html"))
                self.assertEqual(sorted(parse_qsl(before.query)), sorted(parse_qsl(after.query)))
                self.assertEqual(before.fragment, after.fragment)

    @unittest.skipUnless(shutil.which("node"), "needs Node.js")
    def test_no_unknown_query_parameters_or_fragment_passthrough(self):
        rows = [
            ("#en", ""), ("?guide=unregistered#cs", ""), ("?guide=1&guide=trial", ""),
            ("?evidence=p02&replay=s01", ""), ("?models=0", ""), ("?try=1" + "&v=x"*300, ""),
            ("?replay=s49", ""), ("?evidence=e14", ""), ("?__proto__=yes", ""),
            ("?try=1&table=ward#en/private", "classic.html?try=1"),
            ("?reply=private&guide=1#ja", "classic.html?guide=1#ja"),
            ("?models=1&study=other#ar", "classic.html?models=1#ar"),
            ("?guide=anchor&set=cs&table=other&reader=PRIVATE&case=a12#private",
             "classic.html?guide=anchor&set=cs&case=a12"),
            ("?evidence=e01&view=compare&view=single#cs", "classic.html?evidence=e01#cs"),
            ("?replay=s48&model=own&answer=PRIVATE#id", "classic.html?replay=s48&model=own#id"),
        ]
        self.assertEqual(shortcuts([v[0] for v in rows]), [v[1] for v in rows])

    def test_stage_once_with_the_original_live_demo(self):
        with TemporaryDirectory() as work:
            folder = Path(work)/"candidate"
            hashes = site.stage(folder)
            self.assertEqual(hashes["classic.html"], site.CLASSIC)
            self.assertEqual(hashes["index.html"], sha256(site.hosted()).hexdigest())
            self.assertEqual({p.name: sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()}, hashes)
            with patch.object(site, "pages", return_value={"index.html": b"overwrite"}):
                with self.assertRaises((ValueError, FileExistsError)):
                    site.stage(folder)
            self.assertEqual(sha256((folder/"index.html").read_bytes()).hexdigest(), hashes["index.html"])
            with patch.object(site.page, "page", return_value=b"changed classic"):
                with self.assertRaisesRegex(ValueError, "archived"):
                    site.stage(folder.parent/"changed")


if __name__ == "__main__":
    unittest.main()
