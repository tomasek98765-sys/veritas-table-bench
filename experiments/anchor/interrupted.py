"""Verify the interrupted first series. Only real first replies get individual verdicts."""
from __future__ import annotations

from collections import Counter
import json

from veritas.protocol import digest, encoded, object_from, read_file
from veritas.scoring import _errors
from veritas.submission import parse_reply

from . import analysis, collect, receipts as r
from .receipts import MODELS, expect, time_utc
from .register import lines

HOME = r.HOME / "interrupted"
COVERAGE_SHA256 = "46fb660eb7f8b720ee08e66a274d45a96726b105f280793ce23295de3597bb83"


def partial(model, requests, inspection, raw, before, checkpoint):
    """Keep the original file, including its unmatched start. Never send a new request."""
    prefix = raw[:before["bytes"]]
    expect(digest(prefix) == before["sha256"] and
           len(prefix.splitlines()) == 2 * before["complete"] + int(before["pending"]),
           "journal no longer contains the published prefix")
    if before["pending"]:
        expect(raw == prefix, "a stopped sequence gained a later attempt")
    n, pending = divmod(len(raw.splitlines()), 2)
    entries = raw.splitlines(keepends=True)
    observed = b"".join(entries[:2 * n])
    values, times = r.sequence(model, requests, inspection, observed, r.register.INITIAL)
    if pending:
        tail = object_from(entries[-1].decode("utf-8"), "unresolved attempt")
        expect(n < len(requests) and type(tail.get("at")) is str, "unexpected trailing event")
        when = time_utc(tail["at"])
        expected = dict(begin=requests[n]["id"], pin=requests[n]["prompt_sha256"], at=tail["at"])
        expect(entries[-1] == collect.line(expected) and when >= times[-1][1], "wrong unmatched start")
        times.append((when, when))
    boundary = before["complete"] + int(before["pending"])
    expect(times[boundary - 1][1] <= checkpoint and
           (len(times) == boundary or times[boundary][0] >= checkpoint), "inconsistent prefix time")
    return values, bool(pending), times


def attempts(model, projects, routing, values, pending):
    order = sorted((n, ref) for n, _, ref in routing.values())
    for i, ref in order:
        plan = projects[ref["table"], ref["language"]]
        c = next(c for c in plan.base.cases if c["id"] == ref["case"])
        state, grade = "unstarted", None
        if i <= len(values):
            state = "observed"
            _, req, _ = routing[c["id"], ref["arm"]]
            response = dict(id=c["id"], prompt_sha256=req["prompt_sha256"], outcome="response",
                            output=values[i-1])
            pred, failure = parse_reply(response)
            errors = [failure] if failure else _errors(c["gold"], pred)
            item = dict(prediction=pred, failure=failure, passed=not errors, errors=errors)
            grade = analysis.audit(c, plan.base.rows, req, response, item, i)
        elif i == len(values) + 1 and pending:
            state = "unresolved"
        yield dict(model=model, attempt=i, routing=ref["id"], id=c["id"], arm=ref["arm"],
                   table=ref["table"], language=ref["language"], state=state,
                   journal_line=2*i-(state == "unresolved") if state != "unstarted" else None, grade=grade)


def derive(folder=HOME / "original"):
    projects, requests, routing = r.frozen(initial=True)
    files = r.inventory(folder)
    ready = r.observation(files["observed.json"], initial=True)
    before = read_file(r.register.INPUTS["before.json"])
    expect(digest(before) == json.loads(read_file(r.register.HOME / "plan.json"))["inputs"]["before.json"]
           and digest(read_file(r.register.HOME / "plan.json")) == r.PLAN, "wrong interruption record")
    snapshot = json.loads(before)
    checkpoint = time_utc(snapshot["inspected_utc"])
    expect(ready < checkpoint < time_utc(r.RUN["created_at"].replace("Z", "+00:00")), "unexpected checkpoint")
    clocks, coverage, rows = {}, {}, []
    for model in MODELS:
        values, pending, clocks[model] = partial(
            model, requests, files[f"{model}/inspection.json"], files[f"{model}/journal.jsonl"],
            snapshot["prefixes"][model], checkpoint)
        block = list(attempts(model, projects, routing, values, pending))
        rows.extend(block)
        observed = [v for v in block if v["state"] == "observed"]
        matched = Counter(v["id"] for v in observed)
        n = len(values)
        coverage[model] = dict(completed=n, pending=int(pending), unstarted=len(requests) - n - int(pending),
                               pairs=sum(v == 2 for v in matched.values()), singles=sum(v == 1 for v in matched.values()))
    for spans in ([clocks[k][0] for k in MODELS], [s for k in MODELS for s in clocks[k][1:]]):
        for start, end in spans:
            expect(start >= ready, "unexpected collection order")
            ready = end
    total = {field: sum(coverage[m][field] for m in MODELS) for field in coverage["A"]}
    expect(total["pending"] > 0 and len(rows) == 720 and total["completed"] == 2*total["pairs"] + total["singles"]
           and sum(total[k] for k in ["completed", "pending", "unstarted"]) == len(rows), "wrong coverage")
    body = lines(rows)
    summary = dict(schema="anchor-72-interrupted-v1", registration=r.FIRST_RUN["head_sha"],
                   plan_sha256=r.register.INITIAL, checkpoint_sha256=digest(before), planned=len(rows),
                   paired_analysis="withheld", by_model=coverage, coverage=total, attempts_sha256=digest(body),
                   originals={p: digest(data) for p, data in files.items()})
    return summary, body


