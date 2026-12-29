"""Exercise both loopback protocols, journal integrity and failure recovery without installed models."""
from __future__ import annotations

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch

from veritas.protocol import digest, encoded
from veritas.world import guided, trial
from veritas.world.local import Endpoint, LocalError, SCHEMA_PIN, response_schema
from tests.test_prompt_trial import invoke, prepare

RAW = '  {"id":"wrong"}\n\n  '


class Server(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, value, status=200):
        body = encoded(value)
        self.send_response(status)
        if status == 302:
            self.send_header("Location", "/other")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        srv = self.server
        srv.paths.append(self.path)
        if self.path == "/api/tags":
            return self.send({"models": [{"name": "local:latest", "digest": srv.pin}]})
        if self.path == "/api/version":
            return self.send({"version": "0.40.26"})
        if self.path == "/v1/models":
            return self.send({"data": [{"id": "local", "object": "model"}]})
        if self.path == "/api/v1/models":
            return self.send({"models": [{"key": "local", "type": "llm", "remote": srv.remote,
                                          "size_bytes": 1000, "quantization": {"name": srv.pin}}]})
        self.send({}, 404)

    def do_POST(self):
        srv = self.server
        srv.paths.append(self.path)
        body = self.rfile.read(int(self.headers["Content-Length"]))
        req = json.loads(body)
        if self.path == "/api/show":
            srv.metadata.append(req)
            return self.send({"remote_host": "private" if srv.remote else ""})
        srv.posts.append((self.path, req, self.headers.get("Authorization")))
        if srv.fail:
            return self.send({"message": "PRIVATE_SERVER"}, 302)
        msg = dict(role="assistant", content=RAW)
        if self.path == "/api/chat":
            return self.send(dict(model="local", done=True, message=msg))
        if self.path == "/v1/chat/completions":
            return self.send(dict(model="local", choices=[dict(message=msg, finish_reason="length")]))
        self.send({}, 404)


@contextmanager
def mock():
    with HTTPServer(("127.0.0.1", 0), Server) as srv:
        srv.metadata = []
        srv.paths, srv.posts, srv.pin, srv.remote, srv.fail = [], [], "c" * 64, False, False
        worker = threading.Thread(target=lambda: srv.serve_forever(poll_interval=0.01), daemon=True)
        worker.start()
        try:
            yield srv
        finally:
            srv.shutdown()
            worker.join(timeout=3)


