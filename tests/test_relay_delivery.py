"""The offline release inspector must check the study without importing downloaded modules."""
from pathlib import Path
import unittest

from tools.verify_release import check_relay

ROOT = Path(__file__).resolve().parents[1]


class RelayDelivery(unittest.TestCase):
    def test_a_replaced_or_incomplete_replication_archive_is_rejected(self):
        scope = ROOT / "experiments/relay"
        source = {p.relative_to(ROOT).as_posix(): p.read_bytes() for p in scope.rglob("*")
                  if p.is_file() and (p.suffix in {".json", ".jsonl", ".csv", ".md", ".py", ".cjs"}
                                      or p.name == "SHA256SUMS")}
        check_relay(source)
        for file in ("plan.json", "requests.jsonl", "reference.jsonl", "original/A/journal.jsonl",
                     "original/E/resume.json", "analysis.py", "verify.py", "results.json",
                     "verdicts.jsonl", "SHA256SUMS", "RESULTS.md", "RESULTS.cs.md"):
            path = "experiments/relay/" + file
            with self.subTest(file=file):
                self.assertIn(path, source)
                with self.assertRaisesRegex(ValueError, "Relay-48"):
                    check_relay({k: p for k, p in source.items() if k != path})
                with self.assertRaisesRegex(ValueError, "Relay-48"):
                    check_relay({**source, path: b"replaced"})
        with self.assertRaisesRegex(ValueError, "Relay-48"):
            check_relay({**source, "experiments/relay/original/B/second.jsonl": b"additional"})