def report(summary):
    counts = summary["coverage"]
    rows = []
    for k in MODELS:
        m = summary["by_model"][k]
        name = collect.MODELS[k][0]
        link = f"[{name}](original/{k}/journal.jsonl)"
        rows.append(f"| {link} | {m['completed']} | {m['pending']} | {m['unstarted']} | {m['pairs']} | {m['singles']} |")
    table = "\n".join(rows)
    return f"""# Anchor-72 I · Interrupted collection / Přerušený sběr

[First protocol](../PROTOCOL.md) · [Registered inputs](../requests.jsonl) · [Key](../reference.jsonl) · [Checkpoint](../series2/before.json) · [Coverage](coverage.json) · [All scheduled requests](attempts.jsonl) · [SHA-256](SHA256SUMS)

**{counts['completed']} of 720 first replies were recorded.** We withhold the planned comparison across five models. The session ended after [attempt 86 began](original/C/journal.jsonl#L171) for Qwen3-0.6B. Its 85 earlier replies remain intact. We stopped that configuration. Only clean sequences could continue. The checkpoint above binds the original journal prefixes before the separate second registration.

| Raw journal · Záznam | Replies · Odpovědi | Open · Přerušené | Unstarted · Nezahájené | A+B pairs · Dvojice | Singles · Jednotlivé |
| --- | ---: | ---: | ---: | ---: | ---: |
{table}
| **Total · Celkem** | **{counts['completed']}** | **{counts['pending']}** | **{counts['unstarted']}** | **{counts['pairs']}** | **{counts['singles']}** |

A pair requires two recorded answers to the same question from the same model. Each single is one observed answer with no recorded counterpart. The [ledger](attempts.jsonl) identifies the registered position, the journal line and the individual strict verdict for each recorded answer. An unmatched start is `unresolved`. A request never started is `unstarted`. Each missing answer has a null grade and no fabricated output. [Series II](../series2/PROTOCOL.md) uses three new tables. No data are pooled or substituted.

**Zachovalo se {counts['completed']} ze 720 plánovaných odpovědí.** Pro Qwen3-0.6B skončila relace po zahájení 86. pokusu. Zůstalo 85 odpovědí a záznam o nedokončeném pokusu. U této konfigurace jsme sběr zastavili. Úplný závěr za všech pět modelů proto neuvádíme. Pokračovat šlo jen s neporušenými záznamy ostatních konfigurací.

Dvojice znamená obě odpovědi stejného modelu na tutéž otázku. Jednotlivé odpovědi mají zaznamenanou jen jednu variantu. Každá dostupná odpověď má vlastní hodnocení. U přerušených a nezahájených pokusů hodnocení chybí. Pro [druhou sérii](../series2/PROTOCOL.md) jsme připravili tři nové tabulky. Obě série zůstávají oddělené.

From the source root / V kořenové složce zdrojového kódu

~~~sh
python -BS -m experiments.anchor.interrupted
~~~
""".encode()


def documents(summary, body):
    docs = {"coverage.json": encoded(summary) + b"\n", "attempts.jsonl": body, "README.md": report(summary)}
    pins = {"original/" + p: h for p, h in summary["originals"].items()}
    pins.update({name: digest(raw) for name, raw in docs.items()})
    docs["SHA256SUMS"] = "".join(f"{h}  {p}\n" for p, h in sorted(pins.items())).encode()
    return docs


def checked():
    summary, body = derive()
    docs = documents(summary, body)
    expect(digest(docs["coverage.json"]) == COVERAGE_SHA256, "changed interrupted sample")
    for p, blob in docs.items():
        expect(read_file(HOME / p) == blob, f"changed interrupted evidence in {p}")
    return summary


if __name__ == "__main__":
    result = checked()
    print("Interrupted series, individual grades only. No pooled decision.", result["coverage"])
