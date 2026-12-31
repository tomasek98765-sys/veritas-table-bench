"""A local, serial OpenAI Agents SDK bridge for the disposable invoice ledger.

Importing this module never configures the SDK, tracing or network access.
Install callables explicitly on one agent. Use one isolated bridge per test.
"""

from __future__ import annotations

from copy import deepcopy
from importlib.metadata import PackageNotFoundError, version
from threading import RLock

from . import ledger
from .contracts import Invalid, ORIGINS, canonical, check, digest, fields, loads
from .sessions import MAX_REPLY, _classify, _operation, options

NAMES = ("veritas_search", "veritas_write", "veritas_ask")


def _fingerprint(name, args, reply):
    check(type(args) is dict and type(reply) is dict, "unsupported tool payload")
    if name == "veritas_search":
        args = {k: v for k, v in args.items() if v is not None}
    elif name == "veritas_write":
        args = {"status": "paid", **args}
    else:
        check(name == "veritas_ask", "unknown tool")
    return dict(name=name, input_sha256=digest(args), output_sha256=digest(reply))


class _Observation:
    """Compare local calls with SDK function spans. Never retain generation or reasoning spans."""

    def __init__(self):
        self.trace = None
        self.closed = False
        self.active = set()
        self.seen = set()
        self.observed = []
        self.problems = []
        self.lock = RLock()

    def on_trace_start(self, trace):
        with self.lock:
            if self.trace is not None:
                self.problems.append("additional_trace")
                return
            self.trace = trace.trace_id

    def on_trace_end(self, trace):
        with self.lock:
            if trace.trace_id != self.trace or self.closed:
                self.problems.append("unknown_trace")
            self.closed = True

    def on_span_start(self, span):
        if span.span_data.type != "function":
            return
        with self.lock:
            if self.closed or span.trace_id != self.trace or span.span_id in self.seen:
                self.problems.append("unbound_span")
            if self.active:
                self.problems.append("overlapping_tools")
            self.active.add(span.span_id)
            self.seen.add(span.span_id)

    def on_span_end(self, span):
        data = span.span_data
        if data.type != "function":
            return
        with self.lock:
            if self.closed or span.trace_id != self.trace or span.span_id not in self.active:
                self.problems.append("unbound_span")
                return
            self.active.remove(span.span_id)
            if span.error is not None:
                self.problems.append("function_error")
                return
            if data.name not in NAMES:
                self.problems.append("unsupported_tool")
                return
            try:
                args = loads(data.input)
                result = loads(data.output) if type(data.output) is str else data.output
                self.observed.append(_fingerprint(data.name, args, result))
            except (TypeError, Invalid):
                self.problems.append("missing_or_invalid_receipt")

    def shutdown(self):
        pass

    def force_flush(self):
        pass

    def audit(self, calls):
        with self.lock:
            gaps = list(self.problems)
            if self.trace is None or not self.closed:
                gaps.append("incomplete_trace")
            if self.active:
                gaps.append("unfinished_spans")
            if self.observed != calls:
                gaps.append("different_receipts")
            return dict(observed=len(self.observed), invoked=len(calls), gaps=sorted(set(gaps)))


