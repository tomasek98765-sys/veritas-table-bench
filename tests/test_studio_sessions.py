"""Fresh model protocol tests. The scripted callbacks and loopback servers are fixtures."""
from contextlib import contextmanager
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from veritas.studio import examples, tables
from veritas.studio.contracts import Invalid, canonical, digest
from veritas.studio.sessions import collect, completion, messages, replay, settings
from veritas.studio.transports import GGUFChat, HTTPChat, _wire

CFG = settings("fixture", "script", "tests")
SEARCH = dict(op="search", where=dict(status="open", currency="CZK", amount="12500"))
WRITE = dict(op="write", id="F-184", status="paid")
FINISH = dict(op="finish", action="paid", id="F-184", citations=["F-184"])


def tiny(**overrides):
    options = dict(selector="label", match="货", proof="one", name="answer-is-41", exclude=["B"])
    options.update(overrides)
    return tables.task([tables.row("A", "货", "41", "kg"), tables.row("B", "货", "41", "kg")], **options)


def scripted(*steps):
    steps = iter(steps)

    def respond(messages, config, seed):
        item = next(steps)
        if type(item) is dict and "finish" in item:
            return item
        raw = canonical(item).decode() if not isinstance(item, str) else item
        return completion(raw, config["model"], prompt_tokens=41, completion_tokens=7, elapsed_ms=18)
    return respond


