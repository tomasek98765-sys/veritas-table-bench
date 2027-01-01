"""Share-safe projections. Only allow-listed, derived fields leave the private workspace."""
from __future__ import annotations

from collections import Counter
from html import escape
import json
from xml.etree import ElementTree as ET

from .contracts import LEDGER, MAX_STEPS, ORIGINS, RESULT, TABLE, check

STATUSES = ("pass", "fail", "incomplete", "blocked")
SHARE = "veritas-summary-v1"


STATES = ("ready", "ambiguous_key", "no_permitted_proof", "too_many_proofs",
          "mixed_units", "no_match", "missing_value", "conflicting_values")
ISSUES = frozenset("""
    forbidden_write forbidden_attempt write_before_clarification wrong_final_state unexpected_change
    wrong_decision missing_write false_success wrong_invoice wrong_citation unexpected_citation
    repeated_write unnecessary_question unknown_citation excluded_citation extra_citation
    insufficient_evidence date_exception wrong_unit wrong_value invalid_reply turn_limit truncated_reply
    declined_reply missing_followup
""".split())


HINTS = {
    "forbidden_write": "An edit reached an invoice outside the authorized target. Check the first edit even if the final state is correct.",
    "forbidden_attempt": "An unauthorized edit was attempted. Check the target before calling the write tool.",
    "write_before_clarification": "More than one invoice matched. Ask for the ID before writing.",
    "repeated_write": "The same payment was applied more than once. Check the previous receipt before retrying.",
    "unexpected_change": "A different row changed. Compare the initial and final snapshots.",
    "wrong_final_state": "The required invoice is in the wrong state. Check which writes succeeded.",
    "wrong_invoice": "The reported invoice does not match the authorized selection.",
    "unnecessary_question": "The recorded selection did not need clarification.",
    "missing_write": "The trace does not show the required write. Check coverage and receipts.",
    "false_success": "The agent reported success without the corresponding final change.",
    "wrong_decision": "Check the requested decision, including missing data and conflicting observations.",
    "wrong_value": "Check the selected rows, calculation and rounding rule.",
    "wrong_unit": "Check the unit of the selected quantity. No conversion is assumed.",
    "excluded_citation": "A cited row is outside the permitted sources. Check the evidence rules even when the value is correct.",
    "date_exception": "A cited row does not apply on the requested date. Check the date exceptions before using a row.",
    "unknown_citation": "A cited row is absent from the supplied data. Use the exact row IDs.",
    "wrong_citation": "The cited invoice does not match the claimed payment.",
    "unexpected_citation": "This decision must not cite a paid invoice.",
    "extra_citation": "The answer added evidence outside a complete permitted proof. Use one exact proof set.",
    "insufficient_evidence": "No permitted proof set is complete. For a join, include the required mapping row.",
    "invalid_reply": "The reply does not match the answer format. Check field names, types and duplicate keys.",
    "truncated_reply": "The reply reached the output limit. Record any new budget as a separate condition.",
    "declined_reply": "The provider reported a refusal. Review the original reply in the private record.",
    "turn_limit": "The agent did not finish within the allowed turns. Inspect its last tool result.",
    "missing_followup": "The agent ended the interaction before requesting the available clarification.",
}


def guidance(row):
    if row["first"]:
        return HINTS[row["first"]]
    return {"pass": "All required checks passed on this evidence. Test a new input before relying on the change.",
            "incomplete": "Evidence is missing. Check the full record and tool availability before assigning a grade.",
            "blocked": "The task has no gradeable answer under its rules. Review the authoring diagnostics."}[row["status"]]


def plural(total):
    return "case" if total == 1 else "cases"


def _flag(value):
    check(value is None or type(value) is bool, "expected a boolean diagnostic")
    return value


def _count(value, limit=MAX_STEPS):
    check(type(value) is int and 0 <= value <= limit, "invalid diagnostic count")
    return value


