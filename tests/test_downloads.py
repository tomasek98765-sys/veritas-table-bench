"""Keep the two download guides in sync with the packages they describe."""

from io import BytesIO
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools.package_release import check_source_archive, reader_download, write_zip
from veritas import __version__
from veritas.protocol import Study, suites

ROOT = Path(__file__).resolve().parents[1]
# Keep stable links when testing the next development version.
PUBLISHED = "1.9.0"
BASE = f"https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v{PUBLISHED}/"


class DownloadTests(unittest.TestCase):
    def source_archive(self, entries):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "example.tar.gz"
        with tarfile.open(path, "w:gz") as archive:
            for name, data in entries:
                info = tarfile.TarInfo(f"veritas_table_bench-{__version__}/{name}")
                info.size = len(data)
                archive.addfile(info, BytesIO(data))
        return path

    def test_source_distribution_requires_the_data_needed_for_offline_replays(self):
        sources = {"examples/study/depots/CASES.sha256": b"fixture checksum",
                   "examples/study/wording/WORDINGS.md": b"fixture report",
                   "docs/wordings-en.svg": b"fixture chart", "requirements-models.txt": b"dependencies"}
        snapshot = dict(sources, **{".gitignore": b"", ".github/workflows/ci.yml": b""})
        metadata = [("PKG-INFO", b"fixture"), ("setup.cfg", b""),
                    ("veritas_table_bench.egg-info/SOURCES.txt", b"")]
        path = self.source_archive([*sources.items(), *metadata])
        self.assertEqual(check_source_archive(path, snapshot), 4)
        for name in sources:
            with self.subTest(name=name):
                path = self.source_archive([(n, d) for n, d in sources.items() if n != name])
                with self.assertRaisesRegex(ValueError, "is missing") as exc:
                    check_source_archive(path, snapshot)
                self.assertIn(name, str(exc.exception))

    def test_source_distribution_catches_changed_duplicate_and_untracked_files(self):
        actual = [("docs/study.md", b"checked")]
        for entries, reason in (([("docs/study.md", b"changed")], "changed"),
                                (actual + actual, "unexpected"),
                                (actual + [("runs/example.json", b"result")], "extra file")):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                check_source_archive(self.source_archive(entries), dict(actual))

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
                panels = [part.split("</details>", 1)[0] for part in guide.split("<details>")[1:]]
                downloads, = [body for body in panels if f"{BASE}Veritas-{PUBLISHED}.zip" in body]
                self.assertLess(guide.index(downloads), guide.index("## "))
                self.assertEqual(downloads.count("/heads/downloads/"), 2)
                self.assertIn(f"]({BASE}Veritas-Languages-{PUBLISHED}.zip)", downloads)
                self.assertIn(f"]({BASE}Veritas-{PUBLISHED}.zip)", downloads)
                self.assertNotIn("](Veritas-Languages.html)", downloads)
                self.assertIn("**Veritas-Languages.html**", downloads)
                self.assertIn("**index.html**", downloads)
                self.assertIn("**Source code (zip)**", downloads)
                self.assertIn("](docs/downloads.md", downloads)
                for file in ("SHA256SUMS", f"veritas_table_bench-{PUBLISHED}-py3-none-any.whl"):
                    self.assertIn(f"]({BASE}{file})", guide)
                # The source and classic dashboard belong in the detailed guide.
                more = (ROOT / "docs/downloads.md").read_text(encoding="utf-8")
                self.assertIn("](../Veritas-Languages.html)", more)
                self.assertIn(f"]({BASE}Veritas-{PUBLISHED}.html)", more)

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