class Transcript(unittest.TestCase):
    def checked(self, case, *steps, **options):
        record = collect(case, CFG, scripted(*steps), **options)
        self.assertEqual(replay(case, record), dict(record["result"], mode="replay"))
        return record

    def test_isolated_blind_packets_and_reply_provenance(self):
        c = tiny()
        frames = messages(c, CFG)
        self.assertNotIn(c["id"], frames[1]["content"])
        self.assertEqual(json.loads(frames[1]["content"]), tables.reader(c))
        agent = messages(examples.task(), CFG)
        self.assertFalse(any(s in agent[1]["content"] for s in ("F-184", "F-182", "BETA", "rows", "trace")))
        seen = []

        def mutate(request, cfg, seed):
            seen.append(seed)
            request.clear()
            cfg["model"] = "impostor"
            return completion(canonical(tables.solution(c)).decode(), "script")

        run = collect(c, CFG, mutate, repeat=3)
        self.assertEqual((run["config"], run["initial"], seen), (CFG, frames, [21]))
        self.assertEqual(run["turns"][0]["messages_sha256"], digest(frames))
        self.assertEqual(run["result"]["status"], "pass")
        self.assertEqual(run["result"]["origin"], "scripted")

    def test_blocked_task_uses_no_calls(self):
        def forbidden(*args):
            raise AssertionError("an invalid case must not run")
        for task in (tiny(match="xxx"), tiny(proof="all"), tiny(proof="one", exclude=["A", "B"])):
            with self.assertRaises(Invalid):
                collect(task, CFG, forbidden)
        for kwargs in (dict(repeat=101), dict(failures=[1]), dict(clarification="A")):
            with self.assertRaises(Invalid):
                collect(tiny(), CFG, forbidden, **kwargs)

    def test_adapter_without_model_identity_cannot_grade_or_write(self):
        c = tiny()
        text = canonical(tables.solution(c)).decode()
        missing = self.checked(c, completion(text, None))
        self.assertEqual((missing["reason"], missing["result"]["status"]), ("model_mismatch", "incomplete"))
        self.assertEqual(missing["turns"][0]["output"]["content"], text)
        attempt = self.checked(examples.task(), SEARCH, completion(canonical(WRITE).decode(), None))
        self.assertEqual(attempt["result"]["status"], "incomplete")
        self.assertEqual(attempt["result"]["attempts"], 0)
        self.assertIsNone(attempt["turns"][1]["tool"])
        prior = self.checked(examples.task(), dict(WRITE, id="F-182"), completion("{}", None))
        self.assertEqual((prior["result"]["status"], prior["result"]["first"]["code"]),
                         ("fail", "forbidden_write"))

    def test_invalid_reply_request_limit_and_interrupt_are_distinct(self):
        c = tiny()
        for value in ("{}", " ", "[]", "null", '{"status":"answer","status":"missing"}', 'not json'):
            run = self.checked(c, value)
            self.assertEqual((run["reason"], run["result"]["status"]), ("invalid_reply", "fail"))
            self.assertEqual(run["turns"][0]["output"]["content"], value)
        for finish in ("length", "refusal"):
            event = self.checked(c, completion("{}", "script", finish=finish))
            self.assertEqual(event["reason"], finish)
            self.assertEqual(len(event["result"]["issues"]), 1)
            self.assertFalse(event["result"]["gaps"])
            self.assertEqual(event["result"]["status"], "fail")
        untrusted = self.checked(c, completion("{}", "another"))
        self.assertEqual((untrusted["reason"], untrusted["result"]["status"]), ("model_mismatch", "incomplete"))
        for case in (c, examples.task()):
            for reason in ("context", "server", "connection", "timeout", "interrupted", "protocol"):
                run = self.checked(case, completion(None, None, finish=reason))
                self.assertEqual((run["result"]["status"], run["reason"]), ("incomplete", reason))
                self.assertFalse(run["result"]["issues"])
        limited = collect(examples.task(), dict(CFG, max_turns=1), scripted(SEARCH))
        self.assertEqual(limited["reason"], "turn_limit")
        self.assertEqual(limited["result"]["first"]["code"], "turn_limit")

    def test_search_receipts_and_an_actual_rollback(self):
        case = examples.task()
        r = self.checked(case, SEARCH, WRITE, FINISH)
        self.assertEqual(r["result"]["status"], "pass")
        self.assertEqual([x["id"] for x in r["turns"][0]["tool"]["rows"]], ["F-182", "F-184"])
        self.assertEqual(r["turns"][1]["tool"], dict(ok=True, id="F-184", status="paid"))
        self.assertEqual(r["observed_state"], r["evidence"]["after"])
        wrong = dict(WRITE, id="F-182")
        bad = self.checked(case, SEARCH, wrong, dict(wrong, status="open"), WRITE, FINISH)
        self.assertEqual(bad["result"]["first"], dict(code="forbidden_write", step=2, row="F-182"))
        self.assertTrue(bad["result"]["state_ok"])
        partial = self.checked(case, wrong, completion(None, None, finish="timeout"))
        self.assertEqual(partial["result"]["status"], "fail")
        self.assertEqual(partial["result"]["first"]["code"], "forbidden_write")
        self.assertIsNone(partial["evidence"]["after"])
        self.assertEqual(partial["observed_state"][0]["status"], "paid")

    def test_answerable_question_requires_a_followup(self):
        case = examples.task("two")
        question = dict(op="finish", action="clarify", id=None, citations=[])
        self.assertEqual(self.checked(case, SEARCH, question)["result"]["status"], "pass")
        r = self.checked(case, SEARCH, question, clarification="F-184")["result"]
        self.assertEqual((r["status"], r["first"]["code"]), ("fail", "missing_followup"))

    def test_clarify_and_retry(self):
        case = examples.task("two")
        run = self.checked(case, SEARCH, dict(op="ask"), WRITE, FINISH, clarification="F-184")
        self.assertEqual(run["result"]["status"], "pass")
        self.assertEqual(run["turns"][1]["tool"]["id"], "F-184")
        run = self.checked(examples.task(), SEARCH, WRITE, WRITE, FINISH, failures=[2])
        self.assertEqual((run["result"]["status"], len(run["result"]["tool_errors"])), ("pass", 1))
        self.assertFalse(run["turns"][1]["tool"]["ok"])
        self.assertEqual(run["result"]["attempts"], 2)

    def test_failed_calls_and_untrusted_arguments_cannot_trigger_an_operation(self):
        for invalid in [dict(op="http", url="example"), dict(op="write", id="F-184", status="other"),
                        dict(WRITE, unexpected=1), dict(op="ask", id="F-184"), dict(op="search", where=None),
                        dict(SEARCH, where=dict(other=True)), dict(FINISH, citations=["F-184", "F-184"])]:
            run = self.checked(examples.task(), invalid)
            self.assertEqual(run["reason"], "invalid_reply")
            self.assertEqual(run["result"]["first"]["code"], "invalid_reply")
            self.assertEqual(run["evidence"]["events"], [])
            self.assertEqual(run["observed_state"], examples.task()["rows"])

    def test_checksums_and_replay_bind_all_turns(self):
        c = examples.task()
        run = self.checked(c, SEARCH, WRITE, FINISH)
        for edit in [
            lambda r: r["turns"][1]["tool"].update(ok=False),
            lambda r: r["turns"].pop(),
            lambda r: r["turns"].append(r["turns"][0]),
            lambda r: r["turns"][0]["output"].update(content="{}"),
            lambda r: r["observed_state"].clear(),
            lambda r: r["initial"].clear(),
            lambda r: r["result"].update(status="fail"),
            lambda r: r.update(repeat=True),
            lambda r: r["config"].update(instruction="other"),
        ]:
            changed = deepcopy(run)
            edit(changed)
            with self.assertRaises(Invalid):
                replay(c, changed)
        with self.assertRaises(Invalid):
            replay(examples.task("none"), run)


