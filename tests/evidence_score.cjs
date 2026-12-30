"use strict";
// The harness receives only generated test data via stdin and never evaluates user input.
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const root=path.join(__dirname,"..");
const code=["veritas/assets/score.js","tools/world/evidence_score.js"]
  .map(name=>fs.readFileSync(path.join(root,name),"utf8")).join("\n");
const score=vm.runInNewContext(code+"\nEvidenceScore;",Object.create(null),{timeout:5000});
const tests=JSON.parse(fs.readFileSync(0,"utf8"));
let count=0;
for(const [key,inputs] of tests) {
  for(const [text,expected] of inputs) {
    if (expected===null) assert.throws(()=>score.check(key,text),undefined,key.id+" accepted malformed input");
    else {
      const row=JSON.parse(JSON.stringify(score.check(key,text)));
      assert.deepStrictEqual(row,expected,key.id+" differed for "+text.slice(0,128));
    }
    count++;
  }
}
process.stdout.write(String(count)+"\n");
