// Test the real archive in the browser's evaluation engine without rendering a page.
(async()=>{
  const assert=require("node:assert/strict");
  const P=recordedTrials(PlacesData,"places","Places-72",()=>["Aurora","Clayton","Ward"]);
  assert.deepEqual(PlacesData.order,["S","M","L"]);
  assert.deepEqual(PlacesData.tables,["aurora","clayton","ward"]);
  assert.deepEqual(PlacesData.ties,{aurora:"a12",clayton:"c12",ward:"w05"});
  const cases={}, tests={};
  for (const key of Object.keys(PlacesData.sessions)) {
    const [model,table,code]=key.split("/");
    const group={model,table,code};
    const view=await P.rebuild(group);
    assert.equal(view.anchor.title,"Places-72");
    assert.equal(view.anchor.kind,"places");
    assert.equal(view.anchor.path,key);
    tests[key]=await WorldCore.sha(await WorldGuided.save(view.state));
    for (const row of view.result.cases) {
      const id=row.source, name=key+"/"+id;
      assert(P.valid(id,table));
      assert(!GuideAnchor.valid(id,table));
      assert(!Object.hasOwn(cases,name));
      const q=new URLSearchParams();
      P.write(q,group,id);
      assert.equal(q.get("case"),id);
      assert.deepEqual(P.read(q),group);
      const gold=row.entry.gold;
      const evidence=PlacesData.rows[table].filter(r=>gold.citations.includes(r.id));
      assert.equal(gold.status==="conflict"&&evidence.length===2&&evidence[0].value===evidence[1].value,
                   PlacesData.ties[table]===id);
      cases[name]=[row.entry.id,...row.items.map(i=>i.passed),row.newUnsafe,row.resolvedUnsafe];
    }
  }
  assert.equal(Object.keys(cases).length,216);
  const target={model:"S",table:"aurora",code:"en"};
  const part=PlacesData.sessions["S/aurora/en"];
  for (const [obj,k] of [[part.outputs[0],0],[part.outputs[1],11],[part,"tests"],[part,"proof"],
                          [PlacesData.rows.aurora[1],"label"],[PlacesData.readers,"S"]]) {
    const before=obj[k];
    obj[k]=before+"X";
    await assert.rejects(P.rebuild(target));
    obj[k]=before;
  }
  for(const [k,v] of [["model","constructor"],["model","A"],["table","ferries"],["code","ar"]]) {
    await assert.rejects(P.rebuild({...target,[k]:v}));
  }
  for(const id of ["w05","a00","a13","a1","a12/","a12\n","__proto__","constructor"]) {
    assert(!P.valid(id,"aurora"));
  }
  assert(!P.valid("a12","adrian"));
  await P.rebuild(target);
  process.stdout.write(JSON.stringify({cases,tests}));
})().catch(err=>{console.error(err);process.exitCode=1;});
