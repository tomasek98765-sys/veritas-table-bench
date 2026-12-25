"use strict";
// Read only the passive data block. Do not execute code from the generated HTML.
const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const b = require("./cases.js");
const data = JSON.parse(fs.readFileSync(0, "utf8"));
const idx = b.organize(data);
const readers = ["window", "gru", "both"];
assert.equal(idx.addresses.size, 48);
assert.equal(idx.pilot.size, 576);
assert.equal(idx.paired.size, 384);

let graded = 0, choices = 0, nav = 0;
const seen = new Set();
function checkReply(q, reader) {
  const {p,passed,repeated} = b.verdict(q,reader);
  assert.deepEqual(Object.keys(p).sort(), ["citations","id","status","unit","value"]);
  assert.equal(p.id,q.id);
  const target = idx.addresses.get(q.target);
  const cite = [...p.citations].sort().join("/");
  const lookup = q.status === "answer";
  assert.equal(q.doc,target.doc);
  assert.equal(repeated, p.citations.length !== new Set(p.citations).size);
  assert.equal(passed, p.status === q.status && cite === [...q.expected].sort().join("/") &&
    p.value === (lookup ? target.value:null) && p.unit === (lookup ? "people":null));
  assert.equal(crypto.createHash("sha256").update(b.prompt(data,q)).digest("hex"), q.digest);
  assert(!seen.has(reader + q.id));
  seen.add(reader + q.id);
  graded++;
}
for (const reader of readers) for (const lang of ["cs","en"]) for (const status of ["answer","conflict"]) {
  for (const mode of ["move","cells"]) {
    const moving = mode === "move";
    for (const kind of (moving?["source","selectors"]:["direct","year","column"])) {
      const items = b.options(idx,mode,lang,status,kind);
      assert.equal(items.length,48);
      const scores = b.score(items,mode,reader);
      const results = data[mode].score.results[reader];
      if (moving) {
        const s = results.paired[[kind,lang,status].join("_")];
        assert.deepEqual(scores,{n:48,before:s.before.passed,after:s.after.passed,both:s.both,
          beforeOnly:s.before_only,afterOnly:s.after_only,neither:s.neither});
      } else {
        const s = results.subsets[[lang,kind,status].join("_")];
        assert.deepEqual(scores,{n:48,direct:s.exact});
      }
      const changed = [];
      items.forEach((c,i)=>{
        const q=moving ? c.before:c;
        assert.equal(q.target,idx.cells[i].id);
        assert.equal(q.status,status);
        assert.equal(q.lang,lang);
        checkReply(q,reader);
        if(moving) {
          checkReply(c.after,reader);
          const base = data.cells.records[q.old];
          assert.equal(c.after.old,q.old);
          assert.deepEqual(c.after.expected,q.expected);
          assert.equal(c.before.side,"before");
          assert.equal(c.after.side,"after");
          assert(q.text.endsWith(" "+base.text));
          assert.equal(c.after.text,base.text+" "+q.text.slice(0,-base.text.length-1));
          if(c.before.answers[reader][1]!==c.after.answers[reader][1]) changed.push(i);
        } else if(!q.answers[reader][1]) changed.push(i);
      });
      items.forEach((_,i)=>{
        const j=changed.find(x=>x>i) ?? changed.find(x=>x<i) ?? -1;
        assert.equal(b.next(items,mode,reader,i),j);
        nav++;
      });
    }
  }
}
const all = new Set();
for (const [k,v] of Object.entries(data.move.score.overlap)) {
  assert.equal(idx.groups[k].length,v);
  for (const q of idx.groups[k]) {
    const w=q.answers.window[1],g=q.answers.gru[1];
    assert.equal(w,k==="both"||k==="window_only");
    assert.equal(g,k==="both"||k==="gru_only");
    assert(!all.has(q.id)); all.add(q.id);
  }
}
assert.equal(all.size,768);
assert.equal(idx.groups.split.length,28);
assert.deepEqual(new Set(idx.groups.split.map(q=>q.id)),
  new Set([...idx.groups.window_only,...idx.groups.gru_only].map(q=>q.id)));
for (const c of idx.cells) for(const r of idx.cells) {
  if(c.doc !== r.doc) {
    assert.throws(()=>b.choice(idx,c.id,r.id), /this table/);
    continue;
  }
  const axes = [r.year!==c.year,r.group!==c.group];
  const what = ["same","year","column","both"][Number(axes[0])+2*Number(axes[1])];
  assert.deepEqual(b.choice(idx,c.id,r.id),
    {right:r.id===c.id,matches:r.value===c.value,difference:what});
  choices++;
}
for(const [id,diff] of [["B028","column"],["B007","year"],["B036","same"],["B008","both"]]) {
  const c=b.choice(idx,"B036",id);
  assert.equal(c.difference,diff); assert.equal(c.matches,id!=="B008");
}
assert.deepEqual([graded,choices,nav],[4032,192,2880]);
process.stdout.write(JSON.stringify({graded,choices,nav})+"\n");
