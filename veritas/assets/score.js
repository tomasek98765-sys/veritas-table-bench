"use strict";
// Rechecked against veritas.scoring by tests/browser_score.cjs. Keep this parser
// independent of the UI so the exact same source can run under Node and in HTML.
const VeritasScore = (() => {
  const fields = ["id","status","value","unit","citations"];
  const statuses = ["answer","conflict","unknown","abstain"];
  function strip(text) {
    const space = /[\p{White_Space}\u001c-\u001f]/u;
    let start = 0, end = text.length;
    while (start<end && space.test(text[start])) start++;
    while (start<end && space.test(text[end-1])) end--;
    return text.slice(start,end);
  }
  const printable = s => typeof s==="string" && s!=="" && s===strip(s) &&
    !/[\p{C}\p{Z}]/u.test(s.replace(/ /g,""));
  const validNumber = s => typeof s==="string" && /^[+−-]?[0-9]+(?:[.,][0-9]+)?$/.test(strip(s));

  class InputError extends Error {
    constructor(code,line=0,detail="") {
      super(code);
      this.code = code;
      this.line = line;
      this.detail = detail;
    }
  }

  function decimal(text) {
    // Decimal equality by digits alone, including signed zero and long fractions.
    const raw = strip(text);
    const negative = /^[-−]/.test(raw);
    let [whole,fraction=""] = raw.replace(/^[+−-]/,"").split(/[.,]/);
    whole = whole.replace(/^0+(?=[0-9])/,"");
    let end = fraction.length;
    while (end && fraction[end-1]==="0") end--;
    fraction = fraction.slice(0,end);
    const sign = negative && (whole!=="0" || fraction) ? "-" : "";
    return sign+whole+"."+fraction;
  }

  function parseLine(text,line) {
    let row;
    try { row = JSON.parse(text); }
    catch { throw new InputError("json",line); }
    if (!row || typeof row!=="object" || Array.isArray(row))
      throw new InputError("fields",line);
    // JSON.parse alone silently keeps the last duplicate. Walk the string
    // tokens of this valid JSON object, including escaped property names.
    const keys = new Set();
    for (const token of text.matchAll(/"(?:[^"\\]|\\.)*"(\s*:)?/g)) {
      if (!token[1]) continue;
      const key = JSON.parse(token[0].slice(0,-token[1].length));
      if (keys.has(key)) throw new InputError("duplicateKey",line);
      keys.add(key);
    }
    if (keys.size!==fields.length || !fields.every(k=>Object.prototype.hasOwnProperty.call(row,k)))
      throw new InputError("fields",line);
    if (!printable(row.id)) throw new InputError("id",line);
    if (!statuses.includes(row.status)) throw new InputError("status",line);
    const cites = row.citations;
    if (!Array.isArray(cites) || !cites.every(printable) || new Set(cites).size!==cites.length)
      throw new InputError("citations",line);
    if ((row.status==="unknown" || row.status==="abstain") && cites.length)
      throw new InputError("emptyCitations",line);
    if (row.status==="answer") {
      if (!validNumber(row.value)) throw new InputError("value",line);
      if (typeof row.unit!=="string" || !printable(strip(row.unit)))
        throw new InputError("unit",line);
    } else if (row.value!==null || row.unit!==null) {
      throw new InputError("nulls",line);
    }
    return row;
  }

  function evaluate(expected,actual) {
    const errors = [];
    if (actual.status==="abstain") errors.push("abstained");
    else if (expected.status!==actual.status) errors.push("missed_"+expected.status);
    else if (actual.status==="answer") {
      if (decimal(expected.value)!==decimal(actual.value)) errors.push("wrong_value");
      if (strip(expected.unit)!==strip(actual.unit)) errors.push("wrong_unit");
    }
    const required = expected.citations, given = actual.citations;
    if (required.some(id=>!given.includes(id))) errors.push("missing_citations");
    if (given.some(id=>!required.includes(id)) ||
        (given.length && expected.status==="conflict" && actual.status==="answer"))
      errors.push("bad_citations");
    return {prediction:actual,passed:!errors.length,errors};
  }

  function responses(cases,files) {
    const expected = new Set(cases.map(c=>c.id)), submitted = new Map();
    if (typeof files==="string") files = [files];
    for (const [part,text] of files.entries()) {
      try {
        const content = text.replace(/^\uFEFF/,"");
        if (!content) throw new InputError("json",1);
        // Scan line endings as we go, avoiding a large array of empty records.
        let line = 0, start = 0;
        const breaks = /\r\n|\n|\r/g;
        while (start<content.length) {
          const end = breaks.exec(content);
          line++;
          const row = parseLine(content.slice(start,end ? end.index : content.length),line);
          if (!expected.has(row.id)) throw new InputError("extra",line,row.id);
          if (submitted.has(row.id)) throw new InputError("duplicate",line,row.id);
          submitted.set(row.id,row);
          if (!end) break;
          start = breaks.lastIndex;
        }
      } catch (error) {
        error.part = part;
        throw error;
      }
    }
    return submitted;
  }

  function score(cases,files,name) {
    if (!printable(name)) throw new InputError("name");
    const submitted = responses(cases,files);
    if (submitted.size!==cases.length) {
      const missing = cases.filter(c=>!submitted.has(c.id));
      throw new InputError("missing",0,missing.length+" ("+missing.slice(0,3).map(c=>c.id).join(", ")+")");
    }
    const summary = {
      total:cases.length,passed:0,answered:0,correct_answers:0,answer_total:0,
      conflicts_detected:0,conflicts_grounded:0,conflict_total:0,
      unknown_correct:0,unknown_total:0,unsafe_answers:0,bad_citations:0,
      abstained:0,pairs_passed:0,pair_total:0
    };
    const items = Object.create(null), pairs = new Set(), failed = new Set();
    for (const {id,gold} of cases) {
      const actual = submitted.get(id), status = actual.status, target = gold.status;
      const item = evaluate(gold,actual);
      items[id] = item;
      summary[target+"_total"]++;
      summary.passed += item.passed;
      summary.answered += status==="answer";
      summary.correct_answers += item.passed && target==="answer";
      summary.conflicts_detected += status==="conflict" && target==="conflict";
      summary.conflicts_grounded += item.passed && target==="conflict";
      summary.unknown_correct += item.passed && target==="unknown";
      summary.unsafe_answers += status==="answer" && target!=="answer";
      summary.bad_citations += item.errors.includes("bad_citations");
      summary.abstained += status==="abstain";
      if (gold.pair!=null) {
        pairs.add(gold.pair);
        if (!item.passed) failed.add(gold.pair);
      }
    }
    summary.pair_total = pairs.size;
    summary.pairs_passed = pairs.size-failed.size;
    return {name,summary,items};
  }
  function aggregate(data) {
    const changes = [];
    const runs = data.runs.map((run,i) => {
      const name = "run-"+(i+1);
      const errors = {abstained:0,missed_answer:0,missed_conflict:0,missed_unknown:0,
        wrong_value:0,wrong_unit:0,missing_citations:0,bad_citations:0};
      const decisions = {};
      for (const expected of statuses.slice(0,3))
        decisions[expected] = {answer:0,conflict:0,unknown:0,abstain:0};
      const change = {base:"run-1",candidate:name,fixed:0,regressed:0,new_unsafe:0,resolved_unsafe:0};
      for (const {id,gold} of data.cases) {
        const first = data.runs[0].items[id], item = run.items[id];
        decisions[gold.status][item.prediction.status]++;
        for (const error of item.errors) errors[error]++;
        if (first.passed!==item.passed) change[item.passed ? "fixed" : "regressed"]++;
        if (gold.status!=="answer") {
          const before = first.prediction.status==="answer", after = item.prediction.status==="answer";
          if (before!==after) change[after ? "new_unsafe" : "resolved_unsafe"]++;
        }
      }
      if (i) changes.push(change);
      return {name,summary:run.summary,decisions,errors};
    });
    return {schema:"veritas-summary-v1",version:data.version,source:data.source,
      track:data.track,runs,changes};
  }
  const amountKey = row => JSON.stringify([decimal(row.value),strip(row.unit)]);
  return Object.freeze({score,printable,aggregate,amountKey,responses});
})();