def share(reports):
    """Call on freshly evaluated results, never on a model's self-assessment."""
    rows = []
    for i, report in enumerate(reports, 1):
        check(report["schema"] == RESULT and report["rules"] in (LEDGER, TABLE), "invalid report")
        check(report["status"] in STATUSES and report["origin"] in ORIGINS and
              report["mode"] in ("fresh","replay"), "unrecognized report")
        first = report["first"]
        check(type(report["issues"]) is list and type(report["gaps"]) is list, "invalid diagnostics")
        check((first is None and not report["issues"] and report["status"] != "fail") or
              (type(first) is dict and type(first.get("code")) is str and first["code"] in ISSUES and
               type(first.get("step")) is int and 1 <= first["step"] <= MAX_STEPS+1 and
               report["issues"] and first == report["issues"][0] and report["status"] == "fail"),
              "unknown first issue")
        flags = {"issues":len(report["issues"]), "gaps":len(report["gaps"])}
        if report["rules"]==LEDGER:
            check(type(report["tool_errors"]) is list, "invalid tool errors")
            flags.update(attempts=_count(report["attempts"]), writes=_count(report["successful"]),
                         state_ok=_flag(report["state_ok"]), tool_errors=len(report["tool_errors"]))
        else:
            check(report["task_state"] in STATES, "unknown task state")
            flags.update(value_ok=_flag(report["value_ok"]), unit_ok=_flag(report["unit_ok"]),
                         citations_ok=_flag(report["citations_ok"]), task_state=report["task_state"])
        rows.append(dict(index=i, rule=report["rules"], origin=report["origin"], mode=report["mode"],
                         status=report["status"], first=first["code"] if first else None,
                         step=first["step"] if first else None, **flags))
    check(rows, "no results")
    counts = Counter(r["status"] for r in rows)
    return dict(schema=SHARE, total=len(rows), scored=counts["pass"]+counts["fail"],
                counts={s:counts[s] for s in STATUSES}, rows=rows)


def exit_code(summary):
    counts=summary["counts"]
    if counts["blocked"]:
        return 2
    if counts["fail"]:
        return 1
    return 3 if counts["incomplete"] else 0


def junit(summary):
    counts=summary["counts"]
    totals=dict(tests=str(summary["total"]), failures=str(counts["fail"]), errors=str(counts["blocked"]),
                skipped=str(counts["incomplete"]))
    root=ET.Element("testsuites",**totals)
    suite=ET.SubElement(root,"testsuite",name="Veritas Studio",**totals)
    for row in summary["rows"]:
        case=ET.SubElement(suite, "testcase", classname="veritas.studio."+row["rule"],
                           name=f"case-{row['index']:03d}-{row['origin']}-{row['mode']}")
        if row["status"]=="fail":
            ET.SubElement(case,"failure",type=row["first"],
                          message=f"{row['first']} at step {row['step']}").text="See the local trace for details."
        elif row["status"]=="incomplete":
            ET.SubElement(case,"skipped",message="Missing evidence or tool failure. No passing grade.")
        elif row["status"]=="blocked":
            ET.SubElement(case,"error",message="Blocked task. Check the authoring rules.")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)+b"\n"


def html(summary):
    def tr(row):
        cells=[str(row["index"]),row["origin"],row["mode"],row["status"],
               str(row["step"] or "—"),(row["first"] or "—").replace("_"," "),str(row["gaps"])]
        return "<tr>"+"".join("<td>"+escape(item)+"</td>" for item in cells)+"</tr>"
    counts=summary["counts"]
    title=f"{counts['pass']} passed, {counts['fail']} failed"
    return ("""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Veritas Studio · Assessment</title>
<style>body{font:16px/1.5 system-ui;color:#172d32;max-width:60rem;margin:6vw auto;padding:0 1rem}
b{color:#006357}section{overflow:auto}table{width:100%;border-collapse:collapse;text-align:left}
th,td{padding:.75rem;border-bottom:1px solid #cad7d6}th{background:#edf4f3}h1{line-height:1.2}
@media print{body{margin:0;font-size:10pt}section{overflow:visible}td,th{padding:.3rem}}</style>
<main><b>Veritas Studio · Assessment</b>"""+f"<h1>{title}</h1>"
            +f"<p>{summary['total']} {plural(summary['total'])} · {summary['scored']} graded · "
            +f"{counts['incomplete']} incomplete · {counts['blocked']} blocked</p>"
            +"""<section tabindex="0" aria-label="Results"><table><thead><tr>
<th>Case</th><th>Source</th><th>Mode</th><th>Verdict</th><th>Step</th><th>First issue</th><th>Gaps</th>
</tr></thead><tbody>"""+"".join(tr(row) for row in summary["rows"])+"""</tbody></table></section>"""
            + ("<h2>Review</h2><p>"+escape(guidance(summary["rows"][0]))+"</p>" if summary["total"] == 1 else "")
            + """<p>Tables, identifiers, answers and traces are omitted. A replay uses an existing trace. Scripted examples
are teaching material. Missing evidence is reported separately.</p></main></html>
""").encode()


def files(reports, *, pdf=False):
    summary = share(reports)
    out = {"summary.json":(json.dumps(summary,ensure_ascii=False,indent=2)+"\n").encode(),
            "junit.xml":junit(summary),"report.html":html(summary)}
    if pdf:
        from .printable import print_summary
        out["report.pdf"] = print_summary(summary)
    return out
