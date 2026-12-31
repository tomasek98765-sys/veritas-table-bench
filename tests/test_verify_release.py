"""Local archives are inspected as data. The checker never imports the download."""

import base64
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

from tools import verify_release as checker
from tools.package_release import write_wheel
from veritas import CLASSIC_VERSION, __version__
from veritas.protocol import TASK


def archive(files, prefix=""):
    output = BytesIO()
    with ZipFile(output, "w") as z:
        for name, body in files.items():
            z.writestr(prefix + name, body)
    return output.getvalue()


def wheel(version, code, valid=True, *, queries=None, tables=None):
    info = f"veritas_table_bench-{version}.dist-info/"
    files = {"veritas/__init__.py": code, info + "METADATA": f"Version: {version}\n".encode()}
    if queries is not None:
        files["veritas/_depots/queries.csv"] = queries
    for filename, raw in (tables or {}).items():
        files["veritas/_tables/" + filename] = raw
    record = ""
    for name, body in files.items():
        digest = base64.urlsafe_b64encode(sha256(body).digest()).decode().rstrip("=")
        record += f"{name},sha256={digest},{len(body)}\n"
    files[info + "RECORD"] = record + info + "RECORD,,\n" if valid else ""
    return archive(files)


class DownloadVerification(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.manifest = self.folder / "SHA256SUMS"
        self.commit = "1" * 40
        self.version = CLASSIC_VERSION
        self.code = f'__version__ = "{self.version}"\nraise RuntimeError("never import downloads")\n'.encode()
        self.package_code = f'__version__ = "{__version__}"\nraise RuntimeError("never import wheels")\n'.encode()
        self.body = b"fixture request\n"
        self.digest = sha256(self.body).hexdigest()
        mapping = patch.dict(checker.PACKETS, {"Example-1": self.digest}, clear=True)
        mapping.start()
        self.addCleanup(mapping.stop)
        manifest = {"count": 1, "protocol": "veritas-single-turn-v1", "requests_sha256": self.digest}
        self.data = {"packet.json": json.dumps(manifest, separators=(",", ":")).encode() + b"\n",
                     "requests.jsonl": self.body, "TASK.txt": TASK.encode()}

    def test_release_wheel_is_independent_of_build_umask_and_file_order(self):
        source = {"veritas/__init__.py": self.package_code}
        original = checker.contents(wheel(__version__, self.package_code))
        outputs = []
        for mode, names in [(0o600, sorted(original)), (0o644, sorted(original, reverse=True))]:
            stream = BytesIO()
            with ZipFile(stream, "w") as archive_file:
                for name in names:
                    item = ZipInfo(name, (2026, 1, 1, 12, 0, mode % 8))
                    item.create_system = 3
                    item.external_attr = (0o100000 | mode) << 16
                    archive_file.writestr(item, original[name])
            path = self.folder / f"{mode}.whl"
            write_wheel(path, stream.getvalue(), source)
            outputs.append(path.read_bytes())
            self.assertEqual(checker.contents(outputs[-1]), original)
            with ZipFile(path) as stable:
                self.assertIsNone(stable.testzip())
                self.assertEqual(stable.namelist()[0], "veritas/__init__.py")
                self.assertTrue(stable.namelist()[-1].endswith(".dist-info/RECORD"))
                self.assertEqual({i.external_attr >> 16 for i in stable.infolist()}, {0o100644})
            with self.assertRaises(FileExistsError):
                write_wheel(path, outputs[-1], source)
        self.assertEqual(outputs[0], outputs[1])

    def test_unverified_wheel_never_becomes_a_release_file(self):
        source = {"veritas/__init__.py": self.package_code}
        dest = self.folder / "result.whl"
        for payload in (wheel(__version__, self.package_code, valid=False), wheel(__version__, self.package_code + b"# edit")):
            with self.assertRaises(ValueError):
                write_wheel(dest, payload, source)
            self.assertFalse(dest.exists())

    @staticmethod
    def welcome():
        links = "".join(f'<a href="{item}">{item}</a>' for item in
                        ("#cs", "#en", "Veritas.html", "START.html", "CS-EN.html", "STUDY.html"))
        links += '<a href="reader-tasks/Example-1.zip" download="Example-1.zip">Example</a>'
        return "".join(f'<article id="{lang}" lang="{lang}">{links}</article>'
                       for lang in ("cs", "en")).encode()

    def build(self, *, current=True, changed_wheel=b"", valid_wheel=True, different_page=False, index=None):
        v = self.version if current else "0.3.0.dev10"
        base = "Veritas-" + v
        code = self.code if current else f'__version__ = "{v}"\n'.encode()
        source = {"START.html": b"starter", "CS-EN.html": b"pairs", "veritas/__init__.py": code,
                  "BUILD.txt": f"Veritas Table Bench {v}\nGit commit {self.commit}\n".encode()}
        files = {f"veritas_table_bench-{v}-py3-none-any.whl": wheel(v, code + changed_wheel, valid_wheel)}
        if current:
            packet = archive(self.data, "Example-1/")
            text = base64.b64encode(packet).decode()
            page = f'<a download="Example-1.zip" href="data:application/zip;base64,{text}">Task</a>'.encode()
            source["reader-tasks/Example-1.zip"] = packet
            source["STUDY.html"] = b"study"
            source["Veritas.html"] = page
            source["index.html"] = self.welcome() if index is None else index
            files[base + ".html"] = page + (b" " if different_page else b"")
            language = (Path(__file__).resolve().parents[1] / checker.LANGUAGE_PAGE).read_bytes()
            source[checker.LANGUAGE_PAGE] = language
            small = f"Veritas-Languages-{v}"
            files[small + ".zip"] = archive({checker.LANGUAGE_PAGE: language}, small + "/")
        files[base + ".zip"] = archive(source, base + "/")
        lines = []
        for name, data in files.items():
            (self.folder / name).write_bytes(data)
            lines.append(f"{sha256(data).hexdigest()}  {name}\n")
        self.manifest.write_bytes("".join(lines).encode())
        return sha256(self.manifest.read_bytes()).hexdigest()

    def test_local_index_is_checked_in_each_language_before_any_link_is_opened(self):
        good = self.welcome()
        for altered in (b"", good.replace(b"STUDY.html", b"missing.html", 1),
                        good.replace(b"reader-tasks/", b"../../", 1),
                        good.replace(b'download="Example-1.zip"', b'download="answers.zip"', 1),
                        good.replace(b'lang="cs"', b'lang="en"'),
                        good + b'<base href="https://example.invalid/">', good + b"<script></script>"):
            with self.subTest(index=altered), self.assertRaisesRegex(ValueError, "index.html"):
                checker.verify(self.folder, expected=self.build(index=altered))

    def test_all_downloads_checked_without_executing_archived_code(self):
        pin = self.build()
        result = checker.verify(self.folder, expected=pin, commit=self.commit)
        self.assertEqual(result["declared_commit"], self.commit)
        self.assertEqual(result["manifest_sha256"], pin)
        self.assertEqual(len(result["files"]), 4)
        self.assertEqual(len(list(self.folder.iterdir())), 5)

    def test_only_the_reviewed_offline_page_can_go_in_the_small_zip(self):
        self.build()
        name = f"Veritas-Languages-{self.version}.zip"
        self.assertEqual(checker.verify(self.folder, only="languages")["files"], [name])
        html = (Path(__file__).resolve().parents[1] / checker.LANGUAGE_PAGE).read_bytes()
        for bad in ({checker.LANGUAGE_PAGE: html+b"edited"}, {checker.LANGUAGE_PAGE: html, "x": b"private"}):
            raw = archive(bad, name[:-4]+"/")
            (self.folder / name).write_bytes(raw)
            rows = self.manifest.read_text().splitlines()
            self.manifest.write_text("".join(
                (sha256(raw).hexdigest()+"  "+name if row.endswith(name) else row)+"\n" for row in rows))
            with self.assertRaisesRegex(ValueError, "language download"):
                checker.verify(self.folder, only="languages")

    def test_check_a_single_download_without_the_other_artifacts(self):
        self.build()
        for name in self.folder.iterdir():
            if name.suffix in (".whl", ".zip"):
                name.unlink()
        result = checker.verify(self.folder, only="html")
        self.assertEqual(len(result["files"]), 1)
        self.assertIsNone(result["declared_commit"])
        with self.assertRaisesRegex(ValueError, "requires the ZIP"):
            checker.verify(self.folder, only="html", commit=self.commit)
        with self.assertRaisesRegex(ValueError, "regular file"):
            checker.verify(self.folder)

    def test_public_starter_release_without_a_standalone_page(self):
        self.build(current=False)
        self.assertEqual(len(checker.verify(self.folder)["files"]), 2)
        with self.assertRaisesRegex(ValueError, "unavailable"):
            checker.verify(self.folder, only="html")

    def test_bad_digest_file_version_and_declared_commit_are_refused(self):
        self.build()
        with self.assertRaisesRegex(ValueError, "saved digest"):
            checker.verify(self.folder, expected="f" * 64)
        with self.assertRaisesRegex(ValueError, "unexpected source commit"):
            checker.verify(self.folder, commit="f" * 40)
        next(self.folder.glob("*.html")).write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            checker.verify(self.folder)
        value = self.manifest.read_bytes()
        for wrong in (value.replace(b"Veritas-", b"../Veritas-"), value.replace(b".html", b".zip"),
                      value.replace(b"py3-none-any.whl", b"unknown.whl")):
            self.manifest.write_bytes(wrong)
            with self.assertRaises(ValueError):
                checker.verify(self.folder)

    def test_manifest_alone_cannot_hide_different_pages_or_a_wheel_from_another_build(self):
        for opts, reason in ((dict(different_page=True), "page and ZIP differ"),
                             (dict(changed_wheel=b"extra"), "code or datasets differ"),
                             (dict(valid_wheel=False), "RECORD")):
            self.build(**opts)
            with self.subTest(opts=opts), self.assertRaisesRegex(ValueError, reason):
                checker.verify(self.folder)

    def test_wheel_has_the_exact_public_wordings_declared_in_the_source(self):
        package = {"veritas/__init__.py": self.code,
                   "pyproject.toml": b'"veritas._depots" = ["queries.csv"]'}
        wheel_data = wheel(self.version, self.code, queries=b"example wording\n")
        with self.assertRaisesRegex(ValueError, "missing Depots"):
            checker.check_wheel(wheel_data, self.version, package)
        package["examples/study/evidence/queries.csv"] = b"example wording\n"
        checker.check_wheel(wheel_data, self.version, package)
        for missing in (None, b"different wording\n"):
            with self.subTest(queries=missing), self.assertRaisesRegex(ValueError, "datasets differ"):
                checker.check_wheel(wheel(self.version, self.code, queries=missing), self.version, package)

    def test_both_table_overlap_files_must_match_the_source_zip(self):
        package = {"veritas/__init__.py": self.code, "pyproject.toml": b'"veritas._tables"'}
        table_data = {"questions.csv": b"questions", "tables.csv": b"rows"}
        archive = wheel(self.version, self.code, tables=table_data)
        with self.assertRaisesRegex(ValueError, "missing Tables-576"):
            checker.check_wheel(archive, self.version, package)
        for filename, raw in table_data.items():
            package["examples/study/tables/evidence/" + filename] = raw
        checker.check_wheel(archive, self.version, package)
        for filename in table_data:
            corrupt = {**table_data, filename: b"changed"}
            with self.subTest(filename=filename), self.assertRaisesRegex(ValueError, "datasets differ"):
                checker.check_wheel(wheel(self.version, self.code, tables=corrupt), self.version, package)

    def test_changed_question_instructions_metadata_or_extra_answer_file_are_detected(self):
        for key, reason in (("requests.jsonl", "published requests"), ("TASK.txt", "instructions"),
                            ("answers.jsonl", "unexpected files"), ("packet.json", "metadata")):
            with patch.dict(self.data, {key: b"changed\n"}):
                self.build()
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, reason):
                    checker.verify(self.folder)
