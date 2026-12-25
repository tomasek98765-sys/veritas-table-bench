"""The operator may see one reader configuration, the task and its own unedited replies."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools import assign, assigned_example as demo, assigned_reader as operator
from veritas.protocol import Study, digest, encoded, suites
from veritas.reader import NoReply, PendingAttempt
from veritas.study import example, example_system
from veritas.study_plan import create, verify, write
from veritas.submission import Submission


class AssignedReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = Study.create(suites("challenge"))
        cls.packet = cls.study.packet
        cls.prompts = [r["prompt"] for r in cls.packet.records]
        cls.readers = [example_system("both"), example_system("id")]

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan, self.plan_id = self.save_plan(self.readers, "plán")
        self.folder = self.root / "Zadání A"
        self.work = self.root / "Soukromý běh"
        self.fingerprint = assign.issue(self.study, self.plan, self.plan_id, 1, self.folder)
        self.system = deepcopy(self.readers[0])
        self.options = dict(expected_sha256=self.fingerprint, system=self.system)
        self.calls = []

    def save_plan(self, readers, name):
        folder = self.root / name
        folder.mkdir()
        return folder / "plan.json", write(folder, create(self.study, list(readers), [], None))

    def respond(self, prompt):
        self.calls.append(prompt)
        return demo.respond(prompt, method="both")

    def test_projection_contains_only_the_task_and_one_undated_reader(self):
        self.assertEqual({p.name for p in self.folder.iterdir()}, {"assignment.json", "Reader.zip"})
        raw = (self.folder / "assignment.json").read_bytes()
        data = json.loads(raw)
        self.assertEqual(data["system"], {k: v for k, v in self.system.items() if k != "date"})
        self.assertEqual(set(data), {"schema", "protocol", "version", "plan_sha256", "reader", "system",
                                     "count", "requests_sha256", "packet_sha256"})
        self.assertNotIn(b"ID only", raw)
        self.assertNotIn(self.study.references_sha256.encode(), raw)
        self.assertNotIn(str(self.root).encode(), raw)
        self.assertEqual(digest(raw), self.fingerprint)
        self.assertEqual(data["reader"], 1)
        with ZipFile(self.folder / "Reader.zip") as z:
            self.assertEqual(sorted(z.namelist()), ["Reader/TASK.txt", "Reader/packet.json", "Reader/requests.jsonl"])
            self.assertEqual(digest(z.read("Reader/requests.jsonl")), self.packet.sha256)
        for method in ("both", "id"):
            expected = example_system(method)
            self.assertEqual(demo.settings(method) | {"date": expected["date"]}, expected)
        state = operator.preflight(self.folder, **self.options)
        self.assertEqual(state.plan_sha256, self.plan_id)
        self.assertEqual(state.requests_sha256, self.packet.sha256)
        self.assertEqual(state.count, len(self.prompts))
        self.assertFalse(self.work.exists())

    def test_same_prompts_but_different_settings_and_position(self):
        second = self.root / "Zadání B"
        other = assign.issue(self.study, self.plan, self.plan_id, 2, second)
        self.assertEqual((second / "Reader.zip").read_bytes(), (self.folder / "Reader.zip").read_bytes())
        self.assertNotEqual(other, self.fingerprint)
        for fingerprint, system in ((other, self.system), (self.fingerprint, self.readers[1])):
            with self.assertRaises(ValueError):
                operator.run(second, self.work, self.respond, system=system, expected_sha256=fingerprint)
            self.assertFalse(self.work.exists())
        self.assertFalse(self.calls)
        self.assertEqual(operator.preflight(second, system=self.readers[1], expected_sha256=other).reader, 2)

    def test_changed_plan_or_wrong_position_never_produces_a_transfer(self):
        for position in [False, 0, 3, 1.0]:
            with self.assertRaises(ValueError):
                assign.issue(self.study, self.plan, self.plan_id, position, self.work)
        for fingerprint in [None, "", "0" * 64, self.plan_id.upper()]:
            with self.assertRaises(ValueError):
                assign.issue(self.study, self.plan, fingerprint, 1, self.work)
        data = json.loads(self.plan.read_bytes())
        data["references_sha256"] = "0" * 64
        raw = encoded(data) + b"\n"
        self.plan.write_bytes(raw)
        with self.assertRaisesRegex(ValueError, "differs from the trusted"):
            assign.issue(self.study, self.plan, digest(raw), 1, self.work)
        self.assertFalse(self.work.exists())

    def test_undeclared_changes_are_rejected_before_the_first_call(self):
        for key, value in [("revision", "0.1.0"), ("revision", None), ("provider", "Other"),
                           ("model", "Reader"), ("kind", "classifier"), ("parameters", {"method": "id"}),
                           ("interface", "Different"), ("date", "2023-02-29"), ("exposure", "trained"),
                           ("conditions", dict(self.system["conditions"], attempts=2))]:
            settings = dict(self.system, **{key: value})
            with self.subTest(key=key), self.assertRaises(ValueError):
                operator.run(self.folder, self.work, self.respond, expected_sha256=self.fingerprint,
                             system=settings)
            self.assertFalse(self.work.exists())
        with self.assertRaises(ValueError):
            operator.run(self.folder, self.work, self.respond, **self.options, limit=True)
        with self.assertRaises(TypeError):
            operator.run(self.folder, self.work, None, **self.options)
        self.assertFalse(self.calls or self.work.exists())

    def test_generation_settings_are_compared_by_json_type_without_querying_a_model(self):
        options = dict(temperature=0, top_p=1, seed=5, max_output_tokens=500, reasoning_effort="low")
        system = dict(self.system, kind="generative", interface="test fixture", model="metadata fixture",
                      provider="fixture", revision="test", parameters=options)
        plan, fingerprint = self.save_plan([system], "settings")
        path = self.root / "metadata"
        expected = assign.issue(self.study, plan, fingerprint, 1, path)
        operator.preflight(path, expected_sha256=expected, system=system)
        for key, value in (("seed", 6), ("top_p", 1.0), ("max_output_tokens", 256),
                           ("temperature", False), ("reasoning_effort", "high"), ("api_key", "forbidden")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                wrong = dict(system, parameters=dict(options, **{key: value}))
                operator.run(path, self.work, self.respond, expected_sha256=expected, system=wrong)
        self.assertFalse(self.calls or self.work.exists())

    def test_changed_zip_and_extra_files_rejected_before_reading_prompts(self):
        extra = self.folder / "extra.txt"
        extra.write_bytes(b"extra")
        with self.assertRaisesRegex(ValueError, "inventory"):
            operator.run(self.folder, self.work, self.respond, **self.options)
        extra.rename(self.root / "outside.txt")
        path = self.folder / "Reader.zip"
        with ZipFile(path, "a") as archive:
            archive.writestr("Reader/extra.txt", "extra")
        with self.assertRaisesRegex(ValueError, "Reader.zip"):
            operator.run(self.folder, self.work, self.respond, **self.options)
        assigned = self.folder / "assignment.json"
        raw = encoded(dict(json.loads(assigned.read_bytes()), packet_sha256=digest(path.read_bytes()))) + b"\n"
        assigned.write_bytes(raw)
        with self.assertRaisesRegex(ValueError, "unexpected or duplicate file in reader ZIP"):
            operator.run(self.folder, self.work, self.respond, expected_sha256=digest(raw), system=self.system)
        self.assertFalse(self.calls or self.work.exists())

    def test_even_a_matching_digest_cannot_replace_format_validation(self):
        path = self.folder / "assignment.json"
        original = json.loads(path.read_bytes())
        for patch in ({"reader": True}, {"count": True}, {"count": len(self.prompts) + 1},
                      {"references": []}, {"system": self.system}, {"schema": "unknown"},
                      {"system": dict(original["system"], revision=None)}, {"plan_sha256": "12"},
                      {"requests_sha256": "0" * 64}, {"protocol": "v0"}, {"version": "other"}):
            raw = encoded(dict(original, **patch)) + b"\n"
            path.write_bytes(raw)
            with self.subTest(fields=tuple(patch)), self.assertRaises(ValueError):
                operator.run(self.folder, self.work, self.respond, system=self.system, expected_sha256=digest(raw))
        raw = encoded(original) + b"\n\n"
        path.write_bytes(raw)
        with self.assertRaises(ValueError):
            operator.preflight(self.folder, system=self.system, expected_sha256=digest(raw))
        self.assertFalse(self.calls or self.work.exists())

    def test_resume_under_another_plan_or_position_never_makes_a_call(self):
        operator.run(self.folder, self.work, self.respond, **self.options, limit=2)
        for name, systems, position in [("one", self.readers[:1], 1), ("other", self.readers[::-1], 2)]:
            plan, fingerprint = self.save_plan(systems, name)
            folder = self.root / ("different-" + name)
            expected = assign.issue(self.study, plan, fingerprint, position, folder)
            self.assertEqual((self.folder / "Reader.zip").read_bytes(), (folder / "Reader.zip").read_bytes())
            with self.assertRaisesRegex(ValueError, "different assignment"):
                operator.run(folder, self.work, self.respond, system=self.system, expected_sha256=expected,
                             resume=True)
        other_date = "2000-01-01" if self.system["date"] != "2000-01-01" else "2000-01-02"
        with self.assertRaisesRegex(ValueError, "saved session"):
            operator.run(self.folder, self.work, self.respond, expected_sha256=self.fingerprint,
                         system=dict(self.system, date=other_date), resume=True)
        self.assertEqual(self.calls, self.prompts[:2])
        self.assertEqual(operator.inspect(self.folder, self.work, **self.options).recorded, 2)

    def test_interrupted_first_attempt_requires_the_exact_pending_id(self):
        def interrupted(prompt):
            self.calls.append(prompt)
            raise RuntimeError("operator interruption")

        with self.assertRaisesRegex(RuntimeError, "interruption"):
            operator.run(self.folder, self.work, interrupted, **self.options)
        pending = operator.inspect(self.folder, self.work, **self.options)
        self.assertEqual(pending.pending, self.packet.records[0]["id"])
        with self.assertRaises(PendingAttempt):
            operator.run(self.folder, self.work, self.respond, **self.options, resume=True)
        with self.assertRaises(ValueError):
            operator.finish_pending(self.folder, self.work, self.packet.records[1]["id"],
                                    NoReply.TIMEOUT, **self.options)
        with self.assertRaises(ValueError):
            operator.finish_pending(self.folder, self.work, pending.pending, NoReply.TIMEOUT,
                                    system=self.readers[1], expected_sha256=self.fingerprint)
        self.assertEqual(self.calls, self.prompts[:1])
        state = operator.finish_pending(self.folder, self.work, pending.pending, NoReply.TIMEOUT, **self.options)
        self.assertEqual(state.recorded, 1)
        final = operator.run(self.folder, self.work, self.respond, **self.options, resume=True)
        self.assertEqual(self.calls, self.prompts)
        result = Submission.load(self.packet, final.submission)
        self.assertEqual(result.responses[pending.pending]["outcome"], "timeout")
        self.assertIsNone(result.responses[pending.pending]["output"])

    def test_complete_submission_matches_unmodified_rule_and_evaluator(self):
        self.plan, self.plan_id = self.save_plan(self.readers[:1], "single")
        folder = self.root / "one"
        fingerprint = assign.issue(self.study, self.plan, self.plan_id, 1, folder)
        opts = dict(system=self.system, expected_sha256=fingerprint)
        state = operator.run(folder, self.work, self.respond, limit=2, **opts)
        self.assertEqual(state.added, 2)
        self.assertIsNone(state.submission)
        result = operator.run(folder, self.work, self.respond, resume=True, **opts)
        self.assertEqual(result.added, len(self.prompts) - 2)
        self.assertEqual({f.name for f in result.submission.iterdir()}, {"responses.jsonl", "run.json"})
        collected = Submission.load(self.packet, result.submission)
        self.assertEqual(collected.bytes(), example(self.packet, "both").bytes())
        receipt, _ = verify(self.plan, self.plan_id, self.study, [], None, [collected])
        self.assertTrue(receipt["expected_digest_supplied"])
        state = operator.run(folder, self.work, self.respond, resume=True, **opts)
        self.assertEqual(state.added, 0)
        self.assertEqual(self.calls, self.prompts)
        (self.work / "collection/latest").write_bytes(b"0" * 64)
        with self.assertRaises(ValueError):
            operator.run(folder, self.work, self.respond, resume=True, **opts)
        self.assertEqual(self.calls, self.prompts)

    def test_workspace_and_assignment_are_separate(self):
        for location in [self.folder / "work", self.folder, self.root]:
            with self.assertRaisesRegex(ValueError, "separate"):
                operator.run(self.folder, location, self.respond, **self.options)
        self.work.mkdir()
        with self.assertRaisesRegex(ValueError, "already exists"):
            operator.run(self.folder, self.work, self.respond, **self.options)
        with self.assertRaisesRegex(ValueError, "original private"):
            operator.run(self.folder, self.work, self.respond, resume=True, **self.options)
        self.assertFalse(self.calls)
