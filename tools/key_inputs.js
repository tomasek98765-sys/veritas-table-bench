"use strict";

// Only the public task is available here. Checking a form must never reveal
// whether a particular decision, row or interpretation matches the key.
function keyInputs(task) {
  const cases = new Map(task.cases.map(item => [item.id, item]));
  const limits = new Map([["answer", 1], ["conflict", 2], ["unknown", 0]]);
  const concerns = new Set(["unclear", "translation", "source"]);
  const keys = ["citations", "code", "id", "label", "prompt_sha256", "status"];
  const maxBytes = 64 * 1024 * 1024;
  const word = /[\p{L}\p{N}_]/u;

  function literal(text, term) {
    if (typeof term !== "string" || !term || term.trim() !== term || /\p{C}/u.test(term)) return false;
    for (let pos = text.indexOf(term); pos !== -1; pos = text.indexOf(term, pos + 1)) {
      // Work in code points for the neighbouring characters, including non-BMP letters.
      const left = text.slice(Math.max(pos - 2, 0), pos).match(/.$/u);
      const right = text.slice(pos + term.length, pos + term.length + 2).match(/^./u);
      if (!(left && word.test(left[0])) && !(right && word.test(right[0]))) return true;
    }
    return false;
  }

  function error(entry) {
    if (!entry || typeof entry !== "object" || Object.keys(entry).sort().join() !== keys.join() ||
        keys.some(k => !Object.hasOwn(entry, k))) return "badFile";
    const item = cases.get(entry.id);
    if (!item || item.prompt_sha256 !== entry.prompt_sha256 || !Array.isArray(entry.citations)) return "badFile";
    const {status, code, label, citations} = entry;
    if (concerns.has(status)) {
      return (code === null && label === null && !citations.length) ? "" : "badFile";
    }
    if (!limits.has(status)) return "needDecision";
    if (!literal(item.question, code)) return "needCode";
    if (!literal(item.question, label)) return "needLabel";
    if (citations.length !== limits.get(status) || new Set(citations).size !== citations.length ||
        !citations.every(id => task.tables[item.table].some(row => row.id === id))) return "needRows";
    return "";
  }

  function save(entries) {
    const ordered = task.cases.filter(item => entries.has(item.id)).map(item => entries.get(item.id));
    if (entries.size !== ordered.length || ordered.some(error)) throw new Error("badFile");
    const result = JSON.stringify({schema: task.schema, requests_sha256: task.requests_sha256, entries: ordered}) + "\n";
    if (new TextEncoder().encode(result).length > maxBytes) throw new Error("tooLarge");
    return result;
  }

  function load(text) {
    if (typeof text !== "string" || new TextEncoder().encode(text).length > maxBytes) throw new Error("badFile");
    let file;
    try {
      file = JSON.parse(text);
      // The form resumes only its compact JSON. This also rejects duplicate keys,
      // which JSON.parse alone silently overwrites.
      if (JSON.stringify(file) !== text.trim()) throw new Error();
    } catch {
      throw new Error("badFile");
    }
    if (!file || file.schema !== task.schema || file.requests_sha256 !== task.requests_sha256 ||
        Object.keys(file).length !== 3 || !Array.isArray(file.entries) ||
        file.entries.length > cases.size) throw new Error("badFile");
    const entries = new Map();
    for (const entry of file.entries) {
      if (error(entry) || entries.has(entry.id)) throw new Error("badFile");
      entries.set(entry.id, entry);
    }
    return entries;
  }
  return {error, save, load, maxBytes, concern: value => concerns.has(value)};
}
