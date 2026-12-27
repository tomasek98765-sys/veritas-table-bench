(async()=>{
  const [rows,checks]=fixture, C=WorldCore,G=WorldGuided,assert=require("node:assert/strict");
  const names=["both","id","flips","gaps","wrong"];
  for(const [code,mode,pin,rawHash,resultHash] of checks) {
    const p=await G.select(rows,code,mode);
    assert.equal(p.settings.requests_sha256,pin);
    let s={project:p,mode,runs:names.map(name=>({name,replies:[]}))};
    const controls=["both","id"].map(k=>C.rules(p,k));
    for (const [i,c] of p.cases.entries()) {
      s=G.record(s,names.map(name=>{
        let r={...controls[+(name==="id")][i]};
        if(name!=="wrong") r.id=c.echo;
        if(name==="gaps"&&(c.variant&2)) return {outcome:"timeout",output:null};
        if(name==="flips"&&(c.variant&1)) Object.assign(r,{status:"abstain",value:null,unit:null,citations:[]});
        return {outcome:"response",output:C.canonical(r)};
      }));
    }
    const raw=await G.save(s);
    assert.equal(await C.sha(raw),rawHash);
    const check=G.evaluate(await G.restore(raw));
    assert.equal(await C.sha(C.canonical(check.runs)),resultHash);
    const left={...s,runs:s.runs.slice(0,2)},right={...s,runs:s.runs.slice(2)};
    assert.equal(await G.save(G.combine(left,right)),raw);
    assert.throws(()=>G.combine(s,left));
    assert.throws(()=>G.record(s,[]));
    assert(check.cases.every(row=>row.rows[0].id===rows[row.entry.variant&1?rows.length-1:0].id));
  }
  console.log(checks.length);
})().catch(err=>{console.error(err);process.exitCode=1;});
