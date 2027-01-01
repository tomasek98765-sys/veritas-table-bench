"""Protect the distribution/engine boundary and the data-only verification path."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo

from tools import collection, engine_030, package_operator, public_release, verify_release
from veritas import CLASSIC_VERSION, STUDY_VERSION, __version__, studio
from veritas.archive import REPORT_VERSIONS
from veritas.junit import write_junit
from veritas.protocol import digest, encoded
from veritas.study import example_system
from veritas.study_checks import Checks, write_checks

ROOT = Path(__file__).resolve().parents[1]


class ReleaseBoundary(unittest.TestCase):
    def test_junit_bytes_survive_a_windows_text_writer(self):
        # ElementTree opens path arguments in native text mode. Reproduce the
        # Windows default on every platform without changing the saved hashes.
        def windows_open(path, mode, **kwargs):
            kwargs.setdefault("newline", "\r\n")
            return open(path, mode, **kwargs)

        with TemporaryDirectory() as work, patch.object(ET, "open", windows_open, create=True):
            out = Path(work)
            items = {"a": {"passed": False, "errors": ["wrong_value"]}}
            write_junit(out / "regular.xml", {"runs": [{"name": "checks", "items": items}]})
            case = {"run": 1, "request": "a", "passed": False}
            write_checks(out, {}, [case], None, Checks(), junit=True, save_changes=False)
            for name in ("regular.xml", "junit.xml"):
                with self.subTest(name=name):
                    raw = (out / name).read_bytes()
                    self.assertIn(b"?>\n<testsuites", raw)
                    self.assertNotIn(b"\r", raw)
                    self.assertEqual(len(ET.fromstring(raw).findall(".//failure")), 1)

    def test_stable_boundary_covers_the_exact_multilingual_program_and_examples(self):
        from tools.world.portable import program
        with ZipFile(BytesIO(program())) as executable:
            expected = {p for p in executable.namelist() if p.startswith("veritas/world/")}
        self.assertEqual(expected, {p for p in collection.ADDITIONS if p.startswith("veritas/world/")})
        self.assertEqual({p for p in collection.ADDITIONS if p.startswith("examples/")},
                         {"examples/value-exercise.csv", "examples/review/places.csv"})
        self.assertTrue(all((ROOT / path).is_file() for path in collection.ADDITIONS))

    def test_dashboard_and_study_versions_are_separate(self):
        self.assertEqual(__version__, "2.0.0rc2")
        self.assertEqual(studio.__version__, __version__)
        self.assertEqual(CLASSIC_VERSION, "1.9.0")
        self.assertNotIn(__version__, REPORT_VERSIONS)
        self.assertEqual(STUDY_VERSION, "0.3.0")
        self.assertEqual(example_system("both")["revision"], STUDY_VERSION)
        self.assertEqual(REPORT_VERSIONS[-17:], (
            STUDY_VERSION, "0.4.0", "0.5.0", "0.6.0", "0.7.0", "0.8.0", "0.9.0", "1.0.0", "1.1.0", "1.2.0",
            "1.3.0", "1.4.0", "1.5.0", "1.6.0", "1.7.0", "1.8.0", CLASSIC_VERSION))
        self.assertEqual(public_release.BASE, "Veritas-1.9.0")
        self.assertEqual(public_release.WHEEL, "veritas_table_bench-1.9.0-py3-none-any.whl")

    def test_entry_points_and_layout_are_the_only_changes_to_the_pinned_assets(self):
        for path, (addition, expected) in engine_030.START_LINKS.items():
            raw = (ROOT / path).read_bytes()
            with self.subTest(path=path):
                self.assertEqual(digest(engine_030.original(path, raw)), expected)
                for other in (raw + b"\n", raw.replace(addition, b""), raw + addition):
                    with self.assertRaises(ValueError):
                        engine_030.original(path, other)

    def test_classic_engine_is_pinned_before_reconstructing_the_study_engine(self):
        for path, pin in engine_030._CLASSIC_PINS.items():
            raw = (ROOT / path).read_bytes()
            with self.subTest(path=path):
                self.assertEqual(digest(engine_030.classic_member(path, raw)), pin)
                for other in (raw + b"# changed\n", raw.replace(b"CLASSIC_VERSION", b"__version__", 1)):
                    with self.assertRaises(ValueError):
                        engine_030.classic_member(path, other)
                    with self.assertRaises(ValueError):
                        engine_030.original(path, other)

    def test_junit_portability_preserves_the_original_scorer(self):
        for path, (_, expected) in engine_030.XML_OUTPUTS.items():
            raw = (ROOT / path).read_bytes()
            with self.subTest(path=path):
                self.assertEqual(digest(engine_030.original(path, raw)), expected)
                for other in (raw + b"# changed\n", raw.replace(b"ET.tostring", b"render_xml")):
                    with self.assertRaises(ValueError):
                        engine_030.original(path, other)

    def test_operator_and_original_engine_are_pinned_to_their_actual_sources(self):
        for name, expected in engine_030.OPERATOR_SHA.items():
            raw = (ROOT / name).read_bytes()
            with self.subTest(path=name):
                self.assertEqual(sha256(engine_030.original(name, raw)).hexdigest(), expected)
                with self.assertRaises(ValueError):
                    engine_030.original(name, raw + b"# change\n")
        inputs = {path: digest(data) for path, data in package_operator.runtime().items()}
        self.assertEqual(digest(encoded(inputs)),
                         "63ff865671cb19d8b15a1c1ab39fa476ca9eb8906e2f2e43f1769ace65d0be71")

    def test_only_the_version_references_migrate_in_study_modules(self):
        for name in engine_030.STUDY_MODULES:
            raw = (ROOT / name).read_bytes()
            with self.subTest(path=name):
                original = engine_030.original(name, raw)
                self.assertEqual(original.replace(b"__version__", b"STUDY_VERSION"), raw)
                with self.assertRaises(ValueError):
                    engine_030.original(name, raw.replace(b"STUDY_VERSION", b"OTHER_VERSION", 1))
        # Unreviewed code changes must remain visible for the original digest comparison.
        changed = (ROOT / "veritas/study_metrics.py").read_bytes() + b"# new scoring\n"
        self.assertTrue(engine_030.original("veritas/study_metrics.py", changed).endswith(b"# new scoring\n"))

    def test_manifest_and_rehashed_evidence_are_distinct_checks(self):
        source = {"evidence/order/results.json": b"{}", "developer/veritas/__init__.py": b"raise SystemExit\n"}
        source["SHA256SUMS"] = verify_release.inventory(source)
        source["evidence/order/results.json"] = b"null"
        with self.assertRaisesRegex(ValueError, "manifest"):
            verify_release.collection_source(source, CLASSIC_VERSION, None)
        del source["SHA256SUMS"]
        source["SHA256SUMS"] = verify_release.inventory(source)
        with self.assertRaisesRegex(ValueError, "registered content"):
            verify_release.collection_source(source, CLASSIC_VERSION, None)

    def test_nonportable_paths_and_links_in_downloads_are_rejected(self):
        for names in (["dataset", "DataSet"], ["folder:stream"], ["../abc"], ["link"]):
            with self.subTest(names=names):
                buf = BytesIO()
                with ZipFile(buf, "w") as archive:
                    for name in names:
                        item = ZipInfo(name)
                        item.create_system = 3
                        item.external_attr = (0o120777 if name == "link" else 0o100644) << 16
                        archive.writestr(item, b"example")
                with self.assertRaisesRegex(ValueError, "path"):
                    verify_release.contents(buf.getvalue())

    def test_study_downloads_and_credit_files_stay_together(self):
        notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
        for directory in ("names", "districts", "cells", "filters"):
            path = "experiments/" + directory + "/CREDIT.txt"
            self.assertIn("(" + path + ")", notice)
            self.assertIn("CC BY 4.0", (ROOT / path).read_text(encoding="utf-8"))

    def test_guide_distinguishes_the_complete_zip_from_automatic_source_downloads(self):
        from tests.test_downloads import PUBLISHED

        detailed = (ROOT / "docs/downloads.md").read_text(encoding="utf-8")
        for section in detailed.split("## Jak ověřit stažený soubor"):
            self.assertIn(f"**Veritas-{PUBLISHED}.zip**", section)
            self.assertIn("**Source code (zip)**", section)
            self.assertIn("/releases/tag/v0.3.0", section)
        for name in ("README.md", "README.cs.md"):
            raw = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn(f"/downloads/v{PUBLISHED}/Veritas-{PUBLISHED}.zip)", raw)
            self.assertIn("**index.cs.html**", raw)
            self.assertIn("**Source code (zip)**", raw)
            self.assertIn("](docs/downloads.md", raw)
            self.assertNotIn("/releases/tag/v0.3.0", raw)
        entry = (ROOT / "OPEN-ME.txt").read_text(encoding="utf-8")
        self.assertIn("docs/demo/Names.html", entry)
        self.assertIn("docs/demo/Districts-576.html", entry)
