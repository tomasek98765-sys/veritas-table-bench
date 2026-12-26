"""Cross-check the portable reader-only program, transformations and all directed count definitions."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools import overlap_app, packet_catalog, packet_rehearsal, queue_app, verify_release
from veritas.protocol import Requests, _request, digest, unpack
from veritas.review import packet_overlap as app, packet_signatures as sig


class PacketAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.report = packet_rehearsal.practice(cls.root)
        cls.app = cls.root / overlap_app.PROGRAM
        cls.app.write_bytes(overlap_app.build())

    def test_controlled_changes_reuse_actual_content_without_reusing_an_id(self):
        old = Requests.load(self.root/"original.zip")
        self.assertEqual(len(old.records), 96)
        self.assertEqual(self.report["model_calls"], 0)
        self.assertEqual(digest((self.root/"exercise.json").read_bytes()),
                         "7effb1c3cf5d6df4e0abcc2a3a8cf5e74373d3c98aae1d5f5a9daaa042ac719c")
        for label in ("renamed", "reversed"):
            alt = Requests.load(self.root/(label+".zip"))
            self.assertFalse({r["id"] for r in old.records} & {r["id"] for r in alt.records})
            left, right = packet_catalog.direct(old), packet_catalog.direct(alt)
            self.assertFalse(left["exact"] & right["exact"])
            self.assertEqual(left["content"], right["content"])
            self.assertEqual(left["ordered"] == right["ordered"], label == "renamed")
            self.assertEqual(len(left["row"]), 4)
            count = self.report["matching_requests"][label]
            self.assertEqual((count["exact"],count["content"],count["any"]), (0,96,96))

    def test_app_needs_no_install_and_recheck_catches_a_changed_gate(self):
        out = self.root / "isolated"
        args = [sys.executable, "-IBS", self.app, "--candidate", "reversed.zip", "--against",
                "original.zip", "--fail-on", "content"]
        run = subprocess.run([*args, "--out", out], cwd=self.root, capture_output=True, timeout=30)
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertIn(b"Triggered content", run.stdout)
        self.assertIn(b"exact 0 | ordered 0 | content 96", run.stdout)
        self.assertEqual({p.name for p in out.iterdir()}, {"OVERLAP.md", "overlap.json"})
        for path in out.iterdir():
            self.assertEqual(path.read_bytes(), (self.root/"reversed"/path.name).read_bytes())
        pin = digest((out/"overlap.json").read_bytes())
        reject = subprocess.run([*args, "--fail-on", "question", "--out", "reject", "--sha256", pin],
                                cwd=self.root, capture_output=True, timeout=30)
        self.assertEqual(reject.returncode, 2)
        self.assertFalse((self.root/"reject").exists())

    def test_only_the_needed_modules_enter_the_portable_tool(self):
        program = self.app.read_bytes()
        self.assertEqual(overlap_app.build(), program)
        with ZipFile(BytesIO(program)) as archive:
            names = archive.namelist()
            self.assertEqual(len(names), len(set(names)))
            self.assertEqual({n for n in names if n.startswith("veritas/review/")},
                             {"veritas/review/"+n+".py" for n in ("__init__", "packet_overlap", "packet_signatures")})
            self.assertFalse(any("gold" in n or n.endswith((".json", ".jsonl", ".csv")) for n in names))
            self.assertEqual(archive.read("veritas/territories.py"), queue_app.notice())
        files = {"overlap/"+overlap_app.PROGRAM: program}
        source = overlap_app.parts()
        del source["__main__.py"], source["veritas/territories.py"]
        with self.assertRaisesRegex(ValueError, "different packet comparison"):
            verify_release.check_overlap(files, source)
        for key in ("__main__.py", "veritas/territories.py", "veritas/review/packet_overlap.py", "other.py"):
            bad = queue_app.archive(dict(overlap_app.parts(), **{key:b"changed"}))
            with self.assertRaisesRegex(ValueError, "overlap"):
                verify_release.check_overlap({"overlap/"+overlap_app.PROGRAM: bad}, source)

    def test_counts_are_directed_and_table_reuse_does_not_imply_question_reuse(self):
        one, two = Requests.load(self.root/"original.zip").records[:2]
        q, rows = unpack(one)
        other = _request(dict(q, question="How many items are there?"), rows)
        packets = {"A":Requests.create([one]), "B":Requests.create([one,two]), "C":Requests.create([other])}
        base = self.root/"samples"
        base.mkdir()
        for name, packet in packets.items():
            packet.write_zip(base/(name+".zip"))
        registry = {name:(len(p.records),p.sha256) for name,p in packets.items()}
        with patch.object(sig, "RELEASE", registry):
            data = packet_catalog.audit(base)
            self.assertEqual(data["totals"]["count"], 4)
            self.assertEqual(data["repeat_occurrences"], 1)
            self.assertEqual(data["sources"]["A"]["against"]["C"]["table"], 1)
            self.assertEqual(data["sources"]["A"]["against"]["C"]["question"], 0)
            rows = packet_catalog.table(data).splitlines()
            self.assertEqual(len(rows), 7)
            self.assertIn(b"A\tB\t1\t1\t", rows[1])
            self.assertIn(b"B\tA\t2\t1\t", rows[3])
            self.assertNotIn(one["id"].encode(), packet_catalog.table(data))
            (base/"C.zip").write_bytes((base/"A.zip").read_bytes())
            with self.assertRaisesRegex(ValueError, "different public source"):
                packet_catalog.audit(base)

    def test_audit_catches_incorrect_second_counter_and_signature_aggregation(self):
        base = self.root/"broken"
        base.mkdir()
        packets = {}
        for label in ("original","reversed"):
            path = base/(label+".zip")
            path.write_bytes((self.root/path.name).read_bytes())
            packets[label] = (96,packet_rehearsal.PINS[label])
        compare = app.check
        def wrong(*a, **kw):
            report, body = compare(*a, **kw)
            entry = next(iter(report["references"].values()))
            entry["comparison"]["distinct_matches"]["content"] += 1
            return report, body
        with patch.object(sig,"RELEASE",packets):
            with patch.object(app, "check", side_effect=wrong), self.assertRaisesRegex(ValueError, "intersection"):
                packet_catalog.audit(base)
            with patch.object(packet_catalog,"direct",return_value={}), self.assertRaisesRegex(ValueError,"distinct counts"):
                packet_catalog.audit(base)
