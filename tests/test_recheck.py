"""One-command verification, including consistently rehashed but incorrect reports."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import collection, recheck, research
from veritas.protocol import digest


class Recheck(unittest.TestCase):
    def test_from_original_attempts_without_inference(self):
        with TemporaryDirectory() as work, redirect_stdout(StringIO()) as stdout:
            path = Path(work) / "checked.json"
            reproduce = research.reproduce

            def preserve_history(*args, **kwargs):
                files, data = reproduce(*args, **kwargs)
                previous = {k: v for k, v in files.items() if not k.startswith(("evidence/names/", "explore/Names."))}
                self.assertEqual(len(previous), 173)
                self.assertEqual(digest(collection.manifest(previous)),
                                 "8b622f3857ca32ed992b3a76f34c135c6508bea898dea7b2ee475b0d15a0bbe0")
                return files, data

            with patch("experiments.signal48.collect.launch", side_effect=AssertionError("unexpected inference")), \
                    patch.object(research, "reproduce", side_effect=preserve_history):
                self.assertEqual(recheck.main(["--report", str(path)]), 0)
            data = json.loads(path.read_bytes())
            self.assertEqual(data["verified_replies"], {"districts": 1152, "signal48": 96, "omission": 684,
                                                        "filters": 1512, "order": 3024, "beroun": 1152,
                                                        "placement": 1536, "names": 480})
            self.assertEqual(data["verified_rule_checks"], {"filters": 1512, "order": 1512,
                                                            "beroun": 576, "placement": 768, "names": 480})
            self.assertEqual(sum(data["verified_replies"].values()), 9636)
            self.assertEqual(sum(data["verified_rule_checks"].values()), 4848)
            self.assertEqual(data["regenerated_replies"], 0)
            self.assertIsNone(data["collection_manifest_sha256"])
            self.assertEqual(len(data["agreement_tasks"]), 6)
            self.assertEqual(data["reconstructed_files"], 200)
            self.assertEqual(data["source_demos_checked"], 6)
            # Names adds 25 evidence files and two HTML pages to the earlier 173 outputs.
            self.assertEqual(data["reconstruction_sha256"],
                             "b33042ef10938303a54bdc6b5e939548b0e73287ff54d64fe22969002fa23072")
            self.assertIn("Model errors are preserved", stdout.getvalue())

    def test_rehashed_report_removed_result_and_edited_translation(self):
        rebuilt = {"evidence/signal48/cases.jsonl": b"one\n", "explore/Agreement.cs.html": "Původní".encode()}
        entry = {"verify.py": b"check", "index.html": b"en", "index.cs.html": b"cs"}
        with TemporaryDirectory() as work:
            root = Path(work)
            for name, value in {**entry, **rebuilt}.items():
                (root / name).parent.mkdir(exist_ok=True, parents=True)
                (root / name).write_bytes(value)
            raw = collection.manifest({**entry, **rebuilt})
            (root / "SHA256SUMS").write_bytes(raw)
            checks, sha = recheck.inventory(root, digest(raw))
            self.assertEqual(sha, digest(raw))
            recheck.compare(rebuilt, checks)
            with self.assertRaisesRegex(ValueError, "recorded digest"):
                recheck.inventory(root, "0" * 64)
            for name in rebuilt:
                with self.subTest(name=name):
                    checks = {key: digest(value) for key, value in rebuilt.items()}
                    del checks[name]
                    with self.assertRaisesRegex(ValueError, "inventory|differs"):
                        recheck.compare(rebuilt, checks)
                    altered = {**entry, **rebuilt, name: b"replaced"}
                    (root / name).write_bytes(altered[name])
                    (root / "SHA256SUMS").write_bytes(collection.manifest(altered))
                    consistent, _ = recheck.inventory(root, None)
                    with self.assertRaisesRegex(ValueError, "reconstruction differs"):
                        recheck.compare(rebuilt, consistent)
                    (root / name).write_bytes(rebuilt[name])

    def test_no_receipt_for_a_failed_check_or_overwrite(self):
        with TemporaryDirectory() as work, redirect_stderr(StringIO()), redirect_stdout(StringIO()) as stdout:
            path = Path(work) / "result.json"
            args = ["--report", str(path)]
            with patch.object(research, "reproduce", side_effect=AssertionError("must fail early")):
                self.assertEqual(recheck.main(args + ["--manifest-sha256", "0" * 64]), 1)
                self.assertFalse(path.exists())
                path.write_bytes(b"first")
                self.assertEqual(recheck.main(args), 1)
                self.assertEqual(path.read_bytes(), b"first")
            other = path.with_name("new.json")
            with patch.object(research, "reproduce", side_effect=ValueError("input drift")):
                self.assertEqual(recheck.main(["--report", str(other)]), 1)
                self.assertFalse(other.exists())
                self.assertNotIn("PASS", stdout.getvalue())

    def test_reject_incomplete_omission_replies(self):
        files = {}
        for folder in ("districts", "signal48"):
            root = research.ROOT / "experiments" / folder / "results"
            for name in ("cases.jsonl", "recount.json"):
                files[f"evidence/{folder}/{name}"] = (root / name).read_bytes()
        files["evidence/omission/cases.jsonl"] = b'{"probes":{"next":{"passed":[true]}}}' + b"\n"
        with self.assertRaisesRegex(ValueError, "number of verified"):
            recheck.counts(files)
        files["evidence/omission/cases.jsonl"] *= 684
        with self.assertRaisesRegex(ValueError, "incomplete evidence for filters/models"):
            recheck.counts(files)
