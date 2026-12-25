"""The prospective protocol exposes only one table and question at a time."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from veritas.protocol import Requests, Study, check_separation, digest, encoded, suites, unpack
from veritas.study import example


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.data = suites("challenge")
        self.study = Study.create(self.data)
        self.study.packet.write(self.folder)

    def test_public_requests_are_frozen_and_verifiable_without_site_packages(self):
        evaluation = Study.create(suites("all"))
        self.assertEqual(len(evaluation.ids), 500)
        self.assertEqual(evaluation.packet.sha256, "ded007fe5c9e39127c08908213d554937d39b9f20ac76ef34fb0c80a20d477f5")
        self.assertEqual(evaluation.references_sha256, "1a4fdce6b2d995b633240c7c8a4a962d703b1f0ddabd72e79fdc5aa9e18e2102")
        for record in evaluation.packet.records:
            self.assertEqual(record["prompt_sha256"], digest(record["prompt"].encode()))
            self.assertRegex(record["id"], "^q-[0-9a-f]{24}$")
            q, rows = unpack(record)
            self.assertEqual(q["id"], record["id"])
            self.assertEqual(set(q), {"id", "doc", "lang", "question"})
            self.assertTrue(all(set(row) == {"id", "label", "value", "unit"} for row in rows))
            body = json.loads(record["prompt"].splitlines()[-1])
            self.assertEqual(body, {"document": q["doc"], "questions": [q], "rows": rows})
            self.assertTrue(record["prompt"].startswith("Vyřeš" if q["lang"] == "cs" else "Resolve"))

    def test_changing_hidden_annotations_or_original_ids_cannot_change_prompts(self):
        copy = deepcopy(self.data)
        suite = copy["challenge"]
        for q, ref in zip(suite.questions, suite.gold):
            q["id"] = ref["id"] = "private-" + q["id"]
            q["query"] = {"id": "HIDDEN", "label": "SECRET"}
            ref["pair"] = "private"
            ref["value"] = "000"
        suite.questions.reverse()
        suite.gold.reverse()
        changed = Study.create(copy)
        self.assertEqual(changed.packet, self.study.packet)
        self.assertNotEqual(changed.references_sha256, self.study.references_sha256)

    def test_reader_runs_entirely_from_exported_data(self):
        with patch("veritas.protocol.load_suite", side_effect=AssertionError("read private data")):
            packet = Requests.load(self.folder)
            run = example(packet, "both")
            self.assertEqual(run.requests_sha256, self.study.packet.sha256)
            self.assertEqual(len(run.responses), 20)
        self.assertEqual({p.name for p in self.folder.iterdir()}, {"TASK.txt", "packet.json", "requests.jsonl"})
        with self.assertRaisesRegex(ValueError, "selected evaluation"):
            Study.create(suites("reference")).verify(self.folder)

    def test_tool_independent_reconstruction_rejects_tampered_prompts_even_with_new_hashes(self):
        records = deepcopy(self.study.packet.records)
        record = records[0]
        prefix, message = record["prompt"].rstrip("\n").rsplit("\n", 1)
        body = json.loads(message)
        for change in ("instruction", "gold", "extra", "second_question", "different_table"):
            with self.subTest(change=change):
                obj = deepcopy(body)
                if change == "gold":
                    obj["questions"][0]["gold"] = {"status": "unknown"}
                elif change == "extra":
                    obj["rows"][0]["private"] = "excluded"
                elif change == "second_question":
                    obj["questions"] *= 2
                elif change == "different_table":
                    obj["rows"][0]["value"] = "123.01"
                text = ("New instruction" if change == "instruction" else prefix)
                record["prompt"] = text + "\n" + encoded(obj).decode() + "\n"
                record["prompt_sha256"] = digest(record["prompt"].encode())
                with self.assertRaises(ValueError):
                    unpack(record)

    def test_packet_inventory_integrity_and_order_are_all_required(self):
        for file in self.folder.iterdir():
            original = file.read_bytes()
            for edit in (original[:-1], original + b"\n", b"\xff", b""):
                file.write_bytes(edit)
                with self.subTest(file=file.name), self.assertRaises(ValueError):
                    Requests.load(self.folder)
                file.write_bytes(original)
        records = self.folder / "requests.jsonl"
        data = records.read_bytes()
        records.write_bytes(b"".join(reversed(data.splitlines(keepends=True))))
        with self.assertRaises(ValueError):
            Requests.load(self.folder)
        records.write_bytes(data)
        (self.folder / "gold.jsonl").write_text("private", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "inventory"):
            Requests.load(self.folder)

    def test_overlap_uses_identities_even_if_the_document_was_renamed(self):
        check_separation(self.data, suites("reference"))
        with self.assertRaisesRegex(ValueError, "question text"):
            check_separation(self.data, suites("all"))
        changed = deepcopy(self.data)
        suite = changed["challenge"]
        for q in suite.questions:
            q["question"] += " changed"
            q["doc"] = "new"
        suite.documents = {"new": list(reversed(suite.documents["gauges"]))}
        with self.assertRaisesRegex(ValueError, "row or query"):
            check_separation(changed, self.data)

    def test_same_visible_request_cannot_be_counted_twice(self):
        with self.assertRaisesRegex(ValueError, "distinct"):
            Study.create({**self.data, "renamed": self.data["challenge"]})
