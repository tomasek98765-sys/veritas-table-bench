"""Keep the two download guides in sync with the packages they describe."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools.package_release import write_zip
from veritas import __version__

ROOT = Path(__file__).resolve().parents[1]


class DownloadTests(unittest.TestCase):
    def test_both_guides_point_to_the_current_download_directory(self):
        for name in ("README.md", "README.cs.md"):
            with self.subTest(guide=name):
                guide = (ROOT / name).read_text(encoding="utf-8")
                for file in (f"Veritas-{__version__}.zip", "SHA256SUMS",
                             f"veritas_table_bench-{__version__}-py3-none-any.whl"):
                    self.assertIn(f"/downloads/v{__version__}/{file})", guide)

    def test_the_zip_is_portable_and_independent_of_file_order_and_location(self):
        files = {"START.html": b"<html>demo</html>", "CS-EN.html": "Příklady".encode(),
                 "docs/usage.md": b"# Veritas", "OPEN-ME.txt": b"Start"}
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "second").mkdir()
            name = f"Veritas-{__version__}.zip"
            first, second = root / name, root / "second" / name
            write_zip(first, files)
            write_zip(second, dict(reversed(list(files.items()))))
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with ZipFile(first) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(archive.namelist(), [f"{first.stem}/{key}" for key in sorted(files)])
                for file, content in files.items():
                    self.assertEqual(archive.read(f"{first.stem}/{file}"), content)
            with self.assertRaises(FileExistsError):
                write_zip(first, files)
