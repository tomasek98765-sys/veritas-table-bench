"""Batch input and output contracts, independent of the scoring CLI."""

import os
from pathlib import Path
import tempfile
import unittest

from veritas.batches import read_batches, write_batches
from veritas.data import read_jsonl, write_jsonl


class BatchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.first = self.root / "batch-00001.jsonl"

    def test_write_slices_and_round_trip(self):
        rows = [{"id": uid, "question": "Kolik stojí čaj?"}
                for uid in ("X7", "003", "X2", "x2", "Ž1", "K")]
        for size, count in ((1, 6), (2, 3), (4, 2), (10, 1)):
            with self.subTest(size=size):
                folder = self.root / str(size)
                self.assertEqual(write_batches(folder, rows, size), count)
                self.assertEqual(len(list(folder.iterdir())), count)
                for i in range(count):
                    self.assertEqual(read_jsonl(folder / f"batch-{i+1:05d}.jsonl"),
                                     rows[i * size:(i + 1) * size])
                self.assertEqual(read_batches(folder), rows)

    def test_write_rejects_bad_size_and_existing_output(self):
        rows = [{"id": "test"}]
        folder = self.root / "new"
        for size in (0, -1, 1.5, True):
            with self.subTest(size=size), self.assertRaises(ValueError):
                write_batches(folder, rows, size)
        with self.assertRaises(ValueError):
            write_batches(folder, [], 1)
        self.assertFalse(folder.exists())
        with self.assertRaises(FileExistsError):
            write_batches(self.root, rows, 1)

    def test_numeric_batch_order_and_unordered_ids(self):
        write_jsonl(self.root / "batch-00002.jsonl", [{"id": "a"}])
        write_jsonl(self.first, [{"id": "z"}, {"id": "A"}])
        for name in ("README.md", ".DS_Store"):
            (self.root / name).write_bytes(b"\xff")
        self.assertEqual([r["id"] for r in read_batches(self.root)], ["z", "A", "a"])

    def test_missing_first_or_middle_batch(self):
        with self.assertRaisesRegex(ValueError, "batch-00001"):
            read_batches(self.root)
        write_jsonl(self.root / "batch-100000.jsonl", [{"id": "last"}])
        with self.assertRaisesRegex(ValueError, "missing batch-00001"):
            read_batches(self.root)
        write_jsonl(self.first, [{"id": "first"}])
        with self.assertRaisesRegex(ValueError, "missing batch-00002"):
            read_batches(self.root)

    def test_unrelated_jsonl_and_noncanonical_names(self):
        write_jsonl(self.first, [{"id": "a"}])
        for name in ("other.jsonl", "batch-00000.jsonl", "batch-2.jsonl", "batch-000002.jsonl",
                     "batch-00002.JSONL", "batch-0000２.jsonl", "batch-00001-copy.jsonl"):
            with self.subTest(name=name):
                path = self.root / name
                write_jsonl(path, [{"id": "b"}])
                with self.assertRaisesRegex(ValueError, "unexpected JSONL"):
                    read_batches(self.root)
                path.unlink()

    def test_empty_corrupt_or_malformed_batch(self):
        for content, reason in ((b"", "empty file"), (b"\xff", "UTF-8"),
                                (b'{"id":"a","value":1e999}', ":1:"),
                                (b'{"id":"a"}\n[\n', ":2:"),
                                (b'{"id":"a","id":"b"}', "duplicate key")):
            with self.subTest(content=content):
                self.first.write_bytes(content)
                with self.assertRaisesRegex(ValueError, "batch-00001.*" + reason):
                    read_batches(self.root)

    def test_invalid_id_identifies_file_and_line(self):
        invalid = [None, 42, [], {}, "", " a", "a ", "a\nb"]
        for row in [{}] + [{"id": value} for value in invalid]:
            with self.subTest(row=row):
                write_jsonl(self.first, [{"id": "ok"}, row])
                with self.assertRaisesRegex(ValueError, r"batch-00001\.jsonl:2: .*case ID"):
                    read_batches(self.root)

    def test_duplicate_id_reports_both_sources(self):
        for number in (1, 2):
            with self.subTest(number=number):
                write_jsonl(self.first, [{"id": "B"}, {"id": "A"}])
                target = self.root / f"batch-{number:05d}.jsonl"
                with target.open("a", encoding="utf-8") as file:
                    file.write('{"id":"A"}\n')
                with self.assertRaisesRegex(ValueError, "duplicate case ID 'A'") as error:
                    read_batches(self.root)
                self.assertIn("batch-00001.jsonl:2", str(error.exception))
                self.assertIn(f"{target.name}:{3 if number == 1 else 1}", str(error.exception))

    def test_rejects_nested_directories(self):
        write_jsonl(self.first, [{"id": "a"}])
        (self.root / "nested").mkdir()
        with self.assertRaisesRegex(ValueError, "nested"):
            read_batches(self.root)

    def test_rejects_symlinked_directory_and_file(self):
        folder = self.root / "batches"
        write_batches(folder, [{"id": "a"}], 1)
        link = self.root / "link"
        try:
            link.symlink_to(folder, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable")
        with self.assertRaisesRegex(ValueError, "symlink"):
            read_batches(link)
        write_jsonl(self.first, [{"id": "b"}])
        (folder / "batch-00002.jsonl").symlink_to(self.first)
        with self.assertRaisesRegex(ValueError, "symlink"):
            read_batches(folder)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "requires named pipes")
    def test_rejects_nonregular_files(self):
        write_jsonl(self.first, [{"id": "a"}])
        os.mkfifo(self.root / "pipe")
        with self.assertRaisesRegex(ValueError, "regular file"):
            read_batches(self.root)
