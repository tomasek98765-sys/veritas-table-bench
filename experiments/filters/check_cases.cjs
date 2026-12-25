// Verify all view pairs, word-order pairs, citations and raw prompts, without a DOM.
"use strict";
const fs = require("node:fs");
const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");
const P = require("./pairs.js");
const data = JSON.parse(fs.readFileSync(0,"utf8"));
const read = name => JSON.parse(fs.readFileSync(__dirname + "/../" + name + "/results.json","utf8"));
const seen = new Set();
let replies = 0, pairs = 0, malformed = 0;
for (const order of [false,true]) {
  const saved = read(order ? "order" : "filters");
  for (const language of ["en","cs"]) {
    for (const kind of (order ? P.conditions : P.contrasts)) {
      const group = P.pairs(data,order,language,kind);
      assert.equal(group.length,!order && kind === "control" ? 27 : 54);
      for (const reader of Object.keys(saved.results)) {
        const totals = saved.results[reader].by_language[language];
        const pin = order ? totals.by_condition[kind] : totals.by_contrast[kind];
        const expected = {both:pin.both,neither:pin.neither,loss:order ? pin.name_only : pin.loss,
          gain:order ? pin.code_only : pin.gain,left:(order ? pin.name : pin.first).passed,
          right:(order ? pin.code : pin.second).passed,total:group.length};
        assert.deepEqual(P.count(group,reader),expected);
      }
      for (const p of group) {
        ++pairs;
        const {left:a,right:b} = p;
        assert.deepEqual(a.card.query,b.card.query);
        if (order) {
          assert.equal(a.card,b.card);
          assert.notEqual(a.prompt.question,b.prompt.question);
          assert.deepEqual([...a.prompt.question].sort(),[...b.prompt.question].sort());
        } else {
          assert.equal(a.prompt.question,b.prompt.question);
          assert.notEqual(a.card.missing,b.card.missing);
          const x = P.table(data,a.card), y = P.table(data,b.card);
          assert.equal(x.filter((r,i) => r !== y[i]).length,1);
        }
        for (const side of [a,b]) {
          const {card,prompt} = side;
          assert.equal(seen.has(prompt.id),false);
          seen.add(prompt.id);
          const original = P.promptText(data,side);
          assert.equal(createHash("sha256").update(original).digest("hex"),prompt.sha);
          const packet = JSON.parse(original.split("\n").at(-2));
          assert.equal(packet.rows.length,54);
          const byId = packet.rows.find(r => r.id === card.query.id);
          const byName = packet.rows.find(r => r.label === card.query.label);
          const status = !byId || !byName ? "unknown" : byId===byName ? "answer" : "conflict";
          assert.equal(card.expected.status,status);
          if (status==="answer") assert.equal(card.expected.value,byId.value);
          assert.deepEqual(card.expected.citations,status==="unknown" ? [] :
            status==="answer" ? [byId.id] : [byId.id,byName.id]);
          for (const {raw,error} of Object.values(prompt.replies)) {
            ++replies;
            if (error === "malformed_json") {
              assert.throws(() => JSON.parse(raw),SyntaxError);
              ++malformed;
              continue;
            }
            const result = JSON.parse(raw);
            assert.equal(result.id,prompt.id);
            if (!error) {
              assert.deepEqual({...result,citations:result.citations.slice().sort()},
                {...card.expected,id:prompt.id,citations:card.expected.citations.slice().sort()});
            } else if (error==="unsupported") {
              assert.equal(result.status,"answer");
              assert.notEqual(status,"answer");
            } else {
              assert.equal(error,"duplicate_"+result.status);
              assert.equal(result.citations.length,2);
              assert.equal(result.citations[0],result.citations[1]);
              if (result.status==="unknown") assert.equal(status,"unknown");
            }
          }
        }
      }
    }
  }
}
assert.deepEqual([pairs,seen.size,replies,malformed],[1134,2268,7560,12]);
console.log(JSON.stringify({pairs,requests:seen.size,replies,malformed}));
