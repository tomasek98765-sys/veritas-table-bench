// Test only the checked-in evaluator and presentation logic. All data comes from stdin.
"use strict";
const path = require("node:path");
const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");
const {data,manual} = JSON.parse(fs.readFileSync(0,"utf8"));
const code = ["../../veritas/assets/score.js","compare.js"].map(p => fs.readFileSync(path.join(__dirname,p),"utf8")).join("\n");
const api = vm.runInNewContext(code + "\nDistricts");
const {items, select, first} = api.project(data);
const saved = new Map(items.map(item => [item.id,item]));
assert.equal(saved.size,576);
let count = 0;
for (const item of items) {
  const full = api.prompt(data,item);
  assert.equal(createHash("sha256").update(full).digest("hex"), item.prompt_hash);
  assert.equal(item.question,JSON.parse(full.split("\n").at(-2)).questions[0].question);
  for (const [key,x,y] of [["year",2024,2025],["lang","cs","en"],["style","direct","excluded"]]) {
    const next = select(item, {[key]:item[key]===x ? y : x});
    assert.notEqual(item.id, next.id);
    assert.equal(item.expected.status, next.expected.status);
    assert.equal(select(next,{[key]:item[key]}),item);
    if (key === "style" && item.style === "direct") assert.ok(next.question.includes(item.question));
  }
  for(const [index,result] of item.row.entries()){
    assert.equal(result.pass,item.errors[index].length === 0);
    count++;
  }
}
for (const [index,model] of ["window","gru"].entries()) {
  const s = data.summary[model];
  const n = predicate => items.filter(c => predicate(c.row[index],c)).length;
  assert.equal(n(r => r.pass),s.counts.passed);
  assert.equal(n(r => r.masked),s.details.right_number_unit_wrong_citations);
  assert.equal(n(r => r.masked && r.source),s.wrong_rows.same_age);
  assert.equal(n(r => !r.usable),s.counts.invalid);
  assert.equal(n(r => r.unsupported),s.counts.unsupported_number);
  assert.equal(n((r,c) => r.answer && c.expected.status === "answer"),s.details.answer_value_unit);
}
assert.equal(first.id,data.first);
const answer = manual.map(([uid,text]) => {
  const result = api.judge(data,saved.get(uid),text);
  return [result.pass,result.errors];
});
process.stdout.write(JSON.stringify({count,answer}));
