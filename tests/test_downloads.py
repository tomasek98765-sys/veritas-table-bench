"""Keep the two download guides in sync with the packages they describe."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools.package_release import reader_download, write_zip
from veritas import __version__
from veritas.protocol import Study, suites

ROOT = Path(__file__).resolve().parents[1]
# Keep the current public links usable while a newer build is tested locally.
PUBLISHED = "0.3.0.dev10"
BASE = f"https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v{PUBLISHED}/"


class DownloadTests(unittest.TestCase):
    def test_reader_archives_exclude_solutions_and_refuse_extra_files(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            packet = root / "inputs"
            packet.mkdir()
            study = Study.create(suites("challenge"))
            study.packet.write(packet)
            archive = root / "Example-20.zip"
            self.assertEqual(reader_download(packet, archive, 20), archive.read_bytes())
            with ZipFile(archive) as z:
                self.assertEqual(set(z.namelist()), {"Example-20/packet.json", "Example-20/TASK.txt",
                                                     "Example-20/requests.jsonl"})
                z.extractall(root)
            study.verify(root / "Example-20")
            with self.assertRaisesRegex(ValueError, "expected 500"):
                reader_download(packet, root / "wrong.zip", 500)
            (packet / "answers.jsonl").write_text("private", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "inventory"):
                reader_download(packet, root / "unsafe.zip", 20)
            self.assertFalse((root / "unsafe.zip").exists())

    def test_both_guides_point_to_the_current_download_directory(self):
        for name in ("README.md", "README.cs.md"):
            with self.subTest(guide=name):
                guide = (ROOT / name).read_text(encoding="utf-8")
                self.assertIn(f"**{__version__}**", guide)
                line, = [row for row in guide.splitlines() if "/heads/downloads/" in row]
                self.assertIn(f"· {PUBLISHED} ·", line)
                self.assertEqual(line.count("/heads/downloads/"), 3)
                for file in (f"Veritas-{PUBLISHED}.zip", "SHA256SUMS",
                             f"veritas_table_bench-{PUBLISHED}-py3-none-any.whl"):
                    self.assertIn(f"]({BASE}{file})", line)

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
