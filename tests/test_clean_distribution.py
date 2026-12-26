"""Verify an exact fresh extraction separately from an active working directory."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools import collection, collection_verify
from veritas.protocol import digest


class CleanDistribution(unittest.TestCase):
    def setUp(self):
        room = TemporaryDirectory()
        self.addCleanup(room.cleanup)
        self.root = Path(room.name)
        self.files = {"verify.py": Path(collection_verify.__file__).read_bytes(),
                      "index.html": b"English", "index.cs.html": "Česky".encode(),
                      "nested/app.py": b"raise RuntimeError('must never import me')"}
        for path, data in self.files.items():
            dest = self.root / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        self.manifest = self.root / "SHA256SUMS"
        self.manifest.write_bytes(collection.manifest(self.files))
        self.pin = digest(self.manifest.read_bytes())

    def query(self, *args, status=0):
        proc = subprocess.run([sys.executable, "-IBS", "verify.py", "--json", *args],
                              cwd=self.root, capture_output=True)
        self.assertEqual((proc.returncode, proc.stderr), (status, b""))
        self.assertNotIn(str(self.root).encode(), proc.stdout)
        return json.loads(proc.stdout)

    def test_exact_fresh_package_and_separate_manifest_digest(self):
        info = self.query("--strict", "--manifest-sha256", self.pin)
        self.assertEqual(info, dict(schema="veritas-collection-check-v1", ok=True, files=4, strict=True,
                                    matched_supplied_digest=True, manifest_sha256=self.pin))
        self.assertFalse(self.query("--strict")["matched_supplied_digest"])
        self.assertFalse(self.query("--manifest-sha256", "0" * 64, status=1)["ok"])

    def test_additional_work_is_preserved_and_excluded_only_in_default_mode(self):
        for name in ("local.csv", "nested/sitecustomize.py", "nested/subfolder"):
            target = self.root / name
            if target.suffix:
                target.write_bytes(b"untouched")
            else:
                target.mkdir()
            self.assertEqual(collection_verify.verify(self.root, self.pin), 4)
            self.assertFalse(self.query("--strict", status=1)["ok"])
            if target.is_dir():
                target.rmdir()
            else:
                self.assertEqual(target.read_bytes(), b"untouched")
                target.unlink()
            self.assertEqual(collection_verify.verify(self.root, self.pin, strict=True), 4)

    def test_redirected_czech_output_survives_legacy_windows_encoding(self):
        env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONPATH": ""}
        check = subprocess.run([sys.executable, "-BS", "verify.py", "--strict"],
                               cwd=self.root, env=env, capture_output=True)
        self.assertEqual((check.returncode, check.stderr), (0, b""))
        self.assertIn("Počet ověřených souborů je 4.", check.stdout.decode("utf-8"))
        lab = subprocess.run([sys.executable, "-BS", "-m", "tools.lab", "--help"],
                             cwd=Path(__file__).resolve().parents[1], env=env, capture_output=True)
        self.assertEqual((lab.returncode, lab.stderr), (0, b""))
        self.assertIn("Porovnej dva systémy", lab.stdout.decode("utf-8"))

    def test_strict_check_uses_the_named_folder_even_when_script_is_called_through_a_link(self):
        with TemporaryDirectory() as work:
            alias = Path(work) / "alias"
            try:
                alias.symlink_to(self.root, target_is_directory=True)
            except (OSError, NotImplementedError):
                return
            check = subprocess.run([sys.executable, "-IBS", str(alias / "verify.py"), "--strict", "--json"],
                                   cwd=work, capture_output=True)
            self.assertEqual((check.returncode, check.stderr), (1, b""))
            self.assertFalse(json.loads(check.stdout)["ok"])

    def test_links_and_case_aliases_refused(self):
        self.manifest.write_bytes(collection.manifest({**self.files, "INDEX.html": b"English"}))
        with self.assertRaisesRegex(ValueError, "repeated"):
            collection_verify.verify(self.root)
        self.manifest.write_bytes(collection.manifest(self.files))
        target = self.root / "new"
        try:
            target.symlink_to(self.root, target_is_directory=True)
        except (OSError, NotImplementedError):
            return
        with self.assertRaisesRegex(ValueError, "unexpected"):
            collection_verify.verify(self.root, strict=True)

    def test_changed_files_fail_even_when_extras_are_allowed(self):
        (self.root / "index.html").write_bytes(b"changed")
        for options in ([], ["--strict"]):
            self.assertFalse(self.query(*options, status=1)["ok"])
        self.manifest.write_bytes(collection.manifest({**self.files, "index.html": b"changed"}))
        self.assertTrue(self.query("--strict")["ok"])
        self.assertFalse(self.query("--strict", "--manifest-sha256", self.pin, status=1)["ok"])


if __name__ == "__main__":
    unittest.main()
