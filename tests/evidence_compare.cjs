"use strict";
// Run only the trusted, checked-in implementation. Input and expected answers are data.
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const code=["veritas/assets/score.js","tools/world/evidence_score.js"]
  .map(name=>fs.readFileSync(path.join(__dirname,"..",name),"utf8")).join("\n");
const score=vm.runInNewContext(code+"\nEvidenceScore;",Object.create(null),{timeout:5000});
const tests=JSON.parse(fs.readFileSync(0,"utf8"));
let count=0;
for (const [key,checks] of tests) {
  const valid=checks[0][0][0];
  const before=JSON.stringify(key);
  assert.throws(()=>score.compare({...key,state:"no_rule"},[valid,valid]),/blocked/);
  assert.throws(()=>score.compare(key,[valid]),/two replies/);
  for (const bad of [valid+valid,valid+"\n"+valid,valid.replace("{",'{"id":"other",'),
    valid.replace("{",'{"i\\u0064":"other",'),valid+" ".repeat(16384),"\uFEFF\uFEFF"+valid,"[]","null","{",null]) {
    const pair=score.compare(key,[bad,valid]);
    assert.equal(pair.outcome,"invalid");
    assert.equal(pair.difference,null);
    assert.ok(pair.replies[1].result);
  }
  for (const [pair,expected,diff,graded] of checks) {
    const actual=JSON.parse(JSON.stringify(score.compare(key,pair)));
    assert.equal(actual.outcome,expected,key.id);
    assert.deepStrictEqual(actual.difference,diff,key.id);
    assert.deepStrictEqual(actual.replies.map(r=>r.result),graded,key.id);
    count++;
  }
  assert.equal(JSON.stringify(key),before);
}
process.stdout.write(String(count)+"\n");