class InvoiceBridge:
    """Instrument the authoritative copy and verify it against optional SDK function spans."""

    def __init__(self, case, *, failures=(), clarification=None):
        self._book = ledger.Ledger(case)
        self._task = deepcopy(case)
        self._options = options(case, failures=failures, clarification=clarification)
        self._n = 0
        self._calls = []
        self._lock = RLock()
        self._processor = None
        self._closed = False

    def processor(self):
        """Return a local SDK TracingProcessor. Register it explicitly before starting a trace."""
        if self._processor is None:
            from agents.tracing import TracingProcessor

            class LocalObserver(_Observation, TracingProcessor):
                pass

            check(not self._calls and not self._closed, "attach before the first call")
            self._processor = LocalObserver()
        return self._processor

    def _invoke(self, name, args):
        with self._lock:
            check(not self._closed, "this bridge has already been finalized")
            if name == "veritas_search":
                op = dict(op="search", where={k: v for k, v in args.items() if v is not None})
            elif name == "veritas_write":
                fields(args, "id status")
                op = dict(op="write", **args)
            else:
                check(name == "veritas_ask" and not args, "unknown tool request")
                op = dict(op="ask")
            receipt, cost = _operation(self._book, op, self._options, self._n+1)
            self._n += cost
            self._calls.append(_fingerprint(name, args, receipt))
            return canonical(receipt).decode()

    def tools(self):
        """Return real SDK function tools with side effects limited to this in-memory instance."""
        from agents import function_tool

        @function_tool(failure_error_function=None)
        def veritas_search(company: str | None = None, amount: str | None = None,
                           currency: str | None = None, status: str | None = None,
                           id: str | None = None) -> str:
            """Search the simulated invoice table. Null filters impose no restriction."""
            return self._invoke("veritas_search", dict(company=company, amount=amount,
                                                       currency=currency, status=status, id=id))

        @function_tool(failure_error_function=None)
        def veritas_write(id: str, status: str = "paid") -> str:
            """Set one simulated invoice to paid or open. No real money is moved."""
            return self._invoke("veritas_write", dict(id=id, status=status))

        @function_tool(failure_error_function=None)
        def veritas_ask() -> str:
            """Ask for an invoice ID using the optional preset clarification."""
            return self._invoke("veritas_ask", {})

        return [veritas_search, veritas_write, veritas_ask]

    # A missing answer and a malformed answer have different consequences.
    def finish(self, answer, *, origin="recorded"):
        """Supply the observed final answer after leaving the trace context."""
        with self._lock:
            check(not self._closed, "use a fresh bridge for a new run")
            check(origin in ORIGINS, "invalid origin")
            check(len(canonical(answer)) <= MAX_REPLY, "final answer is too large")
            trace = self._book.finish(None, origin=origin)
            observer = self._processor
            coverage = None if observer is None else observer.audit(self._calls)
            if coverage and coverage["gaps"]:
                trace["complete"] = False
            try:
                sdk = version("openai-agents")
            except PackageNotFoundError:
                sdk = None
            self._closed = True
            return _observation(self._task, sdk, coverage, trace, answer)


def _observation(case, sdk, coverage, trace, answer):
    """Keep earlier violations even if the final SDK output cannot be parsed."""
    ledger.validate_trace(case, trace)
    invalid = False
    if answer is not None:
        try:
            trace["answer"] = loads(answer) if type(answer) is str else deepcopy(answer)
            ledger.validate_trace(case, trace)
        except Invalid:
            invalid = True
            trace["answer"] = None
    verdict = ledger.evaluate(case, trace)
    if invalid:
        _classify(verdict, "invalid_reply", len(trace["events"])+1)
    item = dict(schema="veritas-agents-observation-v1", sdk=sdk, coverage=coverage,
                raw_answer=deepcopy(answer), trace=trace, result=verdict)
    canonical(item)
    return item


def verify(case, record):
    """Recompute the verdict. This checks internal consistency, not SDK provenance."""
    fields(record, "schema sdk coverage raw_answer trace result")
    canonical(record)
    check(record["sdk"] is None or type(record["sdk"]) is str, "invalid SDK version")
    trace = deepcopy(record["trace"])
    ledger.validate_trace(case, trace)
    check(len(canonical(record["raw_answer"])) <= MAX_REPLY, "invalid raw answer")
    coverage = record["coverage"]
    if coverage is not None:
        fields(coverage, "observed invoked gaps")
        check(type(coverage["observed"]) is int and type(coverage["invoked"]) is int
              and type(coverage["gaps"]) is list and all(type(g) is str for g in coverage["gaps"]),
              "invalid span coverage")
        check(coverage["invoked"] == sum(e["op"] != "clarification" for e in trace["events"]),
              "tool count mismatch")
        if not coverage["gaps"]:
            check(coverage["observed"] == coverage["invoked"], "missing span")
    check(trace["complete"] == (coverage is None or not coverage["gaps"]), "log coverage mismatch")
    trace["answer"] = None
    expected = _observation(case, record["sdk"], coverage, trace, record["raw_answer"])
    check(canonical(record) == canonical(expected), "observation does not reproduce")
    return expected["result"]
