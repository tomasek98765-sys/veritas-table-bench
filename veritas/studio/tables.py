"""Author and grade closed-table tasks with exact decimal arithmetic and alternative proofs.

The accepted row set affects citations only. It never removes an inconvenient observation
from the table. A blocked task is excluded from scoring, even with a malformed answer.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import date
from itertools import combinations
import re

from .contracts import (CASE, MAX_ROWS, ORIGINS, PACKET, RESULT, TABLE, Invalid, canonical, check,
                        digest, fields, ident, ids, text)

OPS = ("lookup", "sum", "count", "maximum", "minimum", "mean", "range")
SELECTORS = ("label", "id", "group", "all", "join")
SCALE = 1_000_000
MAX_GROUPS = 4096
_NUM = re.compile(r"-?(?:0|[1-9][0-9]{0,20})(?:\.[0-9]{1,6})?")
ANSWER = "veritas-response-v1"


def units(value, *, result=False):
    """Signed integer millionths for all numeric comparisons. Input cells have at most 18 digits."""
    check(type(value) is str and _NUM.fullmatch(value), "use decimal text with up to six decimal places")
    whole, _, frac = value.lstrip("-").partition(".")
    check(result or len(whole) <= 18, "cell exceeds numeric limit")
    scaled = int(whole)*SCALE + int(frac.ljust(6,"0"))
    return -scaled if value.startswith("-") else scaled


def render(value):
    whole, part = divmod(abs(value), SCALE)
    suffix = f".{part:06d}".rstrip("0") if part else ""
    return ("-" if value<0 else "")+str(whole)+suffix


def rounded(value, n):
    """Nearest millionth, with exact halfway values rounded to an even final digit."""
    q,r = divmod(abs(value), n)
    if 2*r>n or (2*r==n and q%2):
        q+=1
    return -q if value<0 else q


def row(key, label, value, unit, group=None, *, except_on=None):
    item = dict(id=key, label=label, value=value, unit=unit, group=group)
    if except_on is not None:
        item["except_on"] = except_on
    return item


def task(rows, *, name="task", op="lookup", selector="all", match=None, proof="all",
         on_missing="block", on_conflict="block", allow=None, exclude=(), links=(), as_of=None):
    case = dict(schema=CASE, rules=TABLE, id=name, rows=deepcopy(list(rows)), links=deepcopy(list(links)),
                query=dict(op=op, selector=selector, match=match, proof=proof,
                           on_missing=on_missing, on_conflict=on_conflict),
                allow=None if allow is None else list(allow), exclude=list(exclude))
    if as_of is not None:
        case["query"]["as_of"] = as_of
    validate(case)
    return case


def _day(value):
    check(type(value) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
          "expected a calendar day in YYYY-MM-DD format")
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise Invalid("invalid calendar day") from exc


def _inactive(case):
    """A date exception removes a fact before calculation. Citation bans do not."""
    day = case["query"].get("as_of")
    return {r["id"] for r in case["rows"] if day and r.get("except_on") == day}


def validate(case):
    canonical(case)
    fields(case, "schema rules id query rows links allow exclude")
    check(case["schema"]==CASE and case["rules"]==TABLE,"unsupported table task")
    ident(case["id"])
    q, rows, links = case["query"],case["rows"],case["links"]
    dated = type(q) is dict and "as_of" in q
    fields(q,"op selector match proof on_missing on_conflict" + (" as_of" if dated else ""))
    if dated:
        _day(q["as_of"])
    check(q["op"] in OPS and q["selector"] in SELECTORS, "unsupported table operation")
    if q["selector"]=="all":
        check(q["match"] is None, "all has no selection value")
    else:
        text(q["match"])
    check(q["proof"] in ("one","all") and
          (q["proof"]=="all" or q["op"] in ("lookup","maximum","minimum")),
          "this operation needs all contributing rows")
    check(q["on_missing"] in ("report","block") and q["on_conflict"] in ("report","block"),
          "missing or conflict policy is invalid")
    check(type(rows) is list and type(links) is list and 1<=len(rows) and len(rows)+len(links)<=MAX_ROWS,
          "expected 1–256 rows in total")
    check(bool(links)==(q["selector"]=="join"),"use a mapping table exactly for a join")
    for item in rows:
        footnote = type(item) is dict and "except_on" in item
        fields(item,"id label value unit group" + (" except_on" if footnote else ""))
        if footnote:
            check(dated, "a row exception requires an as_of date")
            _day(item["except_on"])
        text(item["label"],"label")
        text(item["unit"],"unit",64)
        if item["group"] is not None:
            text(item["group"],"group")
        if item["value"] is not None:
            units(item["value"])
    for item in links:
        fields(item,"id key label")
        text(item["key"],"join key")
        text(item["label"],"join name")
    keys = set(ids([r["id"] for r in rows+links]))
    forbidden=set(ids(case["exclude"]))
    allowed=set(ids(case["allow"])) if case["allow"] is not None else keys
    check((forbidden | allowed)<=keys,"rules refer to unknown rows")
    check(case["allow"] is None or not forbidden&allowed,"a row cannot be both required and forbidden")
    return keys,allowed-forbidden


def _select(case):
    q,rows=case["query"],case["rows"]
    inactive = _inactive(case)
    if inactive:
        rows = [r for r in rows if r["id"] not in inactive]
    selector,match=q["selector"],q["match"]
    if selector=="all":
        return rows, [], None
    if selector!="join":
        return [r for r in rows if r[selector]==match],[],None
    links=[r for r in case["links"] if r["label"]==match]
    keys={r["key"] for r in links}
    if len(keys)>1 or any(r["key"] in keys and r["label"]!=match for r in case["links"]):
        return [],[],"ambiguous_key"
    return [r for r in rows if r["group"] in keys],[r["id"] for r in links],None


def derive(case):
    """Private key. A group is an exact alternative proof, never a partial-credit union."""
    _,permitted=validate(case)
    q=case["query"]
    op=q["op"]
    rows,bridges,reason=_select(case)
    keys=sorted(r["id"] for r in rows)
    known=[(r["id"],units(r["value"]),r["unit"]) for r in rows if r["value"] is not None]
    blanks=sorted(r["id"] for r in rows if r["value"] is None)
    value=unit=None
    status="answer"
    groups=[]
    if reason:
        pass
    elif op=="count":
        value,unit,groups=str(len(rows)),"rows",[keys]
    elif op!="lookup" and len({r["unit"] for r in rows})>1:
        reason="mixed_units"
    elif (not rows or not known or
          (blanks and op not in ("lookup","count"))):
        status="missing"
        if q["on_missing"]=="block":
            reason="missing_value" if rows else "no_match"
        else:
            groups=[keys] if q["proof"]=="all" or not rows else [[k] for k in blanks]
    elif op=="lookup" and len({(n,u) for _,n,u in known})>1:
        status="conflict"
        if q["on_conflict"]=="block":
            reason="conflicting_values"
        elif q["proof"]=="all":
            groups=[keys]
        else:
            groups=([a[0],b[0]] for a,b in combinations(known,2) if a[1:]!=b[1:])
    elif len({u for _,_,u in known})>1:
        reason="mixed_units"
    else:
        numbers=[n for _,n,_ in known]
        unit=known[0][2]
        if op=="sum":
            answer=sum(numbers)
        elif op=="mean":
            answer=rounded(sum(numbers),len(numbers))
        elif op=="range":
            answer=max(numbers)-min(numbers)
        elif op=="maximum":
            answer=max(numbers)
        elif op=="minimum":
            answer=min(numbers)
        else:
            answer=numbers[0]
        value=render(answer)
        groups=[keys] if q["proof"]=="all" else [[k] for k,n,u in known if n==answer]
    valid=[]
    if not reason:
        for group in groups:
            if not set(group)<=permitted:
                continue
            for bridge in bridges or [None]:
                if bridge is not None and bridge not in permitted:
                    continue
                valid.append(sorted(group+([] if bridge is None else [bridge])))
                if len(valid)>MAX_GROUPS:
                    reason="too_many_proofs"
                    break
            if reason:
                break
        if not valid and not reason:
            reason="no_permitted_proof"
    return dict(schema="veritas-key-v1", case_sha256=digest(case), state=reason or "ready",
                status=status if not reason else None,value=value if not reason else None,
                unit=unit if not reason else None,groups=sorted(valid) if not reason else [],
                selected=keys,missing=blanks)


def reader(case):
    check(derive(case)["state"]=="ready", "blocked task cannot be exported to a reader")
    payload={k:case[k] for k in ("rules","rows","links","query","allow","exclude")}
    payload["schema"]=PACKET
    return deepcopy(dict(payload,id="q-"+digest(payload)[:24]))


def solution(case, option=0):
    key=derive(case)
    check(key["state"]=="ready","blocked question")
    check(type(option) is int and 0<=option<len(key["groups"]),"unknown evidence option")
    return dict(status=key["status"], value=key["value"],unit=key["unit"],citations=key["groups"][option])


def _reply(answer):
    fields(answer,"status value unit citations")
    ids(answer["citations"])
    status=answer["status"]
    check(status in ("answer","missing","conflict","abstain"),"unsupported decision")
    if status=="answer":
        units(answer["value"],result=True)
        text(answer["unit"],"unit",64)
    else:
        check(answer["value"] is None and answer["unit"] is None, "non-answer with invented value")


def response(case, answer, origin="manual"):
    check(origin in ORIGINS, "invalid origin")
    canonical(answer)
    return dict(schema=ANSWER, case_sha256=digest(case), origin=origin, answer=deepcopy(answer))


def score(case, record):
    """Grade a bound response. Null denotes an unavailable response, not an empty model reply."""
    key=derive(case)
    fields(record,"schema case_sha256 origin answer")
    check(record["schema"]==ANSWER and record["case_sha256"]==key["case_sha256"]
          and record["origin"] in ORIGINS,"wrong table response")
    answer=record["answer"]
    issues,gaps=[],[]
    def note(code,row=None):
        issues.append(dict(code=code,step=1,row=row))
    value_ok=unit_ok=citations_ok=None
    if key["state"]!="ready":
        status="blocked"
    elif answer is None:
        status="incomplete"
        gaps.append(dict(code="missing_answer",step=1,row=None))
    else:
        try:
            _reply(answer)
        except Invalid:
            note("invalid_reply")
        else:
            value_ok=unit_ok=answer["status"]==key["status"]
            if not value_ok:
                note("wrong_decision")
            elif answer["status"]=="answer":
                value_ok=render(units(answer["value"],result=True))==key["value"]
                unit_ok=answer["unit"]==key["unit"]
                if not value_ok:
                    note("wrong_value")
                if not unit_ok:
                    note("wrong_unit")
            keys,allowed=validate(case)
            cited=sorted(answer["citations"])
            citations_ok=cited in key["groups"]
            if not citations_ok:
                inactive = _inactive(case)
                for k in cited:
                    if k not in keys:
                        note("unknown_citation",k)
                    elif k in inactive:
                        note("date_exception",k)
                    elif k not in allowed:
                        note("excluded_citation",k)
                note("extra_citation" if any(set(g)<=set(cited) for g in key["groups"]) else "insufficient_evidence")
        status="fail" if issues else "pass"
    return dict(schema=RESULT,rules=TABLE,case_sha256=key["case_sha256"],trace_sha256=digest(record),
                origin=record["origin"],mode="replay",status=status,task_state=key["state"],
                first=issues[0] if issues else None,issues=issues,gaps=gaps,value_ok=value_ok,
                unit_ok=unit_ok,citations_ok=citations_ok)
