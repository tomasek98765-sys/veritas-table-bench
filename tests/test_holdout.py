"""Validate the generator before drawing a test set. No models run on these fixtures."""

from collections import Counter
import csv
from pathlib import Path
import tempfile
import unittest

from tools.holdout import STYLES, audit, generate
from tools.study_run import READERS, stage
from veritas.protocol import Requests, digest, unpack


class HoldoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.draw = cls.root / "qa"
        cls.meta = generate(cls.draw, "0000000000000000")

    def test_frozen_zero_seed_fixture_and_new_draw(self):
        self.assertEqual(self.meta["requests_sha256"],
                         "de03a0f9307d4e0d29f2836bbfa18d01543d8f0e55c393e15059a1dfac02ab8e")
        other = generate(self.root / "variation", "ffffffffffffffff")
        for field in ("recipe_sha256", "references_sha256", "requests_sha256"):
            self.assertNotEqual(self.meta[field], other[field])
        self.assertEqual(other["questions"], 864)
        self.assertEqual(other["styles"], self.meta["styles"])

    def test_recipe_has_six_styles_and_balanced_missing_fields(self):
        study = audit(self.draw / "suite")
        suite = study.collection["custom"]
        with (self.draw / "recipe.csv").open(encoding="utf-8", newline="") as file:
            authored = list(csv.DictReader(file))
        self.assertEqual(len(authored), 576)
        for i, (_, cs, en) in enumerate(STYLES):
            for template, lang in ((cs, "cs"), (en, "en")):
                prefix = template.split("$")[0]
                start = 4 * i + (0 if lang == "cs" else 2)
                selected = authored[start::24] + authored[start + 1::24]
                self.assertEqual(len(selected), 48)
                for row in selected:
                    self.assertEqual(row["lang"], lang)
                    self.assertTrue(row["question"].startswith(prefix))
                    self.assertNotIn("$", row["question"])
        missing = Counter()
        for question, ref in zip(suite.questions, suite.gold, strict=True):
            if ref["status"] == "unknown":
                table = suite.documents[question["doc"]]
                for key in ("id", "label"):
                    if question["query"][key] not in {row[key] for row in table}:
                        missing[key] += 1
        self.assertEqual(missing, {"id": 144, "label": 144})
        self.assertEqual(len({g["pair"] for g in suite.gold if g["pair"]}), 288)

    def test_reader_input_workspace_contains_one_model_and_no_solution_files(self):
        packet = Requests.load(self.draw / "packet")
        for name in READERS:
            where = self.root / name
            inventory = stage(where, packet, name)
            for path, checksum in inventory.items():
                self.assertEqual(digest((where / path).read_bytes()), checksum)
            files = {p for p in inventory if not p.endswith(".py")}
            self.assertEqual(files, {"packet/TASK.txt", "packet/requests.jsonl", "packet/packet.json",
                                     f"examples/study/models/{name}.json", "examples/study/models/training-ids.txt"})
            self.assertNotIn("tools/holdout.py", inventory)
            self.assertNotIn("tools/train_readers.py", inventory)
        for record in packet.records:
            q, rows = unpack(record)
            self.assertEqual(len(rows), 12)
            self.assertNotIn("query", q)
            self.assertNotIn("gold", q)

    def test_bad_seed_and_existing_output_do_not_change_prior_draw(self):
        for seed in ("", "123", "zzzzzzzzzzzzzzzz", "../abcdefghijklm"):
            with self.assertRaises(ValueError):
                generate(self.root / "invalid", seed)
        self.assertFalse((self.root / "invalid").exists())
        with self.assertRaisesRegex(ValueError, "already exists"):
            generate(self.draw, "0000000000000001")
        self.assertEqual(digest((self.draw / "recipe.csv").read_bytes()), self.meta["recipe_sha256"])