class TestLocal(unittest.TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.folder = Path(d.name)
        self.source = self.folder / "empty.json"
        self.plan = prepare()
        self.source.write_bytes(trial.save(self.plan, self.plan.blank("PRIVATE_OWNER")))

    def args(self, srv, engine="ollama", name="run"):
        return ["run-local", self.source, "--engine", engine, "--port", srv.server_port,
                "--model", "local", "--out", self.folder / name]

    def test_check_only_reads_metadata_and_never_opens_a_generation_or_session(self):
        for engine in ("ollama", "lm-studio"):
            with mock() as srv:
                listing = self.args(srv, engine)[:-2] + ["--check-only", "--json-schema"]
                for bad in (["--limit", 1], ["--resume"], ["--requests-sha256", "9" * 64]):
                    self.assertEqual(invoke(*listing, *bad)[0], 2)
                    self.assertFalse(srv.paths)
                status, out, err = invoke(*listing, "--requests-sha256", self.plan.pin)
                self.assertEqual((status, err), (0, ""))
                for text in (self.plan.pin, "6 planned calls", "No prompts sent", "untested"):
                    self.assertIn(text, out)
                self.assertNotIn("PRIVATE_OWNER", out)
                self.assertEqual(srv.metadata, [{"model": "local:latest"}] if engine == "ollama" else [])
                self.assertEqual(srv.paths, ["/api/tags", "/api/show", "/api/version"] if engine == "ollama"
                                 else ["/v1/models", "/api/v1/models"])
                srv.remote = True
                self.assertEqual(invoke(*listing)[0], 2)
                self.assertEqual(srv.posts, [])
                self.assertEqual(list(self.folder.iterdir()), [self.source])

    def test_copied_command_rejects_another_test_before_contacting_the_server(self):
        test = self.plan
        different = trial.design(test.base.rows, test.base.codes[0], test.mode, test.notes[::-1])
        self.source.write_bytes(trial.save(different, different.blank()))
        for engine in ("ollama", "lm-studio"):
            with mock() as srv:
                status, _, error = invoke(*self.args(srv, engine), "--requests-sha256", test.pin)
                self.assertEqual(status, 2)
                self.assertIn("request digest differs", error)
                self.assertEqual((srv.posts, srv.paths), ([], []))
                self.assertFalse((self.folder / "run").exists())

    def test_six_fresh_chats_with_alternating_order_and_exact_bytes(self):
        for engine in ("ollama", "lm-studio"):
            with mock() as srv, patch.dict(os.environ, {"HTTP_PROXY": "http://127.0.0.1:1"}):
                args = self.args(srv, engine, engine) + ["--requests-sha256", self.plan.pin]
                self.assertEqual(invoke(*args, "--limit", 3)[0], 0)
                self.assertEqual(len(srv.posts), 3)
                self.assertEqual(invoke(*args, "--resume")[0], 0)
                self.assertEqual(len(srv.posts), 6)
                seq = [(0, 0), (1, 0), (1, 1), (0, 1), (0, 2), (1, 2)]
                for (side, i), (path, req, authorization) in zip(seq, srv.posts):
                    expected = self.plan.arms[side].packet.records[i]["prompt"]
                    self.assertEqual(req["messages"], [{"role": "user", "content": expected}])
                    self.assertFalse(req["stream"])
                    self.assertNotIn("tools", req)
                    self.assertNotIn("PRIVATE_OWNER", str(req))
                    self.assertIsNone(authorization)
                    self.assertEqual(path, "/api/chat" if engine == "ollama" else "/v1/chat/completions")
                    self.assertEqual(req.get("options", req)["temperature"], 0)
                folder = self.folder / engine / "result"
                data = (folder / "test.json").read_bytes()
                self.assertEqual(data.count(b"PRIVATE_OWNER"), 0)
                _, runs = trial.restore(data)
                self.assertTrue(all(x["output"] == RAW for run in runs for x in run["replies"]))
                self.assertEqual(invoke(*args, "--resume")[0], 2)
                self.assertEqual(len(srv.posts), 6)
                self.assertEqual(invoke("gate", folder / "test.json", "--max-invalid", 0)[0], 1)
                receipt = json.loads((folder / "receipt.json").read_bytes())
                self.assertEqual(receipt["requests_sha256"], self.plan.pin)
                self.assertEqual(receipt["settings"]["model_sha256"], srv.pin if engine == "ollama" else None)

    def test_ordinary_single_reader_and_explicit_transport_failure(self):
        self.source.write_bytes(guided.save(self.plan.base, "quick", [dict(name="", replies=[])]))
        with mock() as srv:
            srv.fail = True
            args = self.args(srv)
            code, out, err = invoke(*args)
            self.assertEqual(code, 2)
            self.assertNotIn("PRIVATE_SERVER", out + err)
            self.assertNotIn("/other", srv.paths)
            self.assertEqual(len(srv.posts), 1)
            srv.fail = False
            self.assertEqual(invoke(*args, "--resume")[0], 0)
            self.assertEqual(len(srv.posts), 3)
            _, _, runs = guided.restore((self.folder / "run/result/test.json").read_bytes())
            self.assertEqual(runs[0]["replies"][0]["outcome"], "transport_error")
            self.assertEqual(runs[0]["replies"][1]["output"], RAW)

    def test_pending_or_tampered_records_block_new_calls(self):
        with mock() as srv:
            args = self.args(srv)
            self.assertEqual(invoke(*args, "--limit", 1)[0], 0)
            log = self.folder / "run/journal/0001.end.json"
            original = log.read_bytes()
            log.write_bytes(original.replace(b"wrong", b"changed"))
            self.assertEqual(invoke(*args, "--resume")[0], 2)
            log.unlink()
            self.assertEqual(invoke(*args, "--resume")[0], 2)
            self.assertEqual(len(srv.posts), 1)
            self.assertFalse((self.folder / "run/result").exists())

    def test_pin_changed_settings_and_model_block_generation(self):
        for engine in ("ollama", "lm-studio"):
            with mock() as srv:
                args = self.args(srv, engine, engine)
                self.assertEqual(invoke(*args, "--requests-sha256", "d" * 64)[0], 2)
                self.assertFalse(srv.paths)
                self.assertEqual(invoke(*args, "--limit", 2)[0], 0)
                self.assertEqual(invoke(*args, "--max-tokens", 1, "--resume")[0], 2)
                srv.pin = "b" * 64
                self.assertEqual(invoke(*args, "--resume")[0], 2)
                self.assertEqual(len(srv.posts), 2)

    def test_reject_remote_model_before_prompt(self):
        for engine in ("ollama", "lm-studio"):
            with mock() as srv:
                srv.remote = True
                self.assertEqual(invoke(*self.args(srv, engine))[0], 2)
                self.assertFalse(srv.posts)
                self.assertFalse((self.folder / "run").exists())
            for name in ("", "user:cloud", "qwen-cloud", "local\n", "https://offsite/model"):
                with self.assertRaises(LocalError):
                    Endpoint(engine, name, 1234)
            for port in (-1, 0, 99999, True, "1234"):
                with self.assertRaises(LocalError):
                    Endpoint(engine, "local", port)

    def test_runner_uses_only_valid_final_assistant_content(self):
        server = Endpoint("lm-studio", "local", 1234)
        for msg in ({"content": "a", "role": "user"}, {"content": "b", "role": "assistant", "tool_calls": [{}]},
                    {"role": "assistant", "content": "a" * 65537}):
            with patch.object(Endpoint, "_json", return_value={"model": "local", "choices": [{"message": msg}]}):
                self.assertEqual(server.call("test")["outcome"], "transport_error")
        with patch.object(Endpoint, "_json", side_effect=TimeoutError()):
            self.assertEqual(server.call("test"), dict(outcome="timeout", output=None))
        with patch.object(Endpoint, "_json", return_value=dict(model="other", choices=[
                dict(message=dict(role="assistant", content="wrong model"))])):
            self.assertEqual(server.call("test")["outcome"], "transport_error")
        with patch.object(Endpoint, "_json", return_value=dict(model="local", choices=[
                dict(message=dict(role="assistant", refusal="policy"))])):
            self.assertEqual(server.call("test")["outcome"], "refusal")

    def test_completed_journal_verifies_without_any_server(self):
        for engine in ("ollama", "lm-studio"):
            with mock() as srv:
                self.assertEqual(invoke(*self.args(srv, engine, engine))[0], 0)
            out = self.folder / engine
            pin = digest((out / "result/receipt.json").read_bytes())
            cmd = ["verify-local", self.source, out]
            with patch.object(Endpoint, "_json", side_effect=AssertionError("network used during audit")):
                status, message, err = invoke(*cmd, "--requests-sha256", self.plan.pin, "--receipt-sha256", pin)
                self.assertEqual(status, 0)
                self.assertIn(pin, message)
                self.assertNotIn("PRIVATE", message + err)
                self.assertEqual(invoke(*cmd, "--receipt-sha256", "9" * 64)[0], 2)
                self.assertEqual(invoke(*cmd, "--requests-sha256", "9" * 64)[0], 2)
            for path in (out / "run.json", *sorted((out / "result").iterdir()),
                         out / "journal/0004.begin.json", out / "journal/0006.end.json"):
                with self.subTest(file=path.name):
                    original = path.read_bytes()
                    path.write_bytes(original + b"PRIVATE_DATA")
                    status, message, err = invoke(*cmd)
                    self.assertEqual(status, 2)
                    self.assertNotIn("PRIVATE", message + err)
                    path.write_bytes(original)
            self.assertEqual(invoke(*cmd)[0], 0)

    def test_edited_and_rehashed_report_is_not_the_collected_result(self):
        with mock() as srv:
            self.assertEqual(invoke(*self.args(srv))[0], 0)
        out = self.folder / "run"
        result = out / "result"
        raw = (result / "test.json").read_bytes()
        plan, replies = trial.restore(raw)
        replies[0]["replies"][0]["output"] = "PRIVATE_SUBSTITUTION"
        changed = trial.save(plan, replies)
        (result / "test.json").write_bytes(changed)
        sums = result / "SHA256SUMS"
        sums.write_bytes(sums.read_bytes().replace(digest(raw).encode(), digest(changed).encode()))
        code, stdout, stderr = invoke("verify-local", self.source, out)
        self.assertEqual(code, 2)
        self.assertNotIn("PRIVATE", stdout + stderr)
        self.assertEqual((result / "test.json").read_bytes(), changed)

    def test_single_reader_and_partial_journals(self):
        self.source.write_bytes(guided.save(self.plan.base, "quick", [dict(name="", replies=[])]))
        cmd = ["verify-local", self.source, self.folder / "run"]
        with mock() as srv:
            args = self.args(srv)
            self.assertEqual(invoke(*args, "--limit", 1)[0], 0)
            self.assertEqual(invoke(*cmd)[0], 2)
            self.assertEqual(len(srv.posts), 1)
            self.assertEqual(invoke(*args, "--resume")[0], 0)
        self.assertEqual(invoke(*cmd)[0], 0)
        (self.folder / "run/journal/0002.end.json").unlink()
        self.assertEqual(invoke(*cmd)[0], 2)

    def test_explicit_remote_metadata_under_details_or_loaded_instances(self):
        with patch.object(Endpoint, "_json", side_effect=[
                dict(data=[{"id": "local"}]),
                dict(models=[dict(key="local", type="llm", size_bytes=42,
                                  loaded_instances=[dict(id="local", isRemote=True)])])]):
            with self.assertRaises(LocalError):
                Endpoint("lm-studio", "local", 1234).identify()
        with patch.object(Endpoint, "_json", side_effect=[
                dict(models=[dict(name="local:latest", digest="c" * 64, details={"isCloud": True})]), {}]):
            with self.assertRaises(LocalError):
                Endpoint("ollama", "local", 11434).identify()

    def test_stop_at_portable_file_limit_before_further_calls(self):
        with mock() as srv, patch("veritas.world.local_run.MAX_OUTPUT", 10):
            args = self.args(srv)
            status, _, error = invoke(*args)
            self.assertEqual(status, 2)
            self.assertIn("size", error)
            self.assertEqual(len(srv.posts), 1)
            self.assertTrue((self.folder / "run/journal/0001.end.json").is_file())
            self.assertEqual(invoke(*args, "--resume")[0], 2)
            self.assertEqual(len(srv.posts), 1)

    def test_explicit_json_schema_is_answer_free_and_binds_both_arms(self):
        for engine in ("ollama", "lm-studio"):
            with mock() as srv:
                args = self.args(srv, engine, engine)
                self.assertEqual(invoke(*args, "--json-schema", "--limit", 1)[0], 0)
                self.assertEqual(invoke(*args, "--resume")[0], 2)
                self.assertEqual(len(srv.posts), 1)
                self.assertEqual(invoke(*args, "--json-schema", "--resume")[0], 0)
                self.assertEqual(len(srv.posts), 6)
                for _, req, _ in srv.posts:
                    if engine == "ollama":
                        body = req["format"]
                    else:
                        fmt = req["response_format"]
                        self.assertEqual(fmt["type"], "json_schema")
                        self.assertIs(fmt["json_schema"]["strict"], True)
                        body = fmt["json_schema"]["schema"]
                    self.assertEqual(body, response_schema())
                    self.assertEqual(digest(encoded(body)), SCHEMA_PIN)
                    self.assertEqual(set(body["required"]), {"id", "status", "value", "unit", "citations"})
                    self.assertFalse(body["additionalProperties"])
                    self.assertNotIn("K-17", str(body))
                    self.assertNotIn("w-", str(body))
            dest = self.folder / engine
            self.assertEqual(invoke("verify-local", self.source, dest)[0], 0)
            meta = json.loads((dest / "run.json").read_bytes())
            self.assertEqual(meta["settings"]["response_schema_sha256"], SCHEMA_PIN)
            _, runs = trial.restore((dest / "result/test.json").read_bytes())
            self.assertTrue(all(x["output"] == RAW for run in runs for x in run["replies"]))

    def test_default_and_rejected_format_modes_never_fall_back_to_a_second_attempt(self):
        for engine in ("ollama", "lm-studio"):
            with mock() as srv:
                srv.fail = True
                self.assertEqual(invoke(*self.args(srv, engine, engine), "--json-schema")[0], 2)
                self.assertEqual(len(srv.posts), 1)
            with mock() as srv:
                self.assertEqual(invoke(*self.args(srv, engine, engine + "-raw"), "--limit", 1)[0], 0)
                sent = srv.posts[0][1]
                self.assertFalse({"format", "response_format"} & set(sent))
