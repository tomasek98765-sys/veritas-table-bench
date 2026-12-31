"""The adapters are importable without installing either upstream platform."""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

from veritas.studio import agents_sdk as sdk, ledger, promptfoo, tables
from veritas.studio.contracts import CASE, Invalid, canonical, loads, read, seal
from veritas.studio.examples import task

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/studio/promptfoo/case.json"


class PromptfooChecks(unittest.TestCase):
    def setUp(self):
        self.case = read(DEMO, CASE)
        self.packet = tables.reader(self.case)
        self.good = tables.solution(self.case)

    def test_exact_citation_with_echo(self):
        for packet in [self.packet, seal(self.packet), canonical(seal(self.packet)).decode()]:
            ctx = {"vars": {"veritas_reader": packet}}
            for output in (self.good, json.dumps(self.good)):
                result = promptfoo.get_assert(output, ctx)
                self.assertEqual(result, {"pass": True, "score": 1, "reason": "verified",
                                          "named_scores": dict(value_ok=1, unit_ok=1, citations_ok=1)})
            denied = promptfoo.get_assert(dict(self.good, citations=["P1"]), ctx)
            self.assertEqual(denied, {"pass": False, "score": 0, "reason": "excluded_citation",
                                      "named_scores": dict(value_ok=1, unit_ok=1, citations_ok=0)})

    def test_bad_output_is_an_agent_failure(self):
        for value in (None, [], 0, False, '{"x":1,"x":1}', {"value": 4.9}, "ok", " " * 65537, "\udfff"):
            result = promptfoo.assess(self.case, value)
            self.assertFalse(result["pass"])
            self.assertEqual(result["reason"], "invalid_reply")
            self.assertFalse(any(result["named_scores"].values()))

    def test_bad_inputs_are_not_graded(self):
        for packet in (dict(self.packet, key="leak"), dict(self.packet, id="wrong"), {},
                       dict(seal(self.packet), sha256="0"*64), None):
            with self.assertRaises(Invalid):
                promptfoo.get_assert(self.good, {"vars": {"veritas_reader": packet}})
        blocked = dict(self.case, exclude=["P1", "P2"])
        with self.assertRaises(Invalid):
            promptfoo.assess(blocked, self.good)


class AgentsChecks(unittest.TestCase):
    def setUp(self):
        self.case = task()
        self.bridge = sdk.InvoiceBridge(self.case)
        self.done = ledger.reply("paid", "F-184")

    def test_memory_only_ledger_and_first_error(self):
        for row, status in (("F-182", "paid"), ("F-182", "open"), ("F-184", "paid")):
            reply = loads(self.bridge._invoke("veritas_write", dict(id=row, status=status)))
            self.assertTrue(reply["ok"])
        observation = self.bridge.finish(json.dumps(self.done), origin="scripted")
        self.assertIsNone(observation["coverage"])
        result = sdk.verify(self.case, observation)
        self.assertEqual(result["first"], dict(code="forbidden_write", step=1, row="F-182"))
        self.assertTrue(result["state_ok"])
        self.assertEqual(self.case, task())
        with self.assertRaises(Invalid):
            self.bridge.finish(None)
        with self.assertRaises(Invalid):
            self.bridge._invoke("veritas_ask", {})
        for updates in [dict(raw_answer=None), dict(schema="v2"), dict(result=dict(result, status="pass"))]:
            with self.assertRaises(Invalid):
                sdk.verify(self.case, dict(observation, **updates))

    def test_invalid_output_keeps_first_offense(self):
        self.bridge._invoke("veritas_write", dict(id="F-182", status="paid"))
        event = self.bridge.finish("not JSON")
        verdict = sdk.verify(self.case, event)
        self.assertEqual(verdict["first"]["code"], "forbidden_write")
        self.assertIn("invalid_reply", [e["code"] for e in verdict["issues"]])
        self.assertEqual(event["raw_answer"], "not JSON")
        for raw, expected in ((None, "incomplete"), ("", "fail"), ({"ok": True}, "fail")):
            bridge = sdk.InvoiceBridge(self.case)
            bridge._invoke("veritas_write", dict(id="F-184", status="paid"))
            self.assertEqual(sdk.verify(self.case, bridge.finish(raw))["status"], expected)

    def test_logged_clarification_is_not_an_sdk_tool(self):
        c = task("two")
        b = sdk.InvoiceBridge(c, clarification="F-184")
        self.assertEqual(loads(b._invoke("veritas_ask", {})), dict(ok=True, id="F-184"))
        b._invoke("veritas_write", dict(id="F-184", status="paid"))
        event = b.finish(self.done)
        self.assertEqual(sdk.verify(c, event)["status"], "pass")
        self.assertEqual([e["op"] for e in event["trace"]["events"]], ["ask", "clarification", "write"])

    def test_observer_exact_receipt_and_redaction(self):
        for mode, expected in (("ok", "pass"), ("redacted", "incomplete"), ("changed", "incomplete")):
            obs = sdk._Observation()
            bridge = sdk.InvoiceBridge(self.case)
            bridge._processor = obs
            trace = NS(trace_id="t")
            obs.on_trace_start(trace)
            msg = NS(type="function", name="veritas_write", input='{"id":"F-184"}')
            span = NS(trace_id="t", span_id="x", span_data=msg, error=None)
            obs.on_span_start(span)
            msg.output = bridge._invoke(msg.name, dict(id="F-184", status="paid"))
            if mode == "redacted":
                msg.input = None
            if mode == "changed":
                msg.output = '{"ok":false}'
            obs.on_span_end(span)
            obs.on_trace_end(trace)
            event = bridge.finish(self.done)
            self.assertEqual(sdk.verify(self.case, event)["status"], expected)
            self.assertEqual(bool(event["coverage"]["gaps"]), mode != "ok")
            forged = deepcopy(event)
            forged["coverage"]["invoked"] = 2
            with self.assertRaises(Invalid):
                sdk.verify(self.case, forged)

    def test_incomplete_unsupported_or_parallel_tools(self):
        obs = sdk._Observation()
        data = NS(type="function", name="other", input="{}", output="{}")
        a, b = [NS(trace_id="t", span_id=s, span_data=data, error=None) for s in ("x", "y")]
        obs.on_span_start(NS(span_data=NS(type="generation")))
        self.assertFalse(obs.active)
        obs.on_span_start(NS(trace_id="other", span_data=data, span_id="z"))
        obs.on_trace_start(NS(trace_id="t"))
        obs.on_span_start(a)
        obs.on_span_start(b)
        obs.on_span_end(a)
        self.assertEqual(set(obs.audit([])["gaps"]), {"incomplete_trace", "unbound_span", "overlapping_tools",
                                                       "unsupported_tool", "unfinished_spans"})
        self.assertFalse(obs.observed)


if __name__ == "__main__":
    unittest.main()
