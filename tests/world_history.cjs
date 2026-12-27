(async()=>{
  const [raw,expected]=fixture,G=WorldGuided,I=GuideInsights,H=GuideStore,C=WorldCore;
  const assert=require("node:assert/strict");
  const state=await G.restore(raw);
  const view={state,result:G.evaluate(state)};
  const key="veritas-table-bench.history.v1";
  const values=new Map([["language","de"]]);
  let writes=0,locked=false,disabled=false;
  global.window={localStorage:{
    getItem:k=>{assert.equal(k,key);if(disabled) throw Error();return values.get(k)??null;},
    setItem:(k,v)=>{assert.equal(k,key);if(locked) throw Error();writes++;values.set(k,v);},
    removeItem:k=>{assert.equal(k,key);if(locked) throw Error();writes++;values.delete(k);}
  }};
  const hash=state.project.settings.requests_sha256;
  const entries=view.result.runs.map((r,i)=>{
    const counts=I.measure(view,i);
    assert.deepEqual(counts,expected.runs[i].scores);
    for(const k of I.metrics)
      assert.equal(view.result.cases.filter(row=>I.flags(row,i)[k]).length,counts[k][0],k);
    const groups=I.byVariant(view.result.cases);
    for(const k of ["order","wording"]) {
      const pairs=r.stability[k];
      const changed=view.result.cases.filter(row=>I.flip(row,groups,k,i));
      assert.equal(changed.length,pairs.gains+pairs.losses);
    }
    return H.create(" series ",hash,counts,100+i);
  });
  assert.equal(writes,0);
  assert.deepEqual(H.read(),{entries:[],temporary:false});
  assert.equal(writes,0);
  assert.equal(entries[0].series,"series");
  assert.equal(H.group(entries[0]),H.group(entries[1]));
  for(const other of [{series:"renamed"},{prompt:"a".repeat(64)}])
    assert.notEqual(H.group(entries[0]),H.group({...entries[0],...other}));
  const content=H.encode(entries);
  assert.deepEqual(H.parse(content),entries);
  assert.equal(H.add(entries).temporary,false);
  assert.deepEqual(H.add(entries.slice(1)).entries,entries);
  assert.equal(values.get(key),content);
  assert.equal(content.includes("PRIVATE_"),false);
  for (const bad of [content.trim(),content.replace('"entries":','"entries":[],"entries":'),
      content.replace("[12,12]","[13,12]")," ".repeat(H.limit+1),C.canonical({})])
    assert.throws(()=>H.parse(bad));
  for (const series of ["","   ",null,"a\nb","X".repeat(49),"\u202eabc"])
    assert.throws(()=>H.create(series,hash,entries[0].scores,40));
  for(const invalid of [{table:"text"},{at:-1},{at:1.5},{at:1e15},{at:true},{series:" "},{prompt:"b"},
      {scores:{...entries[0].scores,exact:[1.5,12]}},{scores:{...entries[0].scores,unsafe:[4,9]}},
      {scores:{...entries[0].scores,formatErrors:[1,12]}}])
    assert.throws(()=>H.add([{...entries[0],...invalid}]));
  // A forged backup with twice as many questions must not draw a false trend
  // or replace the genuine history, even if its own score ratios are valid.
  for(const [k,value] of [["grounded",3],["exact",3]]) {
    const scores=entries[0].scores;
    assert.throws(()=>H.create("series",hash,{...scores,[k]:[value,scores[k][1]]},201));
  }
  const bigger=Object.fromEntries(Object.entries(entries[0].scores).map(([k,p])=>[k,p.map(n=>n*2)]));
  const large=H.create("series",hash,bigger,200);
  assert.deepEqual(H.parse(H.encode([large])),[large]);
  assert.throws(()=>H.add([large]));
  assert.throws(()=>H.encode([entries[0],{...large,series:"other"}]));
  assert.equal(values.get(key),content);
  const ownTest=H.create("series","a".repeat(64),bigger,200);
  assert.equal(H.parse(H.encode([entries[0],ownTest])).length,2);
  assert.throws(()=>H.add([{...entries[0],scores:entries[1].scores}]));
  assert.throws(()=>H.add(Array.from({length:251},(_,at)=>({...entries[0],at}))));
  assert.equal(values.get(key),content);
  locked=true;
  assert.throws(()=>H.remove(entries[0]));
  assert.throws(()=>H.remove(null));
  assert.equal(values.get(key),content);
  locked=false;
  assert.deepEqual(H.remove(entries[0]).entries,entries.slice(1));
  assert.throws(()=>H.remove(entries[0]));
  values.set(key,"damaged");
  assert.throws(()=>H.read());
  assert.throws(()=>H.add(entries));
  assert.equal(values.get(key),"damaged");
  H.remove(null);
  assert.deepEqual([...values],[["language","de"]]);
  disabled=true;
  assert.equal(H.read().temporary,true);
  assert.deepEqual(H.add(entries),{entries,temporary:true});
  assert.equal(H.encode(H.read().entries),content);
  H.remove(null);
  assert.deepEqual([...values],[["language","de"]]);
  console.log("OK");
})().catch(err=>{console.error(err);process.exitCode=1;});
