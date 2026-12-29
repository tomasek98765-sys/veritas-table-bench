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

from veritas.protocol import encoded
from veritas.world import guided, trial
from veritas.world.local import Endpoint, LocalError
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

    def test_six_fresh_chats_with_alternating_order_and_exact_bytes(self):
        for engine in ("ollama", "lm-studio"):
            with mock() as srv, patch.dict(os.environ, {"HTTP_PROXY": "http://127.0.0.1:1"}):
                args = self.args(srv, engine, engine)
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
