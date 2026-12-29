"""Deterministic software controls only. Never attribute these outputs to a model."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from veritas.protocol import encoded, digest
from veritas.world import trial

from . import analysis, collect, receipts, retrospective, verify


def controls(routing, kind="rule"):
    data = [""] * collect.N
    for (key, arm), (n, req, ref) in routing.items():
        obj = dict(ref["expected"], id=key)
        if kind == "wrong":
            obj.update(id=json.loads(req["prompt"].splitlines()[-1])["rows"][0]["id"],
                       status="answer", value="1", unit="kg", citations=[key])
        if kind == "unsafe" and ref["expected"]["status"] != "answer":
            if arm == "A":
                continue
            obj.update(status="answer", value="1", unit="kg", citations=[])
        if kind == "evidence" and ref["expected"]["status"] == "answer":
            obj["citations"] = ["UNSUPPORTED"]
        if kind != "empty":
            data[n-1] = encoded(obj).decode()
    return data


def inspection(k):
    _, filename, pin = collect.MODELS[k]
    return collect.line(dict(model=k, file=filename, sha256=pin, plan=receipts.PLAN,
                             runtime=collect.RUNTIME, count=collect.N))


def fake_archive(root, requests):
    now = datetime(2026, 12, 29, 3, 30, tzinfo=timezone.utc)

    def advance():
        nonlocal now
        now += timedelta(seconds=1)
        return now.isoformat()

    doc = dict(schema="anchor-72-observations-v1", github_actions=receipts.RUN, plan_sha256=receipts.PLAN,
               inspected_file_mtimes_utc={k: advance() for k in receipts.MODELS},
               verified_marker_mtime_utc=advance())
    (root / "observed.json").write_bytes(encoded(doc) + b"\n")
    for part in (requests[:1], requests[1:]):
        for k in receipts.MODELS:
            dest = root / k
            dest.mkdir(exist_ok=True)
            (dest / "inspection.json").write_bytes(inspection(k))
            with (dest / "journal.jsonl").open("ab") as f:
                for r in part:
                    f.write(collect.line(dict(begin=r["id"], pin=r["prompt_sha256"], at=advance())))
                    f.write(collect.line(dict(end=r["id"], output="synthetic control", at=advance())))


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.projects, cls.requests, cls.routing = receipts.frozen()

    def test_retrospective_recomputed_from_the_archived_relay_responses(self):
        self.assertEqual(retrospective.count(), dict(replies=480, schema=427, wrong_id=116,
                        row_in_id=78, question_in_citations=57, both_patterns=4))

    def test_all_arms_are_byte_identical_to_the_registration(self):
        self.assertEqual(len(self.projects), 6)
        self.assertEqual(len(self.routing), 144)
        for table in receipts.TABLES:
            links = []
            for code in receipts.LANGS:
                p = self.projects[table, code]
                links.append(analysis.aliases(table, p))
                for arm, project in zip(receipts.ARMS, p.arms, strict=True):
                    for case, req in zip(project.cases, project.packet.records, strict=True):
                        n, original, ref = self.routing[case["id"], arm]
                        self.assertEqual(req["prompt"], self.requests[n-1]["prompt"])
                        self.assertEqual(analysis.truth(case, original["prompt"]), analysis.fields(ref["expected"]))
            self.assertEqual(links[0], links[1])

    def test_complete_ordered_receipts_and_inventory(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            fake_archive(folder, self.requests)
            hashes, outputs = receipts.archive(folder, self.requests)
            self.assertEqual(set(hashes), set(receipts.FILES))
            self.assertTrue(all(v == ["synthetic control"] * 144 for v in outputs.values()))
            extra = folder / "second.json"
            extra.write_bytes(b"{}")
            with self.assertRaises(ValueError):
                receipts.archive(folder, self.requests)
            extra.unlink()
            path = folder / "observed.json"
            doc = json.loads(path.read_bytes())
            doc["verified_marker_mtime_utc"] = "2026-12-29T04:00:00+00:00"
            path.write_bytes(encoded(doc) + b"\n")
            with self.assertRaisesRegex(ValueError, "registered order"):
                receipts.archive(folder, self.requests)

    def test_reject_edited_incomplete_or_reassigned_journals(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            fake_archive(folder, self.requests)
            raw = (folder / "A/journal.jsonl").read_bytes()
            lines = raw.splitlines(keepends=True)
            unordered = b"".join(lines[2:4] + lines[:2] + lines[4:])
            clock = json.loads(lines[1])
            clock["at"] = "2026-12-25T02:00:00+00:00"
            for damaged in (raw[:-1], raw + lines[-1], b"".join(lines[:-2]), unordered,
                            raw.replace(lines[1], collect.line(clock)), raw.replace(b'"pin"', b'"other"', 1)):
                with self.assertRaises(ValueError):
                    receipts.reader("A", self.requests, inspection("A"), damaged)
            with self.assertRaises(ValueError):
                receipts.reader("A", self.requests, inspection("B"), raw)

    def test_counts_on_known_readers_and_separate_denominators(self):
        samples = {k: controls(self.routing, kind) for k, kind in zip(
            receipts.MODELS, ("rule", "empty", "wrong", "unsafe", "evidence"), strict=True)}
        report = analysis.replay(self.projects, self.routing, samples, {})
        s = report["summary"]
        a, b, c, d, e = (s["by_model"][k] for k in receipts.MODELS)
        self.assertEqual(a["A"]["exact"], [72, 72])
        self.assertEqual(a["bilingual"]["B"], [36, 36])
        self.assertEqual(b["B"]["invalid"], [72, 72])
        self.assertEqual(b["B"]["row_in_id"], [0, 0])
        self.assertEqual(c["A"]["both_patterns"], [72, 72])
        self.assertEqual(c["A"]["exact"], [0, 72])
        self.assertEqual(c["A"]["unsafe"], [0, 48])
        self.assertEqual(c["A"]["visible_unsafe"], [48, 48])
        self.assertEqual(d["changes"]["bothFail"], 48)
        self.assertEqual(d["changes"]["new_unsafe"], 48)
        self.assertEqual(e["A"]["right_number"], [24, 24])
        self.assertFalse(s["decision"]["recommend_default"])
        self.assertEqual(len(report["sessions"]), 30)
        for path, raw in report["sessions"].items():
            self.assertEqual(digest(raw), s["sessions"][path])
            self.assertEqual(len(trial.restore(raw)[1]), 2)
        samples["E"].pop()
        with self.assertRaises(ValueError):
            analysis.replay(self.projects, self.routing, samples, {})

    def test_each_of_four_default_conditions_can_veto(self):
        total = dict(A=dict(invalid=[1, 360]), B=dict(invalid=[1, 360]),
                     changes=dict(net_exact=4, new_unsafe=0))
        models = {k: dict(changes=dict(net_exact=int(k != "E"))) for k in "ABCDE"}
        self.assertTrue(analysis.decision(total, models)["recommend_default"])
        for variant in range(4):
            t, m = deepcopy(total), deepcopy(models)
            if variant == 0:
                t["changes"]["net_exact"] = 0
            elif variant == 1:
                m["E"]["changes"]["net_exact"] = -1
            elif variant == 2:
                t["changes"]["new_unsafe"] = 1
            else:
                t["B"]["invalid"][0] += 1
            s = analysis.decision(t, m)
            self.assertFalse(s["recommend_default"])
            self.assertEqual(sum(s["conditions"].values()), 3)

    def test_export_is_new_and_never_blends_the_originals(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            fake_archive(folder, self.requests)
            derived = verify.derive(folder)
            out = folder / "output"
            verify.export(derived, out)
            self.assertEqual(len(list(out.rglob("test.json"))), 30)
            self.assertNotIn(b"synthetic control", (out / "B/silos/en/blank.json").read_bytes())
            self.assertIn(b"synthetic control", (out / "B/silos/en/captures/A.jsonl").read_bytes())
            with self.assertRaises((ValueError, OSError)):
                verify.export(derived, out)
