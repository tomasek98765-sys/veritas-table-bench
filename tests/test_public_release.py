"""Protect the distribution/engine boundary and the data-only verification path."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
import unittest
from zipfile import ZipFile, ZipInfo

from tools import engine_030, package_operator, public_release, verify_release
from veritas import STUDY_VERSION, __version__
from veritas.archive import REPORT_VERSIONS
from veritas.protocol import digest, encoded
from veritas.study import example_system

ROOT = Path(__file__).resolve().parents[1]


class ReleaseBoundary(unittest.TestCase):
    def test_dashboard_and_study_versions_are_separate(self):
        self.assertEqual(__version__, "0.4.0")
        self.assertEqual(STUDY_VERSION, "0.3.0")
        self.assertEqual(example_system("both")["revision"], STUDY_VERSION)
        self.assertEqual(REPORT_VERSIONS[-2:], (STUDY_VERSION, __version__))
        self.assertEqual(public_release.BASE, "Veritas-0.4.0")
        self.assertEqual(public_release.WHEEL, "veritas_table_bench-0.4.0-py3-none-any.whl")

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
            verify_release.collection_source(source, __version__, None)
        del source["SHA256SUMS"]
        source["SHA256SUMS"] = verify_release.inventory(source)
        with self.assertRaisesRegex(ValueError, "registered content"):
            verify_release.collection_source(source, __version__, None)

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
        for name in ("README.md", "README.cs.md"):
            raw = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn("**Veritas-0.4.0.zip**", raw)
            self.assertIn("**index.cs.html**", raw)
            self.assertIn("**Source code (zip)**", raw)
            self.assertIn("/releases/tag/v0.3.0", raw)
        entry = (ROOT / "OPEN-ME.txt").read_text(encoding="utf-8")
        self.assertIn("docs/demo/Names.html", entry)
        self.assertIn("docs/demo/Districts-576.html", entry)
