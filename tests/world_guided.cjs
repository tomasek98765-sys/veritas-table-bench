// Run after tools.world.portable.core(), with Python-computed fingerprints.
(async()=>{
  const assert=require("node:assert/strict");
  const C=WorldCore,G=WorldGuided,M=WorldColumns;
  const source=M.columns(fixture.csv),rows=M.mapped(source,fixture.cols,"°C",true);
  assert.deepEqual(rows.map(x=>x.id),["071","71","089"]);
  assert.throws(()=>M.mapped(source,["Kód","Kód","Změna"],"C",true));
  assert.throws(()=>M.columns(fixture.csv.replace("Private","KÓD")));
  assert.throws(()=>M.columns(fixture.csv.replace("Private","ko\u0301d")));
  assert.throws(()=>M.columns(fixture.csv.replace("071","0\"1")));
  assert.throws(()=>M.columns("a,b,c;d;e\n1,a,2;x;y\n2,b,3;w;z"));
  assert.equal(M.columns("a,b,c;d;e\n1,a,2;x;y\n2,b,3;w;z","comma").header[1],"b");
  assert.deepEqual(M.mapped(M.columns(C.sample),["id","label","value","unit"]),C.csv(C.sample));
  let previous=null;
  for (const [lang,mode,fileHash,reportHash] of fixture.cases) {
    const p=await G.select(rows,lang,mode);
    let state={project:p,mode,runs:[{name:"PRIVATE_NAME",replies:[]},{name:"PRIVATE_NAME",replies:[]}]};
    const a=C.rules(p,"both"),b=C.rules(p,"id");
    const enter=reply=>({outcome:"response",output:C.canonical(reply)});
    for(let i=0;i<a.length;i++) {
      const bad=i===0?{outcome:"timeout",output:null}:i===1?{outcome:"response",output:"line 1\nline 2"}:enter(b[i]);
      assert.throws(()=>G.evaluate(state));
      const before=await G.save(state);
      assert.throws(()=>G.record(state,[enter(a[i]),{outcome:"timeout",output:"bad"}]));
      assert.equal(await G.save(state),before);
      state=G.record(await G.restore(before),[enter(a[i]),bad]);
    }
    const raw=await G.save(state);
    assert(!raw.includes("DO_NOT_SEND"));
    assert.equal(await C.sha(raw),fileHash);
    await assert.rejects(G.restore(raw.replace("PRIVATE_NAME","forged")));
    const checked=G.evaluate(await G.restore(raw));
    assert.equal(await C.sha(C.canonical(checked.runs)),reportHash);
    const [one,two]=state.runs.map(r=>({...state,runs:[r]}));
    assert.equal(await G.save(G.combine(one,two)),raw);
    if (previous) assert.throws(()=>G.combine(one,previous));
    previous=one;
  }
  console.log(fixture.cases.length);
})().catch(err=>{console.error(err);process.exitCode=1;});
