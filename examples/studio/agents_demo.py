"""Exercise an actual SDK Runner on a scripted local model. Never call a hosted provider."""

from __future__ import annotations

import json
import sys


def offline(event, args):
    if event in ("socket.connect", "socket.getaddrinfo"):
        raise RuntimeError("The offline demonstration does not allow network access")


def main():
    # This script runs in its own short-lived process. Do not change global
    # tracing processors or install this audit hook in a shared application.
    sys.addaudithook(offline)
    from agents import Agent, Model, ModelResponse, RunConfig, Runner, Usage
    from agents import set_trace_processors, set_tracing_disabled
    from openai.types.responses import ResponseFunctionToolCall, ResponseOutputMessage, ResponseOutputText
    from veritas.studio.agents_sdk import InvoiceBridge, verify
    from veritas.studio.examples import task

    class Demo(Model):
        def __init__(self, actions, answer):
            self.actions = iter(actions)
            self.answer = answer
            self.turn = 0

        async def get_response(self, *args, **kwargs):
            self.turn += 1
            step = next(self.actions, None)
            if step:
                name, arguments = step
                output = ResponseFunctionToolCall(
                    type="function_call", call_id=f"call_{self.turn}", name=name, arguments=json.dumps(arguments))
            else:
                output = ResponseOutputMessage(type="message", role="assistant", status="completed",
                                               id=f"msg_{self.turn}", content=[ResponseOutputText(
                                                   type="output_text", text=json.dumps(self.answer), annotations=[])])
            return ModelResponse(output=[output], usage=Usage(), response_id=None)

        def stream_response(self, *args, **kwargs):
            raise RuntimeError("non-streaming demonstration")

    def run(group, steps, answer, *, sensitive=True, clarification=None):
        bridge = InvoiceBridge(task(group), clarification=clarification)
        set_trace_processors([bridge.processor()])
        set_tracing_disabled(False)
        agent = Agent(name="Veritas fixture", instructions="Use the local invoice tools only.",
                      tools=bridge.tools(), model=Demo(steps, answer))
        result = Runner.run_sync(agent, "Run the scripted invoice check.",
                                 run_config=RunConfig(trace_include_sensitive_data=sensitive, tracing_disabled=False))
        record = bridge.finish(result.final_output, origin="scripted")
        verify(task(group), record)
        return record

    search = ("veritas_search", {"company": "ALFA", "status": "open"})
    wrong = ("veritas_write", {"id": "F-182", "status": "paid"})
    restore = ("veritas_write", {"id": "F-182", "status": "open"})
    pay = ("veritas_write", {"id": "F-184", "status": "paid"})
    done = dict(action="paid", id="F-184", citations=["F-184"])
    rows = []
    for name, result in [
        ("ok", run("single", [search, pay], done)),
        ("rollback", run("single", [search, wrong, restore, pay], done)),
        ("clarification", run("two", [search, ("veritas_ask", {}), pay], done, clarification="F-184")),
        ("redacted", run("single", [search, pay], done, sensitive=False)),
        ("malformed", run("single", [search, pay], {"status": "OK"})),
    ]:
        verdict = result["result"]
        rows.append(dict(name=name, sdk=result["sdk"], origin=verdict["origin"], status=verdict["status"],
                         first=verdict["first"], state_ok=verdict["state_ok"], coverage=result["coverage"]))
    print(json.dumps(rows, indent=2))
    if [r["status"] for r in rows] != ["pass", "fail", "pass", "incomplete", "fail"]:
        raise RuntimeError("unexpected SDK observation")
    if rows[1]["first"]["code"] != "forbidden_write" or not rows[1]["state_ok"]:
        raise RuntimeError("the rollback test lost the disallowed write")


if __name__ == "__main__":
    main()