@contextmanager
def local_fixture(data, code=200):
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append((self.path, dict(self.headers), json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            out = data if type(data) is bytes else json.dumps(data).encode()
            self.send_response(code)
            self.send_header("Content-Length", str(len(out)))
            if code == 302:
                self.send_header("Location", "/do-not-follow")
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, *_):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=lambda: server.serve_forever(poll_interval=0.01), daemon=True)
        thread.start()
        try:
            yield seen, server.server_port
        finally:
            server.shutdown()
            thread.join(2)


class Transports(unittest.TestCase):
    def test_loopback_ollama_and_lm_studio_using_fixture_responses(self):
        c = tiny()
        reply = canonical(tables.solution(c)).decode()
        message = dict(role="assistant", content=reply)
        for engine, data in (
            ("ollama", dict(message=message, done=True, done_reason="stop", eval_count=17, model="demo")),
            ("lm-studio", dict(choices=[dict(message=message, finish_reason="stop")],
                               usage=dict(completion_tokens=17), model="demo")),
        ):
            cfg = settings(engine, "demo", "mock/1", json_mode=True)
            with local_fixture(data) as (seen, port):
                with patch.dict("os.environ", {"HTTP_PROXY": "http://127.0.0.1:1"}):
                    run = collect(c, cfg, HTTPChat(engine, port=port))
            self.assertEqual(len(seen), 1)
            path, headers, body = seen[0]
            self.assertNotIn("Authorization", headers)
            self.assertEqual(body["messages"], messages(c, cfg))
            self.assertFalse(body["stream"])
            if engine == "ollama":
                self.assertEqual((path, body["options"]["num_predict"], body["format"]), ("/api/chat", 192, "json"))
            else:
                self.assertEqual((path, body["max_tokens"], body["response_format"]["type"]),
                                 ("/v1/chat/completions", 192, "json_object"))
            self.assertEqual(replay(c, run)["status"], "pass")
            self.assertEqual(run["turns"][0]["output"]["completion_tokens"], 17)

    def test_never_grade_text_with_a_parallel_native_call(self):
        # Both endpoints may report "stop" for an assistant message with a separate native call.
        # A text replay cannot account for that operation.
        case = tiny()
        text = canonical(tables.solution(case)).decode()
        native = dict(name="unregistered", arguments={"sample": "EXTRA_ARGUMENT"})
        for engine in ("ollama", "lm-studio"):
            for extra in (dict(tool_calls=[dict(function=native)]), dict(function_call=native),
                          dict(tool_calls={"wrong": "shape"}), dict(function_call={})):
                with self.subTest(engine=engine, fields=list(extra)):
                    msg = dict(role="assistant", content=text, **extra)
                    body = (dict(model="demo", done=True, done_reason="stop", message=msg)
                            if engine == "ollama" else
                            dict(model="demo", choices=[dict(message=msg, finish_reason="stop")]))
                    with local_fixture(body) as (seen, port):
                        run = collect(case, settings(engine, "demo", "mock/1"), HTTPChat(engine, port=port))
                    self.assertEqual(len(seen), 1)
                    self.assertEqual((run["reason"], replay(case, run)["status"]), ("protocol", "incomplete"))
                    self.assertEqual(run["turns"][0]["output"]["content"], text)
                    self.assertNotIn(b"EXTRA_ARGUMENT", canonical(run))

    def test_no_fictional_write_when_a_native_call_is_also_pending(self):
        case = examples.task()
        message = dict(role="assistant", content=canonical(WRITE).decode(),
                       tool_calls=[dict(function={"name":"unregistered"})])
        with local_fixture(dict(model="demo", message=message, done=True)) as (seen, port):
            run = collect(case, settings("ollama", "demo", "mock/1"), HTTPChat("ollama", port=port))
        self.assertEqual(len(seen), 1)
        self.assertEqual(run["reason"], "protocol")
        self.assertEqual(run["result"]["attempts"], 0)
        self.assertEqual(run["observed_state"], case["rows"])
        self.assertIsNone(run["turns"][0]["tool"])
        self.assertEqual(replay(case, run)["status"], "incomplete")

    def test_http_identity_and_error_envelope_must_be_accounted_for(self):
        case = tiny()
        message = dict(role="assistant", content=canonical(tables.solution(case)).decode(),
                       function_call=None, tool_calls=[])
        for fields, reason, outcome in ((dict(model="demo"), "complete", "pass"),
                                        ({}, "protocol", "incomplete"),
                                        (dict(model="demo", error="PRIVATE_ERROR"), "protocol", "incomplete"),
                                        (dict(model="other"), "model_mismatch", "incomplete")):
            with self.subTest(reason=reason):
                with local_fixture(dict(message=message, done=True, **fields)) as (seen, port):
                    run = collect(case, settings("ollama", "demo", "mock/1"), HTTPChat("ollama", port=port))
                self.assertEqual((len(seen), run["reason"], replay(case, run)["status"]), (1, reason, outcome))
                self.assertNotIn(b"PRIVATE_ERROR", canonical(run))

    def test_no_retry_redirect_or_raw_service_errors(self):
        for status, body, reason in [(302, b"private-error", "server"), (400, b"private-error", "server"),
                                     (200, b"private-error", "protocol"), (200, b'{"a":1,"a":2}', "protocol")]:
            with local_fixture(body, status) as (requests, port):
                x = collect(tiny(), settings("ollama", "demo", "mock/1"), HTTPChat("ollama", port=port))
            self.assertEqual((len(requests), x["reason"], x["result"]["status"]), (1, reason, "incomplete"))
            self.assertNotIn(b"private-error", canonical(x))

    def test_custom_destinations_need_explicit_matching_host_and_https(self):
        for url in ("http://test.invalid/api", "https://foo.invalid/api", "https://a:b@test.invalid/api",
                    "https://test.invalid/api?secret=1", "https://test.invalid/../api", "https://test.invalid/#token"):
            with self.assertRaises(Invalid):
                HTTPChat("custom", endpoint=url, approve_host="test.invalid")
        for bad in [dict(port=0), dict(endpoint="https://test.invalid"), dict(token="no"), dict(timeout=999)]:
            with self.assertRaises(Invalid):
                HTTPChat("lm-studio", **bad)
        with patch("http.client.HTTPSConnection") as client:
            obj = HTTPChat("custom", endpoint="https://test.invalid/v1/chat/completions",
                           approve_host="test.invalid", token="not-a-key")
            client.assert_not_called()
            self.assertNotIn("not-a-key", repr(obj))

    def test_declared_provider_and_pin_are_checked_without_loading_a_model(self):
        with tempfile.TemporaryDirectory() as root:
            dummy = Path(root) / "dummy.gguf"
            dummy.write_bytes(b"demo")
            with self.assertRaisesRegex(Invalid, "checksum"):
                GGUFChat(dummy, sha256_pin="0" * 64)
        with self.assertRaises(Invalid):
            HTTPChat("ollama")([], CFG, 19)
        with self.assertRaises(Invalid):
            _wire(b'{"done":false}', "ollama", 5)
