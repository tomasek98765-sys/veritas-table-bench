// Run only on a trusted, locally built review page. Simulated DOM, no browser or layout.
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const page = fs.readFileSync(0, "utf8");
const [, markup, raw, code] = page.match(/^([\s\S]*?)<script type="application\/json" id="records">([\s\S]+?)<\/script>\s*<script>([\s\S]+?)<\/script>/);
const data = JSON.parse(raw);

class Node {
  constructor(tag) {
    this.tag = tag;
    this.value = this.content = "";
    this.events = {};
    this.children = [];
    this.attrs = {};
    this.dataset = {};
  }
  get textContent() { return this.content + this.children.map(n => n.textContent).join(""); }
  set textContent(value) { this.content = String(value); this.children = []; }
  setAttribute(name, value) { this.attrs[name] = String(value); }
  addEventListener(name, listener) { this.events[name] = listener; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.content = ""; this.children = children; }
  click() { assert(!this.disabled); this.events.click(); }
}

const elements = new Map();
const labels = [];
for (const [, tag, attrs, caption] of markup.matchAll(/<([\w-]+)\b([^>]*?)>([^<]*)/g)) {
  const id = attrs.match(/\bid="([^"]+)"/)?.[1];
  const cz = attrs.match(/data-cs="([^"]+)"/)?.[1];
  if (!id && !cz) continue;
  const element = new Node(tag);
  element.textContent = caption;
  element.hidden = /\bhidden\b/.test(attrs);
  if (id) {
    assert(!elements.has(id));
    elements.set(id, element);
  }
  if (cz) {
    element.dataset.cs = cz;
    element.en = caption;
    labels.push(element);
  }
}
const e = id => { assert(elements.has(id), id); return elements.get(id); };
elements.set("records", new Node("script"));
e("records").textContent = raw;
for (const [, id, content] of markup.matchAll(/<select id="([^"]+)">([\s\S]+?)<\/select>/g)) {
  const options = [...content.matchAll(/<option value="([^"]+)"/g)].map(m => m[1]);
  e(id).options = options;
  e(id).value = options[0];
}
const document = {
  createElement: tag => new Node(tag), documentElement: new Node("html"),
  getElementById: e, querySelectorAll: key => { assert.equal(key, "[data-cs]"); return labels; }
};
vm.runInNewContext(code, {document}, {timeout: 10000});

function choose(id, value) {
  const input = e(id);
  if (id !== "search") assert(input.options.includes(value));
  input.value = value;
  input.events[id === "search" ? "input" : "change"]();
}
const fraction = (top, base) => base ? top + " / " + base : "0 / 0";
const content = id => e(id).textContent;
function language(lang) {
  const previous = content("raw");
  e(lang).click();
  assert.equal(document.documentElement.lang, lang);
  assert.equal(content("raw"), previous);
  assert.equal(e(lang).attrs["aria-pressed"], "true");
  assert.equal(e(lang === "cs" ? "en" : "cs").attrs["aria-pressed"], "false");
  for (const label of labels) assert.equal(label.textContent, lang === "cs" ? label.dataset.cs : label.en);
}

assert.equal(e("review").hidden, false);
assert(labels.length >= 35);
assert.equal(content("position"), "1 / 2");
assert.equal(content("answerScore"), "54 / 80");
assert.equal(content("exactScore"), "52 / 80");
assert(content("actual").includes("CZ0323"));
assert(content("expected").includes("CZ0324"));
const first = content("source");
e("next").click();
assert.notEqual(first, content("source"));
language("cs");
assert.equal(content("position"), "2 / 2");
assert(content("verdict").includes("rozpor"));
e("prev").click();
assert.equal(content("source"), first);
choose("search", "Plzeň".normalize("NFD"));
assert.equal(content("position"), "1 / 2");
choose("search", "cz0323");
assert.equal(content("position"), "1 / 2");
choose("search", first.split(" · ").at(-1));
assert.equal(content("position"), "1 / 1");
choose("search", "<script>");
assert(e("detail").hidden && !e("empty").hidden && e("prev").disabled && e("next").disabled);
assert.equal(content("answerScore"), "54 / 80");
choose("search", "");
assert(!e("detail").hidden);
e("allRows").checked = true;
e("allRows").events.change();
assert.equal(e("rows").children.length, data.tables[first.split(" · ")[1]].length);
e("allRows").checked = false;
e("allRows").events.change();
assert.equal(e("rows").children.length, 3);

let visited = 0, checks = 0;
for (const lang of ["en", "cs"]) {
  language(lang);
  for (const run of data.counts) {
    choose("task", run.task);
    const reader = run.reader === "bayes" ? 0 : 1;
    choose("reader", String(reader));
    for (const subset of ["both", "cs", "en"]) {
      choose("language", subset);
      const c = subset === "both" ? run.counts : run.lang[subset];
      assert.equal(content("rowScore"), fraction(c.row_consistent, c.attempts));
      assert.equal(content("answerScore"), fraction(c.answer_consistent, c.attempts));
      assert.equal(content("exactScore"), fraction(c.exact, c.attempts));
      assert(content("finding").includes(fraction(c.wrong_evidence, c.answer_consistent)));
      if (c.numeric_matches) assert(content("finding").includes(fraction(c.numeric_matches_rejected, c.numeric_matches)));
      for (const [mode, n] of [["gap", c.wrong_evidence], ["numeric", c.numeric_matches_rejected],
                               ["fail", c.attempts - c.exact], ["all", c.attempts]]) {
        choose("filter", mode);
        assert.equal(content("position"), fraction(1, n));
        assert.equal(e("empty").hidden, n > 0);
        assert(e("prev").disabled);
        assert.equal(e("next").disabled, n < 2);
        if (n && mode === "numeric") assert.equal(JSON.parse(content("raw")).status, "answer");
        if (n && mode === "gap") assert.equal(JSON.parse(content("raw")).status, "conflict");
        checks++;
      }
      if (subset !== "both") continue;
      for (const [i, id] of data.tasks[run.task].entries()) {
        const q = data.questions[id];
        const a = q.attempts[reader];
        const cited = JSON.parse(a.text).citations;
        assert.equal(content("position"), fraction(i + 1, c.attempts));
        assert.equal(content("question"), q.question);
        assert.equal(e("question").lang, q.lang);
        assert.equal(content("raw"), a.text);
        assert.equal(content("selector"), q.code + " · " + q.label);
        assert.equal(e("verdict").dataset.pass, String(a.stage === 3));
        assert(content("source").includes(id));
        const ids = new Set([...q.required, ...cited]);
        const visible = data.tables[q.doc].filter(row => !ids.size || ids.has(row.id));
        const rendered = e("rows").children;
        assert.equal(rendered.length, visible.length);
        for (const [j, row] of visible.entries()) {
          const line = rendered[j];
          assert.equal(line.children[0].content, row.id);
          assert.equal(line.children[0].children[0].content, row.label);
          assert.equal(line.children[1].content, row.value + " " + row.unit);
          const status = q.required.includes(row.id) ?
            (cited.includes(row.id) ? "both" : "needed") : (cited.includes(row.id) ? "extra" : "other");
          assert.equal(line.className, status);
          assert(line.children[2].content);
        }
        visited++;
        if (i + 1 < c.attempts) e("next").click();
        else assert(e("next").disabled);
      }
    }
  }
}
assert.equal(visited, 26816);
assert.equal(checks, 192);
console.log("Verified 13,408 records in each interface language and 192 filter combinations in a simulated DOM.");
