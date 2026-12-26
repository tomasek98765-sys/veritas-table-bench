from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools import verify_release as checker
from tools.collection_verify import audit
from tools.world.portable import ROOT
from veritas import __version__
from veritas.world.catalog import CATALOG
from veritas.world import LANGUAGES
from tools.world.package import KIT, PAGE, PROGRAM, write
from veritas.world.results import restore
from veritas.protocol import digest


class LanguagePackage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.kit = cls.root / "kit"
        write(cls.kit)
        cls.folder = cls.kit / KIT

    def test_exact_download_and_safe_rebuild(self):
        manifest = (self.folder / "SHA256SUMS").read_bytes()
        check = audit(self.folder, digest(manifest), strict=True)
        self.assertTrue(check["ok"])
        self.assertEqual(check["files"], 17)
        path = self.kit / (KIT + ".zip")
        with ZipFile(path) as zipped:
            self.assertIsNone(zipped.testzip())
            self.assertEqual(len(zipped.namelist()), 18)
            for name in zipped.namelist():
                self.assertTrue(name.startswith(KIT + "/"))
                self.assertNotIn("..", name)
                self.assertEqual(zipped.read(name), (self.kit / name).read_bytes())
        with self.assertRaises(ValueError):
            write(self.kit)
        self.assertEqual((self.folder / "SHA256SUMS").read_bytes(), manifest)

    def test_language_shortcuts_and_boundaries(self):
        for file in ("index.html", "index.cs.html"):
            html = (self.folder / file).read_text(encoding="utf-8")
            self.assertNotIn("<script", html)
            self.assertNotIn("http://", html)
            self.assertNotIn("https://", html)
            links = re.findall(r'href="([^"]+)"', html)
            self.assertEqual({name.split("#")[1] for name in links if "#" in name}, set(LANGUAGES))
            for link in links:
                self.assertTrue((self.folder / link.split("#")[0]).is_file())
            self.assertEqual(html.count(PAGE + "#"), len(LANGUAGES))
            self.assertIn(PAGE, links)
        example = self.folder / "example"
        self.assertEqual([x.name for x in (example / "reader").iterdir()], ["requests.jsonl"])
        project, rules = restore((example / "workspace.json").read_bytes())
        self.assertEqual(rules, [{"rule": "id"}, {"rule": "both"}])
        self.assertEqual((example / "reader/requests.jsonl").read_bytes(), project.requests())
        audit_record = json.loads((self.folder / "checks/languages.json").read_bytes())
        self.assertEqual(audit_record["packet_sha256"]["text/match"], project.packet.sha256)

    def test_release_checks_still_apply_with_a_recomputed_kit_manifest(self):
        parts = {p.relative_to(self.folder).as_posix(): p.read_bytes()
                 for p in self.folder.rglob("*") if p.is_file() and p.name != "SHA256SUMS"}
        modules = set(checker.contents(parts[PROGRAM])) - {"__main__.py"}
        source = {name: (ROOT / name).read_bytes() for name in modules | {
            PAGE, "tools/world/README.md", "tools/world/README.cs.md",
            "tools/collection_verify.py", "tools/world/vendor/NOTICE.txt"}}
        homes = {f: parts[f].replace(f'href="{PAGE}'.encode(), f'href="languages/{PAGE}'.encode())
                 for f in ("index.html", "index.cs.html")}

        def verify(kit, original=source, menus=homes):
            entries = {"languages/" + k: v for k, v in kit.items()}
            entries["languages/SHA256SUMS"] = checker.inventory(kit)
            checker.check_languages({**menus, **entries}, original, __version__)

        verify(parts)
        for key in (PAGE, "README.cs.md", "example/reader/requests.jsonl", "example/reader/answers.jsonl",
                    "vendor/NOTICE.txt", "verify.py"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify({**parts, key: parts.get(key, b"") + b"\n"})
        with self.assertRaisesRegex(ValueError, "modules"):
            verify(parts, {**source, "veritas/world/cli.py": b"changed"})
        with self.assertRaisesRegex(ValueError, "shortcut"):
            verify(parts, menus={**homes, "index.cs.html": homes["index.cs.html"].replace(b"#ja", b"#xx")})

    def test_redirected_language_names_use_utf8_with_a_legacy_default(self):
        cmd = ("import sys, runpy\n"
               "sys.stdout.reconfigure(encoding='ascii')\n"
               "sys.argv = sys.argv[1:]\n"
               "runpy.run_path(sys.argv[0], run_name='__main__')\n")
        result = subprocess.run([sys.executable, "-IBS", "-c", cmd, PROGRAM, "languages"],
                                cwd=self.folder, capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = [line.split("\t")[:2] for line in result.stdout.decode("utf-8").splitlines()]
        self.assertEqual(rows, [[code, CATALOG[code]["name"]] for code in LANGUAGES])

    def test_extracted_cli_walkthrough(self):
        def run(*cmd):
            result = subprocess.run([sys.executable, "-IBS", "-X", "utf8", *cmd], cwd=self.folder,
                                    capture_output=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout

        run("verify.py", "--strict")
        self.assertEqual(len(run(PROGRAM, "languages").decode().splitlines()), len(LANGUAGES))
        run(PROGRAM, "practice", "--out", "../practice")
        run(PROGRAM, "build", "--table", "example/table.csv", "--languages", "de,ja",
            "--prompts", "en", "--track", "text", "--out", "../pair")
        run(PROGRAM, "score", "../practice/workspace.json", "../practice/practice-id.jsonl",
            "../practice/practice-both.jsonl", "--out", "../scored")
        run(PROGRAM, "verify", "../scored/workspace.json", "--requests",
            "../scored/reader/requests.jsonl", "--report", "../scored/report.json")
        actual, _ = restore((self.kit / "pair/workspace.json").read_bytes())
        self.assertEqual(actual.codes, ["de", "ja"])
        self.assertEqual(actual.prompts, "en")
        self.assertEqual(len(actual.cases), 24)


if __name__ == "__main__":
    unittest.main()
