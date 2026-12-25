"""Direct use of downloaded reader tasks across preparation, collection and scoring."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

from tools.package_release import reader_download
from veritas.cli import main
from veritas.protocol import Requests, Study, encoded, suites
from veritas.study import example


class StudyZipTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.study = Study.create(suites("challenge"))
        self.subject = self.root / "Soubor pro čtení.zip"
        self.folder = self.root / "data"
        self.folder.mkdir()
        self.study.packet.write(self.folder)
        self.files = {item.name: item.read_bytes() for item in self.folder.iterdir()}

    def command(self, action, *args, status=0):
        log = io.StringIO()
        with redirect_stderr(log), redirect_stdout(log):
            actual = main(["study", action, *map(str, args)])
        self.assertEqual(actual, status, log.getvalue())
        return log.getvalue()

    def test_same_three_files_in_folder_reader_download_and_new_zip(self):
        a = self.root / "Example-20.zip"
        reader_download(self.folder, a, 20)
        self.command("prepare", "--suite", "challenge", "--out", self.subject, "--zip")
        other = self.root / "druhá" / "other.ZIP"
        self.study.packet.write_zip(other)
        self.assertEqual(other.read_bytes(), self.subject.read_bytes())
        with ZipFile(self.subject) as z:
            self.assertEqual({n: z.read(n) for n in z.namelist()},
                             {"Reader/" + n: data for n, data in self.files.items()})
        with patch("zipfile.ZipFile.extractall", side_effect=AssertionError("no extraction")), \
                patch("zipfile.ZipFile.extract", side_effect=AssertionError("no extraction")):
            for archive in (a, self.subject, other):
                self.assertEqual(Requests.load(archive), self.study.packet)
                self.study.verify(archive)
        self.assertFalse((self.root / "Reader").exists())

    def test_plan_split_progress_collect_score_and_explain_with_one_zip(self):
        self.study.packet.write_zip(self.subject)
        packet = ("--packet", self.subject)
        task = (*packet, "--suite", "challenge")
        phase = self.root / "files"
        plan = self.root / "plan"
        self.command("plan", *task, "--example", "both", "--out", plan)
        rule = self.root / "rule"
        self.command("example", *packet, "--out", rule)
        self.command("split", *packet, "--out", phase)
        self.assertIn("20 missing", self.command("progress", *packet, "--workspace", phase, status=1))
        baseline = example(self.study.packet, "both")
        for uid, row in baseline.responses.items():
            (phase / "replies" / (uid + ".txt")).write_bytes(row["output"].encode())
        self.assertIn("0 missing", self.command("progress", *packet, "--workspace", phase))
        system = self.root / "reader.json"
        system.write_bytes(encoded(baseline.system))
        run = self.root / "collected"
        self.command("collect", *packet, "--workspace", phase, "--system", system, "--out", run)
        self.assertEqual((run / "responses.jsonl").read_bytes(), (rule / "responses.jsonl").read_bytes())
        checked = (*task, "--run", run, "--plan", plan / "plan.json")
        self.command("check", *checked)
        self.command("explain", *checked, "--json")
        by_zip = self.root / "by-zip"
        by_dir = self.root / "by-dir"
        self.command("score", *checked, "--html", "--junit", "--out", by_zip)
        self.command("score", "--packet", self.folder, *checked[2:], "--html", "--junit", "--out", by_dir)
        self.assertEqual({p.name: p.read_bytes() for p in by_zip.iterdir()},
                         {p.name: p.read_bytes() for p in by_dir.iterdir()})

    def test_plain_or_single_root_allowed_including_an_explicit_folder_entry(self):
        for prefix in ("", "Moje zadání/"):
            with self.subTest(prefix=prefix), ZipFile(self.subject, "w") as z:
                if prefix:
                    z.writestr(prefix, b"")
                for name, data in self.files.items():
                    z.writestr(prefix + name, data)
            self.study.verify(self.subject)

    def test_key_files_split_roots_altered_payloads_and_extra_data_are_rejected(self):
        variants = [
            [*self.files.items(), ("gold.jsonl", b"")],
            [("x/" + name if name == "TASK.txt" else "y/" + name, v) for name, v in self.files.items()],
            [("nested/task/" + name, data) for name, data in self.files.items()],
            [*self.files.items(), ("other/packet.json", self.files["packet.json"])],
        ]
        for name in self.files:
            variants.append(list(dict(self.files, **{name: self.files[name] + b"\n"}).items()))
        for n, entries in enumerate(variants):
            with self.subTest(variant=n):
                with ZipFile(self.subject, "w") as z:
                    for name, data in entries:
                        z.writestr(name, data)
                output = self.root / "out"
                self.command("example", "--packet", self.subject, "--out", output, status=2)
                self.assertFalse(output.exists())

    def test_nonregular_member_and_oversized_metadata_refused_before_read(self):
        for kind in ("link", "size"):
            with self.subTest(kind=kind), ZipFile(self.subject, "w") as z:
                for name, value in self.files.items():
                    entry = ZipInfo(name)
                    if name == "packet.json":
                        if kind == "link":
                            entry.create_system = 3
                            entry.external_attr = 0o120777 << 16
                        else:
                            value = b" " * 4097
                    z.writestr(entry, value)
            with patch("zipfile.ZipFile.read", side_effect=AssertionError("no member should be read")), \
                    self.assertRaisesRegex(ValueError, "reader ZIP"):
                Requests.load(self.subject)

    def test_invalid_archive_and_wrong_suite_do_not_publish_outputs(self):
        self.subject.write_bytes(b"unfinished")
        self.assertIn("ZIP", self.command("check", "--packet", self.subject, status=2))
        other = self.root / "other.zip"
        self.study.packet.write_zip(other)
        self.assertIn("does not match", self.command("check", "--packet", other, status=2))
        self.command("prepare", "--suite", "challenge", "--zip", "--out", self.subject, status=2)
        self.assertEqual(self.subject.read_bytes(), b"unfinished")
        self.command("prepare", "--suite", "challenge", "--zip", "--out", self.root / "out", status=2)
        self.assertFalse((self.root / "out").exists())

    def test_a_hand_edited_request_is_never_exported(self):
        items = [dict(row, reference=True) for row in self.study.packet.records]
        with self.assertRaisesRegex(ValueError, "differs"):
            Requests.create(items).write_zip(self.subject)
        self.assertFalse(self.subject.exists())
