"""Offline format fixtures only. No provider calls, scores or demonstrations of model quality."""

from contextlib import redirect_stderr, redirect_stdout
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import batch_responses as importer
from veritas.datasets import create_suite
from veritas.protocol import Study, digest, encoded, suites
from veritas.study import example
from veritas.submission import CONDITIONS, Submission

SECRET = "private-field-must-not-leak"
MODEL = "fixture-only-invalid-model"
REVISION = "fixture-only-invalid-model-v1"


def lines(items):
    return b"".join(encoded(item) + b"\n" for item in items)


def result(n, text):
    content = [dict(type="output_text", text=text)]
    final = dict(type="message", role="assistant", content=content, status="completed")
    body = dict(id=f"response_{n}", object="response", model=REVISION, status="completed", instructions=None,
                reasoning={"effort": "low"}, max_output_tokens=220, temperature=0.0, top_p=1.0,
                tools=[], previous_response_id=None, truncation="disabled", text={"format": {"type": "text"}},
                output=[dict(type="reasoning", summary=[dict(text=SECRET)]), final])
    return dict(id=f"batch_req_{n}", custom_id=f"job_{n}",
                response=dict(status_code=200, request_id=f"request_{n}", body=body), error=None)


class Batch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        study = Study.create(suites("challenge"))
        cls.packet = study.packet
        # The delivered input/output transport is checked with real deterministic rule text.
        cls.rule = example(cls.packet, "both")
        cls.inputs = []
        cls.results = []
        for n, req in enumerate(cls.packet.records):
            body = dict(model=MODEL, input=req["prompt"], max_output_tokens=220, temperature=0, top_p=1,
                        reasoning={"effort": "low"}, store=False)
            cls.inputs.append(dict(custom_id=f"job_{n}", method="POST", url="/v1/responses", body=body))
            cls.results.append(result(n, cls.rule.responses[req["id"]]["output"]))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "out"
        self.read = self.root / "reader.zip"
        self.packet.write_zip(self.read)
        self.asked = self.root / "asked"
        self.asked.write_bytes(lines(self.inputs))
        self.answered = self.root / "answered"
        self.answered.write_bytes(lines(self.results[::-1]))
        self.meta = self.root / "system"
        self.system = dict(kind="generative", provider="OpenAI", model=MODEL, revision=REVISION,
                           interface=importer.INTERFACE, date="2026-03-19", exposure="public",
                           conditions=CONDITIONS, parameters=dict(max_output_tokens=220, temperature=0.0,
                           top_p=1.0, reasoning_effort="low", seed="not-applicable"))
        self.meta.write_bytes(encoded(self.system))

    def check(self):
        return importer.check(self.read, self.packet.sha256, self.meta, self.asked)

    def cli(self, cmd, *args, status=0):
        stream = io.StringIO()
        with redirect_stdout(stream), redirect_stderr(stream):
            try:
                code = importer.main([cmd, "--packet", str(self.read), "--requests-sha256", self.packet.sha256,
                                      "--system", str(self.meta), "--input", str(self.asked), *map(str, args)])
            except SystemExit as exc:
                code = exc.code
        self.assertEqual(code, status, stream.getvalue())
        self.assertNotIn(SECRET, stream.getvalue())
        return stream.getvalue()

    def collect(self, *files):
        checked = self.check()
        return importer.collect(checked, checked.sha256, files or [self.answered], self.out)

    def test_out_of_order_recorded_rule_text_roundtrips_with_no_network(self):
        with patch("socket.socket", side_effect=AssertionError("network call")):
            pin = self.cli("check").splitlines()[-1].split()[-1]
            self.assertEqual(pin, self.check().sha256)
            log = self.cli("collect", "--check-sha256", pin, "--results", self.answered, "--out", self.out)
        self.assertIn("20/20 usable", log)
        imported = Submission.load(self.packet, self.out / "submission")
        self.assertEqual(imported.bytes(), self.rule.bytes())
        receipt = json.loads((self.out / "import.json").read_bytes())
        self.assertEqual(receipt["results_file_sha256"], [digest(self.answered.read_bytes())])
        self.assertTrue(receipt["requires_human_review"])
        self.assertEqual(set(receipt["files"]), {"run.json", "responses.jsonl"})
        for file in self.out.rglob("*"):
            if file.is_file():
                data = file.read_bytes()
                for marker in (SECRET.encode(), b"job_0", b"batch_req_", b"request_0", b"response_0"):
                    self.assertNotIn(marker, data)

    def test_distinct_prompt_shapes_and_unsorted_file(self):
        records = copy.deepcopy(self.inputs)
        for i, record in enumerate(records):
            prompt = record["body"]["input"]
            content = [{"type": "input_text", "text": prompt}] if i % 2 else prompt
            record["body"]["input"] = [dict(role="user", content=content)]
        self.asked.write_bytes(lines(records[::-1]).replace(b"\n", b"\r\n"))
        self.assertEqual(self.collect()["parse"], {"usable": 20})

    def test_in_memory_edits_cannot_keep_the_checked_input_digest(self):
        for field in ("date", "settings", "mapping", "prompt", "order", "receipt"):
            checked = self.check()
            pin = checked.sha256
            mapping = checked.mapping
            if field == "date":
                checked.system["date"] = "2026-03-20"
            elif field == "settings":
                checked.system["parameters"]["temperature"] = 0.1
            elif field == "mapping":
                mapping["job_0"], mapping["job_1"] = mapping["job_1"], mapping["job_0"]
            elif field == "prompt":
                checked.packet.records[0]["prompt"] += " "
            elif field == "order":
                checked.packet.records.reverse()
            else:
                checked.receipt["count"] += 1
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "memory|separately"):
                importer.collect(checked, pin, [self.answered], self.out)
            self.assertFalse(self.out.exists())

    def test_iteration_cannot_edit_the_checked_snapshot(self):
        checked = self.check()

        def delayed():
            checked.system["date"] = "2026-03-20"
            checked.mapping.clear()
            yield self.answered

        receipt = importer.collect(checked, checked.sha256, delayed(), self.out)
        run = Submission.load(self.packet, self.out / "submission")
        self.assertEqual(run.bytes(), self.rule.bytes())
        self.assertEqual(run.system, self.system)
        self.assertEqual(receipt["parse"], {"usable": 20})

    def test_replay_is_read_only_and_ignores_the_order_of_files(self):
        first = self.root / "first"
        records = copy.deepcopy(self.results)
        for row in records[:7]:
            row["response"]["body"].update(temperature=0, top_p=1)
        first.write_bytes(lines(records[:7]))
        self.answered.write_bytes(lines(records[7:]))
        receipt = self.collect(first, self.answered)
        checked = self.check()
        other = self.root / "other"
        self.assertEqual(receipt, importer.collect(checked, checked.sha256, [self.answered, first], other))
        pin = digest((self.out / "import.json").read_bytes())

        def snapshot():
            return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in self.root.rglob("*") if p.is_file()}

        previous = snapshot()
        with patch("socket.socket", side_effect=AssertionError("network call")), \
                patch.object(importer, "_new_output", side_effect=AssertionError("opened for writing")):
            log = self.cli("verify", "--check-sha256", checked.sha256, "--results", self.answered,
                           "--results", first, "--imported", self.out, "--import-sha256", pin)
        self.assertIn("20 original attempts", log)
        self.assertNotIn("job_0", log)
        self.assertEqual(previous, snapshot())

    def test_replay_checks_service_failures_and_original_file_bytes(self):
        errors = self.root / "errors"
        failure = dict(self.results[0], response=None, error=dict(code="request_timeout", message=SECRET))
        errors.write_bytes(lines([failure]))
        self.answered.write_bytes(lines(self.results[1:]))
        receipt = self.collect(self.answered, errors)
        checked = self.check()
        pin = digest((self.out / "import.json").read_bytes())
        self.assertEqual(receipt, importer.verify(checked, checked.sha256, [errors, self.answered], self.out, pin))
        errors.write_bytes(lines([failure]).replace(b"\n", b"\r\n"))
        with self.assertRaisesRegex(ValueError, "receipt"):
            importer.verify(checked, checked.sha256, [errors, self.answered], self.out, pin)
        with self.assertRaisesRegex(ValueError, "missing"):
            importer.verify(checked, checked.sha256, [self.answered], self.out, pin)

    def test_replay_detects_valid_repacked_submission_and_rewritten_receipts(self):
        self.collect()
        checked = self.check()
        log = self.out / "import.json"
        original_log = log.read_bytes()
        folder = self.out / "submission"
        run = Submission.load(self.packet, folder)
        pin = digest(original_log)

        def replay(expected=pin):
            return importer.verify(checked, checked.sha256, [self.answered], self.out, expected)

        run.system["date"] = "2026-03-20"
        run.write(folder)
        Submission.load(self.packet, folder)
        with self.assertRaisesRegex(ValueError, "run.json"):
            replay()
        changed = json.loads(original_log)
        changed["files"]["run.json"] = digest((folder / "run.json").read_bytes())
        log.write_bytes(encoded(changed) + b"\n")
        with self.assertRaisesRegex(ValueError, "separately"):
            replay()
        with self.assertRaisesRegex(ValueError, "receipt"):
            replay(digest(log.read_bytes()))
        log.write_bytes(original_log)
        run.system["date"] = self.system["date"]
        run.write(folder)
        replay()
        replies = folder / "responses.jsonl"
        replies.write_bytes(replies.read_bytes()[:-1])
        with self.assertRaisesRegex(ValueError, "responses.jsonl"):
            replay()
        self.assertFalse(replies.read_bytes().endswith(b"\n"))

    def test_replay_rejects_extra_files_without_echoing_names_or_contents(self):
        pin = self.check().sha256
        log = self.cli("collect", "--check-sha256", pin, "--results", self.answered, "--out", self.out)
        expected = digest((self.out / "import.json").read_bytes())
        self.assertIn("Import SHA-256 " + expected, log)
        for parent in (self.out, self.out / "submission"):
            extra = parent / SECRET
            extra.write_text(SECRET)
            self.cli("verify", "--check-sha256", pin, "--results", self.answered,
                     "--imported", self.out, "--import-sha256", expected, status=2)
            self.assertEqual(extra.read_text(), SECRET)
            extra.unlink()

    def test_no_normalization_repair_or_drop(self):
        texts = ["", "  \r\n", "⛔ čřž\n", "~~~json\n{}\n~~~", '{"id":', '{"a":1,"a":2}',
                 self.results[3]["response"]["body"]["output"][-1]["content"][0]["text"]]
        attempts = copy.deepcopy(self.results)
        for i, text in enumerate(texts):
            attempts[i] = result(i, text)
        body = attempts[2]["response"]["body"]
        body["output"][-1]["content"] = [{"type": "refusal", "refusal": texts[2]}]
        attempts[4]["response"]["body"]["status"] = "incomplete"
        attempts[4]["response"]["body"]["incomplete_details"] = {"reason": "max_output_tokens"}
        self.answered.write_bytes(lines(attempts[::-1]))
        receipt = self.collect()
        self.assertEqual(receipt["parse"], {"empty": 2, "wrong_id": 1, "invalid_format": 4, "usable": 13})
        self.assertEqual(receipt["outcomes"]["refusal"], 1)
        self.assertEqual(receipt["incomplete_with_text"], 1)
        self.assertEqual(sum(receipt["outcomes"].values()), 20)
        run = Submission.load(self.packet, self.out / "submission")
        for request, text in zip(self.packet.records, texts):
            self.assertEqual(run.responses[request["id"]]["output"], text)
            self.assertEqual(run.responses[request["id"]]["outcome"], "response")

    def test_confirmed_no_text_failures_in_a_separate_file(self):
        errors = self.root / "errors"
        attempts = copy.deepcopy(self.results)
        for i, code in enumerate(("batch_expired", "context_length_exceeded", "rate_limit_exceeded")):
            error = dict(code=code, message=SECRET)
            if i == 0:
                attempts[i].update(response=None, error=error)
            else:
                attempts[i].update(response=dict(status_code=400, body=dict(error=error)))
        errors.write_bytes(lines(attempts[:3]))
        self.answered.write_bytes(lines(attempts[3:]))
        self.assertIn("17/20 usable", self.cli("collect", "--check-sha256", self.check().sha256,
                                               "--results", self.answered, "--results", errors, "--out", self.out))
        run = Submission.load(self.packet, self.out / "submission")
        for i, expected in enumerate(("timeout", "context_limit", "transport_error")):
            attempt = run.responses[self.packet.records[i]["id"]]
            self.assertEqual(attempt["outcome"], expected)
            self.assertIsNone(attempt["output"])
        self.assertNotIn(SECRET.encode(), (self.out / "import.json").read_bytes())

    def test_fail_instead_of_joining_by_position(self):
        for attempts in (self.results[:-1], [*self.results, self.results[0]],
                         [dict(self.results[0], custom_id="other"), *self.results[1:]]):
            self.answered.write_bytes(lines(attempts))
            with self.assertRaisesRegex(ValueError, "missing|unknown|duplicate"):
                self.collect()
            self.assertFalse(self.out.exists())

    def test_prompt_bytes_no_tools_and_settings(self):
        prompt = self.inputs[0]["body"]["input"]
        for updates in (dict(input=prompt.rstrip()), dict(input=self.inputs[1]["body"]["input"]),
                        dict(input=[{"role": "system", "content": prompt}]), dict(input=[{"role":"user"}]*2),
                        dict(input=[{"role": "user", "content": [{"type":"input_image", "text":prompt}]}]),
                        dict(instructions=SECRET), dict(model="other"), dict(max_output_tokens=True),
                        dict(temperature=False), dict(tools=[{}]), dict(previous_response_id="prior"),
                        dict(reasoning={"effort": "high"}), dict(truncation="auto"),
                        dict(text={"format": {"type": "json_object"}}), dict(stream=True),
                        dict(seed=3), dict(conversation="earlier"), dict(store=True)):
            with self.subTest(field=next(iter(updates))):
                first = dict(self.inputs[0], body={**self.inputs[0]["body"], **updates})
                self.asked.write_bytes(lines([first, *self.inputs[1:]]))
                self.cli("check", status=2)
                self.assertFalse(self.out.exists())

    def test_missing_duplicate_or_contradictory_input_identity(self):
        for asked in (self.inputs[:1], [*self.inputs, self.inputs[-1]],
                      [dict(self.inputs[0], custom_id=self.packet.records[1]["id"]), *self.inputs[1:]],
                      [dict(self.inputs[0], url="/v1/chat/completions"), *self.inputs[1:]]):
            self.asked.write_bytes(lines(asked))
            with self.assertRaises(ValueError):
                self.check()
        with self.assertRaisesRegex(ValueError, "digest"):
            importer.check(self.read, "a" * 64, self.meta, self.asked)

    def test_never_select_one_part_or_retry_ambiguous_failures(self):
        base = copy.deepcopy(self.results[0]["response"]["body"]["output"])
        final = base[-1]
        duplicate = dict(final, content=final["content"] * 2)
        for mismatch in (dict(model="other"), dict(id="response_1"), dict(status="in_progress"),
                         dict(output=base[:1]), dict(output=[]), dict(output=[*base, final]),
                         dict(output=[duplicate]), dict(output=[dict(final, role="system")]),
                         dict(output=[*base, {"type": "function_call"}]), dict(temperature=True),
                         dict(max_output_tokens=222), dict(previous_response_id=SECRET), dict(tools=[{}]),
                         dict(instructions=SECRET), dict(reasoning={"effort": "medium"}),
                         dict(text={"format":{"type":"json_object"}}), dict(incomplete_details={})):
            record = copy.deepcopy(self.results[0])
            record["response"]["body"].update(mismatch)
            self.answered.write_bytes(lines([record, *self.results[1:]]))
            with self.subTest(field=next(iter(mismatch))), self.assertRaises(ValueError):
                self.collect()
            self.assertFalse(self.out.exists())

    def test_batch_and_request_ids_receive_independent_checks(self):
        for updates in (dict(id=self.results[1]["id"]), dict(error={"code": "server_error"}),
                        dict(response=None, error={"code": "unspecified"}),
                        dict(response=None, error={"code": "server_error", "text": "submission"}),
                        dict(response=dict(status_code=401, body=dict(error=dict(code="unauthorized"))))):
            self.answered.write_bytes(lines([dict(self.results[0], **updates), *self.results[1:]]))
            with self.assertRaises(ValueError):
                self.collect()
            self.assertFalse(self.out.exists())
        rec = copy.deepcopy(self.results[0])
        rec["response"]["request_id"] = "request_1"
        self.answered.write_bytes(lines([rec, *self.results[1:]]))
        with self.assertRaises(ValueError):
            self.collect()

    def test_irrelevant_fields_and_secret_text_do_not_leak_in_parse_errors(self):
        pin = self.check().sha256
        for line in (b'{"duplicate":1,"duplicate":1}', b'{"a":NaN}', b'{"a":"\\ud800"}',
                     b'\xff', b'', b'[]', b'{"' + SECRET.encode() + b'":1,"' + SECRET.encode() + b'":1}'):
            self.answered.write_bytes(line + b"\n")
            self.cli("collect", "--check-sha256", pin, "--results", self.answered, "--out", self.out, status=2)
            self.assertFalse(self.out.exists())

    def test_unreported_values_remain_unknown_and_public_tasks_stay_public(self):
        self.meta.write_bytes(encoded(dict(self.system, exposure="unseen")))
        self.cli("check", status=2)
        settings = dict(self.system["parameters"], temperature=None, top_p=None)
        self.meta.write_bytes(encoded(dict(self.system, parameters=settings)))
        documents = copy.deepcopy(self.inputs)
        for item in documents:
            del item["body"]["temperature"], item["body"]["top_p"]
        self.asked.write_bytes(lines(documents))
        inconsistent = copy.deepcopy(self.results)
        inconsistent[1]["response"]["body"]["temperature"] = 1.0
        self.answered.write_bytes(lines(inconsistent))
        with self.assertRaisesRegex(ValueError, "generation"):
            self.collect()
        self.answered.write_bytes(lines(self.results))
        self.collect()
        saved = Submission.load(self.packet, self.out / "submission")
        self.assertIsNone(saved.system["parameters"]["temperature"])

    def test_withheld_requires_matched_registration_and_exact_settings(self):
        from tools import fresh_study
        system = dict(self.system, exposure="unseen")
        self.meta.write_bytes(encoded(system))
        csv = self.root / "private.csv"
        csv.write_bytes(b"id,label,value,unit\nJ78,West Arm,12,km\nJ79,East Arm,17,km\n")
        suite = self.root / "holdout"
        suite.mkdir()
        create_suite(csv, suite, "paired")
        reader = Study.create(suites(str(suite))).packet
        path = self.root / "new.zip"
        reader.write_zip(path)
        records = [dict(self.inputs[0], custom_id=r["id"], body=dict(self.inputs[0]["body"], input=r["prompt"]))
                   for r in reader.records]
        self.asked.write_bytes(lines(records))
        registry = self.root / "plan"
        pin, receipt = fresh_study.register(suite, [system], registry)
        opts = dict(suite=suite, registration=registry, registration_sha256=pin)
        args = path, reader.sha256, self.meta, self.asked
        data = importer.check(*args, **opts)
        self.assertEqual(data.receipt["plan"]["assignment_sha256"], receipt["assignment_sha256"]["reader-1"])
        from tools import batch_input
        prepared = self.root / "isolated"
        count, preparation = batch_input.prepare(prepared, assignment=registry / "reader-1",
                                                 assignment_sha256=receipt["assignment_sha256"]["reader-1"])
        self.assertEqual(count, len(reader.records))
        pinned = importer.check(path, reader.sha256, self.meta, prepared / "input.jsonl",
                                preparation_sha256=preparation, **opts)
        self.assertEqual(pinned.receipt["plan"], data.receipt["plan"])
        with self.assertRaisesRegex(ValueError, "registration"):
            importer.check(path, reader.sha256, self.meta, prepared / "input.jsonl",
                           preparation_sha256=preparation)
        with self.assertRaisesRegex(ValueError, "overlap"):
            importer.check(self.read, self.packet.sha256, self.meta, self.asked,
                           **dict(opts, suite=Path(__file__).resolve().parents[1] / "challenge"))
        with self.assertRaisesRegex(ValueError, "different prompts"):
            importer.check(self.read, self.packet.sha256, self.meta, self.asked, **opts)
        self.meta.write_bytes(encoded(dict(system, revision="fixture-v2")))
        with self.assertRaisesRegex(ValueError, "not registered"):
            importer.check(*args, **opts)

    def test_metadata_drift_or_existing_destination_cannot_replace_the_first_import(self):
        pin = self.check().sha256
        self.meta.write_bytes(encoded(dict(self.system, date="2026-03-20")))
        with self.assertRaisesRegex(ValueError, "separately"):
            importer.collect(self.check(), pin, [self.answered], self.out)
        self.assertFalse(self.out.exists())
        self.collect()
        before = (self.out / "import.json").read_bytes()
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.collect()
        self.assertEqual(before, (self.out / "import.json").read_bytes())
