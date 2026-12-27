"""Recheck recorded CPU replies and two independent verdict paths, without inference."""
import json
from pathlib import Path
import unittest

from experiments.meters import audit, check
from veritas.protocol import digest

ROOT = Path(__file__).resolve().parents[1] / "experiments" / "meters"


class MeterEvidence(unittest.TestCase):
    def test_receipt_checksums(self):
        manifest = (ROOT / "SHA256SUMS").read_bytes()
        self.assertEqual(digest(manifest), "2161a42a067d80bb0c96904ce68769a4343df8c6f6e2e55281af861d2a7a0b5d")
        for entry in manifest.decode().splitlines():
            sha, filename = entry.split("  ", 1)
            self.assertEqual(digest((ROOT / filename).read_bytes()), sha, filename)

    def test_rebuild_session_gates_and_per_question_verdicts(self):
        plan = json.loads((ROOT / "plan.json").read_bytes())
        projects, packet = check.projects(plan, (ROOT / "readings.csv").read_bytes())
        self.assertEqual(packet, (ROOT / "requests.jsonl").read_bytes())
        rebuilt = check.replay(ROOT, plan, projects, packet)
        self.assertEqual(rebuilt, {p.name: p.read_bytes() for p in (ROOT / "results").iterdir()})
        verified = audit.recount(audit.read_files(ROOT))
        self.assertEqual([verified[key]["passed"] for key in ("A", "B")], [1, 5])

    def test_reject_swapped_reader_and_changed_verdict(self):
        raw = audit.read_files(ROOT)
        altered = raw.copy()
        altered["A/journal.jsonl"] = raw["B/journal.jsonl"]
        with self.assertRaises(ValueError):
            audit.recount(altered)
        detail = json.loads(raw["results/en-details.json"])
        first = next(iter(detail["runs"][0]["items"].values()))
        first["passed"] = not first["passed"]
        raw["results/en-details.json"] = json.dumps(detail)
        with self.assertRaises(ValueError):
            audit.recount(raw)
