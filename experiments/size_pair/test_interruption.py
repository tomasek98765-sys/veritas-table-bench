"""The interruption must stay visible and must never become an inferred failure or a paired score."""
from copy import deepcopy
import json
import unittest

from veritas.protocol import Requests, digest
from . import verify as v


class Interrupted(unittest.TestCase):
    def test_explicit_counts_and_next_request(self):
        data = v.inspect()
        self.assertEqual(data["small"], dict(recorded=48, pending=None, not_started=0))
        packet = Requests.load(v.FROZEN / "Signal-48.zip")
        self.assertEqual(data["large"], dict(recorded=45, pending=packet.records[45]["id"], not_started=2))
        self.assertFalse((v.ROOT / "results").exists())
        self.assertEqual({p.name for p in v.RECORDS.iterdir()}, {"status.json", "small.jsonl", "large.jsonl"})

    def test_repeated_changed_or_imputed_rows_do_not_reconcile(self):
        packet = Requests.load(v.FROZEN / "Signal-48.zip")
        status = json.loads((v.RECORDS / "status.json").read_bytes())["collection"]["large"]
        reply = (v.RECORDS / "large.jsonl").read_bytes()
        rows = reply.splitlines(keepends=True)
        for what in ("duplicate", "changed", "omission", "order", "pending", "lost", "session"):
            info = deepcopy(status)
            candidate = rows.copy()
            if what == "duplicate":
                candidate.append(rows[-1])
            elif what == "changed":
                candidate[0] = rows[0].replace(b'"output":"', b'"output":" ', 1)
            elif what == "omission":
                del candidate[-1]
            elif what == "order":
                candidate.reverse()
            elif what == "pending":
                info["pending"] = packet.records[46]["id"]
            elif what == "lost":
                info["pending"] = None
                info["not_started"] += 1
            else:
                info["session_sha256"] = "0" * 64
            data = b"".join(candidate)
            info["responses_sha256"] = digest(data)
            with self.subTest(what=what), self.assertRaises(ValueError):
                v.verify_prefix(packet, "large", info, data)


if __name__ == "__main__":
    unittest.main()