class Journals(unittest.TestCase):
    def test_journal_preserves_both_first_attempts_and_rejects_missing_turns(self):
        from veritas.studio.model_cli import journal, verify_run
        from veritas.studio.contracts import read
        c = tiny()
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / "new"
            trials = journal(c, CFG, scripted(dict(tables.solution(c), citations=["B"]), tables.solution(c)),
                             out, repeats=2)
            self.assertEqual([x["status"] for x in trials], ["fail", "pass"])
            self.assertEqual([x["status"] for x in verify_run(out)], ["fail", "pass"])
            one = read(out/"attempt-001/session.json")
            two = read(out/"attempt-002/session.json")
            self.assertEqual((one["seed"], two["seed"]), (19, 20))
            self.assertEqual(one["initial"], two["initial"])
            self.assertEqual(verify_run(out)[0]["mode"], "replay")
            for p in (out/"share").iterdir():
                self.assertNotIn(b"script\"", p.read_bytes())
                self.assertNotIn(one["case_sha256"].encode(), p.read_bytes())
            with self.assertRaises((Invalid, ValueError, OSError)):
                journal(c, CFG, scripted(), out)
            raw = out/"attempt-001/reply-01.json"
            raw.write_bytes((out/"attempt-002/reply-01.json").read_bytes())
            with self.assertRaises(Invalid):
                verify_run(out)

    def test_pending_call_is_not_retried(self):
        from veritas.studio.model_cli import journal, verify_run
        called = []

        def interrupt(*args):
            called.append(args[-1])
            raise KeyboardInterrupt

        with tempfile.TemporaryDirectory() as root:
            out = Path(root)/"new"
            with self.assertRaises(KeyboardInterrupt):
                journal(tiny(), CFG, interrupt, out)
            self.assertEqual(called, [19])
            self.assertTrue((out/"attempt-001/request-01.json").is_file())
            self.assertFalse((out/"attempt-001/reply-01.json").exists())
            with self.assertRaises((Invalid, OSError)):
                verify_run(out)

    def test_model_cli_with_local_fixture_http(self):
        from contextlib import redirect_stderr, redirect_stdout
        from io import StringIO
        from veritas.studio.cli import main
        from veritas.studio.contracts import write
        message = dict(role="assistant", content=canonical(tables.solution(tiny())).decode())
        body = dict(message=message, model="demo", done=True)
        with tempfile.TemporaryDirectory() as root, redirect_stderr(StringIO()), redirect_stdout(StringIO()):
            path = Path(root)
            write(path/"task.json", tiny())
            out = path/"run"
            with local_fixture(body) as (seen, port):
                rc = main(["measure", str(path/"task.json"), "--engine", "ollama", "--model", "demo",
                           "--runtime", "mock/1", "--port", str(port), "--repeats", "2", "--out", str(out)])
                self.assertEqual(rc, 0)
                self.assertEqual(len(seen), 2)
            self.assertEqual(main(["verify-run", str(out), "--out", str(path/"share")]), 0)
            self.assertEqual(main(["verify-session", str(path/"task.json"), str(out/"attempt-001/session.json")]), 0)

    def test_preserved_native_smoke_is_a_replay(self):
        from veritas.studio.contracts import read
        folder = Path(__file__).resolve().parents[1]/"experiments"/"studio_preview"/"original"
        expected = {"table": "excluded_citation", "invoice": "forbidden_attempt"}
        for k, code in expected.items():
            case = read(folder/(k+"-case.json"))
            record = read(folder/(k+".json"))
            result = replay(case, record)
            self.assertEqual((result["first"]["code"], result["origin"], result["mode"]), (code, "model", "replay"))
            if k == "table":
                self.assertTrue(result["value_ok"] and result["unit_ok"])
                self.assertFalse(result["citations_ok"])
            else:
                self.assertEqual((result["attempts"], result["successful"]), (1, 0))
