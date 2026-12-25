"use strict";
// This file has no DOM dependencies. Tests exercise it with the original benchmark parser.
const Districts = (() => {
  function prompt(data, item) {
    const {id, lang, question, year} = item;
    const doc = "districts-" + year;
    const body = {document:doc, questions:[{doc, id, lang, question}], rows:data.tables[year]};
    return data.instructions[lang] + "\n" + JSON.stringify(body) + "\n";
  }

  function judge(data, item, reply) {
    const invalid = (reason, detail) => ({pass:false, reason, detail, errors:[reason],
      usable:false, decision:false, answer:false, source:false, required:false});
    // Study submissions allow ASCII framing whitespace only and a single JSONL object.
    // In particular, do not unwrap a fence or replace a missing request ID.
    let start = 0, end = reply.length;
    while (start < end && " \t\r\n".includes(reply[start])) start++;
    while (end > start && " \t\r\n".includes(reply[end-1])) end--;
    const line = reply.slice(start, end);
    if (!line) return invalid("empty");
    if (/[\r\n]/.test(line) || line.startsWith("\uFEFF")) return invalid("invalid_format", "json");
    const gold = item.expected;
    let verdict;
    try {
      verdict = VeritasScore.score([{id:item.id, gold}], line, "local").items[item.id];
    } catch (e) {
      if (!e.code) throw e;
      return invalid(e.code === "extra" ? "wrong_id" : "invalid_format", e.code);
    }
    const p = verdict.prediction;
    const numeric = p.status === "answer";
    const decision = p.status === gold.status;
    const answer = decision && (!numeric || VeritasScore.amountKey(p) === VeritasScore.amountKey(gold));
    const rows = data.tables[item.year];
    const cited = p.citations.map(id => rows.find(r => r.id === id));
    const source = numeric && cited.some(r => r && VeritasScore.amountKey(p) === VeritasScore.amountKey(r));
    const required = p.citations.length === gold.citations.length && gold.citations.every(id => p.citations.includes(id));
    return {usable:true, pass:verdict.passed, decision, answer, source, required, p,
      errors:verdict.errors, numeric, unsupported:numeric && gold.status !== "answer",
      masked:numeric && answer && !required, wrongRows:answer && !required};
  }

  function project(data) {
    const index = new Map();
    const seen = new Set();
    function key(c) { return [c.target,c.year,c.lang,c.style,c.expected.status].join("/"); }
    for (const c of data.cards) {
      const row = c.raw.map(reply => judge(data,c,reply));
      if (row.length !== 2 || row.some((r,i) => JSON.stringify(r.errors) !== JSON.stringify(c.errors[i])) ||
          index.has(key(c)) || seen.has(c.id)) throw new Error("record");
      index.set(key(c), {...c, row});
      seen.add(c.id);
    }
    if (index.size !== 576 || !seen.has(data.first)) throw new Error("inventory");
    const items = Array.from(index.values());
    const select = (c, changes) => {
      const candidate = {...c, ...changes};
      if (changes.status) candidate.expected = {status:changes.status};
      const next = index.get(key(candidate));
      if (!next) throw new Error("selection");
      return next;
    };
    return {items, select, first:items.find(c => c.id === data.first)};
  }
  return Object.freeze({judge, prompt, project});
})();
