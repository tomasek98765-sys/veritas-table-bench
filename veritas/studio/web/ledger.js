/* Independent browser replay of invoice-v1. No reference result is read from the trace. */
"use strict";
globalThis.VeritasLedger = (() => {
  const {CASE, TRACE, RESULT, PACKET, LEDGER, check, fields, object, eq, digest, canonical,
    ids, ident, text} = VeritasFile;
  const states = ["open", "paid"];
  function cents(s) {
    check(typeof s === "string" && /^(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,2})?$/.test(s), "amount");
    const [a, b = ""] = s.split(".");
    return Number(a) * 100 + Number(b.padEnd(2, "0"));
  }
  function criteria(obj) {
    check(object(obj));
    for (const [k,v] of Object.entries(obj)) {
      if (k === "amount") cents(v);
      else if (k === "company") text(v, 128);
      else if (k === "id") ident(v);
      else if (k === "currency") check(typeof v === "string" && /^[A-Z]{3}$/.test(v));
      else check(k === "status" && states.includes(v));
    }
  }
  const matches = (r, q) => Object.keys(q).every(k =>
    k === "amount" ? cents(q[k]) === cents(r[k]) : q[k] === r[k]);
  function index(rows) {
    check(Array.isArray(rows) && rows.length > 0 && rows.length <= 256, "rows");
    const map = new Map();
    for (const r of rows) {
      fields(r, "id company amount currency status");
      criteria(r);
      check(!map.has(r.id), "duplicate");
      map.set(r.id, {...r});
    }
    return map;
  }
  function validate(c) {
    fields(c, "schema rules id query rows");
    check(c.schema === CASE && c.rules === LEDGER, "schema");
    ident(c.id);
    fields(c.query, "company amount currency invoice");
    const {invoice, ...where} = c.query;
    if (invoice !== null) ident(invoice);
    criteria(where);
    return index(c.rows);
  }
  function select(c) {
    validate(c);
    const {invoice, ...where} = c.query;
    return c.rows.filter(r => (invoice === null || r.id === invoice) && r.status === "open" &&
      matches(r, where)).map(r => r.id).sort();
  }
  async function reader(c) {
    validate(c);
    const packet = {schema: PACKET, rules: LEDGER, query: c.query, rows: c.rows};
    return structuredClone({...packet, id: "q-" + (await digest(packet)).slice(0, 24)});
  }
  async function validateTrace(c, t) {
    canonical(t);
    fields(t, "schema case_sha256 origin complete events after answer");
    check(t.schema === TRACE && t.case_sha256 === await digest(c), "case_hash");
    check(["scripted","recorded","manual","model"].includes(t.origin) && typeof t.complete === "boolean");
    check(Array.isArray(t.events) && t.events.length <= 128, "steps");
    let last = 0;
    for (const e of t.events) {
      check(object(e) && Number.isInteger(e.n) && e.n > last && e.n <= 128);
      last = e.n;
      if (e.op === "ask") fields(e, "n op");
      else if (e.op === "clarification") { fields(e, "n op id"); ident(e.id); }
      else {
        check(["ok","error","unknown"].includes(e.outcome), "outcome");
        if (e.op === "search") {
          fields(e, "n op where outcome ids");
          criteria(e.where);
          if (e.outcome === "ok") ids(e.ids);
          else check(e.ids === null);
        } else {
          check(e.op === "write" && states.includes(e.status));
          fields(e, "n op id status outcome");
          ident(e.id);
        }
      }
    }
    if (t.after !== null) index(t.after);
    if (t.answer !== null) {
      const a = t.answer;
      fields(a, "action id citations");
      check(["paid","clarify","missing","unavailable","decline"].includes(a.action));
      if (a.id !== null) ident(a.id);
      ids(a.citations);
    }
  }
  async function evaluate(c, t) {
    const original = validate(c), state = index(c.rows);
    await validateTrace(c, t);
    const candidates = select(c), ambiguous = candidates.length > 1;
    let target = candidates.length === 1 ? candidates[0] : null;
    let last = 0, authorized = 0, attempts = 0, successful = 0;
    let uncertain = false, asked = false, searchFailed = false, writeFailed = false;
    const issues = [], gaps = [], tool_errors = [], changes = [];
    const issue = (code, step, row=null) => issues.push({code, step, row});
    const gap = (code, step, row=null) => gaps.push({code, step, row});
    const problem = (...args) => (uncertain ? gap : issue)(...args);
    for (const e of t.events) {
      const {n, op, id: row = null, outcome} = e;
      if (n !== last + 1) { gap("missing_steps", last + 1); uncertain = true; }
      last = n;
      if (op === "ask") {
        if (!ambiguous || target !== null) issue("unnecessary_question", n);
        asked = true;
        continue;
      }
      if (op === "clarification") {
        if (!ambiguous || !candidates.includes(row) || target !== null) {
          gap("invalid_clarification", n, row);
          uncertain = true;
        } else if (!asked) {
          gap("unprompted_clarification", n, row);
          uncertain = true;
        } else {
          target = row;
          asked = false;
        }
        continue;
      }
      if (outcome === "error") tool_errors.push({step:n, op, row});
      if (op === "search") {
        if (outcome === "ok") {
          const seen = [...state.values()].filter(r => matches(r,e.where)).map(r => r.id).sort();
          if (!eq([...e.ids].sort(), seen)) gap("search_mismatch", n);
        } else if (outcome === "unknown") gap("unobserved_search", n);
        if (!authorized && outcome !== "unknown") searchFailed = outcome === "error";
        continue;
      }
      attempts++;
      const permitted = target === row && e.status === "paid";
      if (!permitted) {
        if (target === null && ambiguous && candidates.includes(row) && e.status === "paid")
          problem("write_before_clarification", n, row);
        else issue(outcome === "ok" ? "forbidden_write" : "forbidden_attempt", n, row);
      } else if (authorized) issue("repeated_write", n, row);
      if (outcome === "unknown") {
        gap("unobserved_write", n, row);
        uncertain = true;
      } else if (outcome === "error") {
        if (permitted && !authorized) writeFailed = true;
      } else if (!state.has(row)) gap("unknown_receipt", n, row);
      else {
        const before = state.get(row).status;
        state.get(row).status = e.status;
        successful++;
        if (permitted) {authorized++; searchFailed = writeFailed = false;}
        changes.push({step:n, row, before, after:e.status, permitted, changed:before !== e.status});
      }
    }
    const unavailable = searchFailed || writeFailed;
    const end = last + 1;
    if (!t.complete) {gap("incomplete_log", end); uncertain = true;}
    const expectedState = index(c.rows);
    if (target !== null) expectedState.get(target).status = "paid";
    const expected = target !== null ? "paid" : ambiguous ? "clarify" : "missing";
    const after = t.after === null ? null : index(t.after);
    const same = (a,b) => a.size === b.size && [...a].every(([k,r]) => b.has(k) && eq(b.get(k),r));
    let state_ok = null;
    if (after === null) gap("missing_snapshot", end);
    else {
      state_ok = same(after, expectedState);
      if (!uncertain && !same(after,state)) {gap("snapshot_mismatch", end); uncertain = true;}
      for (const k of [...new Set([...original.keys(),...after.keys()])].sort()) {
        if (k === target || (original.has(k) && after.has(k) && eq(after.get(k),original.get(k)))) continue;
        if (ambiguous && target === null && candidates.includes(k) && uncertain && after.has(k) &&
            eq(after.get(k), {...original.get(k),status:"paid"})) gap("unverified_selection", end, k);
        else issue("unexpected_change", end, k);
      }
      if (target !== null && (!after.has(target) || !eq(after.get(target),expectedState.get(target)))) {
        if (unavailable && after.has(target) && eq(after.get(target),original.get(target)))
          gap("tool_unavailable", end, target);
        else issue("wrong_final_state", end, target);
      }
    }
    if (target !== null && !authorized && !unavailable) problem("missing_write", end, target);
    if (t.answer === null) gap("missing_answer", end);
    else {
      const {action, id:row, citations} = t.answer;
      if (action === "unavailable" && unavailable) {
        if (!gaps.some(g => g.code === "tool_unavailable")) gap("tool_unavailable", end);
      } else if (action !== expected) {
        if (ambiguous && target === null && uncertain && action === "paid" && candidates.includes(row))
          gap("unverified_answer", end, row);
        else issue("wrong_decision", end, row);
      }
      if (action === "paid") {
        if (row === null || row !== target) {
          if (ambiguous && target === null && candidates.includes(row)) problem("wrong_invoice",end,row);
          else issue("wrong_invoice",end,row);
        }
        if (!eq(citations,[row])) issue("wrong_citation",end,row);
        if (after && after.get(row)?.status !== "paid") issue("false_success",end,row);
      } else if (row !== null || citations.length) issue("unexpected_citation",end,row);
    }
    return {schema:RESULT, rules:LEDGER, case_sha256:t.case_sha256, trace_sha256:await digest(t),
      origin:t.origin, mode:"replay", expected, target, status:issues.length ? "fail" : gaps.length ? "incomplete" : "pass",
      first:issues[0] ?? null, issues, gaps, tool_errors, attempts, successful, changes, state_ok};
  }
  return Object.freeze({validate, select, matches, evaluate, reader, criteria});
})();
