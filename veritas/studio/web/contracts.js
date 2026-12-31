/* Shared Studio file codec. JSON is validated before any data reaches the page. */
"use strict";
globalThis.VeritasFile = (() => {
  const CASE = "veritas-case-v1", TRACE = "veritas-trace-v1", RESULT = "veritas-result-v1";
  const LEDGER = "invoice-v1", TABLE = "table-v1", PACKET = "veritas-reader-v1";
  const ENVELOPE = "veritas-file-v1", MAX_BYTES = 4 * 1024 * 1024;
  const encoder = new TextEncoder();
  const object = x => x !== null && typeof x === "object" && !Array.isArray(x);
  function check(ok, label = "invalid") {
    if (!ok) throw new Error(label);
  }
  function fields(x, keys) {
    const expected = keys.split(" ");
    check(object(x) && Object.keys(x).length === expected.length &&
      expected.every(k => Object.hasOwn(x, k)), "fields");
  }
  function tree(x, depth = 0) {
    check(depth <= 24, "depth");
    if (Array.isArray(x)) return "[" + x.map(v => tree(v, depth + 1)).join(",") + "]";
    if (object(x)) return "{" + Object.keys(x).sort().map(k => {
      check(/^[\x20-\x7e]+$/.test(k), "field");
      return JSON.stringify(k) + ":" + tree(x[k], depth + 1);
    }).join(",") + "}";
    if (typeof x === "string") check(!/[\ud800-\udfff]/u.test(x), "unicode");
    else check(x === null || typeof x === "boolean" ||
      (Number.isInteger(x) && x >= 0 && x <= 2147483647), "type");
    return JSON.stringify(x);
  }
  function canonical(x) {
    const raw = tree(x);
    check(encoder.encode(raw).length <= MAX_BYTES, "size");
    return raw;
  }
  function parse(raw) {
    check(typeof raw === "string" && raw.length <= MAX_BYTES && encoder.encode(raw).length <= MAX_BYTES, "size");
    const result = JSON.parse(raw);
    check(object(result), "object");
    // Parse the grammar first, then inspect object keys before accepting JSON.parse's last-key wins.
    const scopes = [];
    for (const token of raw.matchAll(/"(?:\\.|[^"\\])*"(\s*:)?|[{}\[\]]|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g)) {
      if (token[1]) {
        const key = JSON.parse(token[0].slice(0, -token[1].length)), scope = scopes.at(-1);
        check(!scope.has(key), "duplicate");
        scope.add(key);
      } else if (token[0] === "{") scopes.push(new Set());
      else if (token[0] === "[") scopes.push(null);
      else if (token[0] === "}" || token[0] === "]") scopes.pop();
      else if (!token[0].startsWith('"')) check(!/[.Ee]/.test(token[0]), "integer");
      check(scopes.length <= 25, "depth");
    }
    canonical(result);
    return result;
  }
  async function digest(value) {
    const raw=canonical(value);
    if(!globalThis.crypto?.subtle && globalThis.VeritasClassic)return VeritasClassic.core.sha(raw);
    const bytes = encoder.encode(raw);
    check(globalThis.crypto?.subtle, "crypto");
    return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)),
      b => b.toString(16).padStart(2, "0")).join("");
  }
  async function seal(content) {
    check(object(content));
    return {schema: ENVELOPE, sha256: await digest(content), content};
  }
  async function unseal(file, schema) {
    fields(file, "schema sha256 content");
    check(file.schema === ENVELOPE && object(file.content) && file.sha256 === await digest(file.content), "checksum");
    check(!schema || file.content.schema === schema, "schema");
    return file.content;
  }
  const eq = (a, b) => canonical(a) === canonical(b);
  function ident(id) {
    check(typeof id === "string" && /^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$/.test(id), "identifier");
    return id;
  }
  function ids(list) {
    check(Array.isArray(list) && list.length <= 256 && new Set(list.map(ident)).size === list.length, "identifiers");
  }
  function text(s, limit = 256) {
    check(typeof s === "string" && [...s].length > 0 && [...s].length <= limit &&
      !/^ | $|[\x00-\x1f\x7f-\x9f\ud800-\udfff]/u.test(s), "text");
    return s;
  }
  return Object.freeze({CASE, TRACE, RESULT, PACKET, LEDGER, TABLE, ENVELOPE, MAX_BYTES, check,
    object, fields, ident, ids, text, canonical, parse, digest, seal, unseal, eq});
})();
