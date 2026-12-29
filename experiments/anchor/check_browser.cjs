// Compare every guided record with the independent Python proof in a JS runtime.
(async()=>{
  const assert = require("node:assert/strict");
  let attempts=0, accepted=0;
  const identities=new Set(), totals={A:0,B:0,fixed:0,lost:0,new_unsafe:0,new_from_invalid:0,
    resolved_unsafe:0,resolved_to_invalid:0};
  for(const name of Object.keys(AnchorData.sessions)) {
    const [model,table,code]=name.split("/");
    const group={model,table,code};
    const view=await GuideAnchor.rebuild(group);
    const rows=view.result.cases;
    assert.equal(rows.length,12);
    assert.equal(view.anchor.path,name);
    for(const row of rows) {
      attempts+=2;
      assert(GuideAnchor.valid(row.source,table));
      const key=name+"/"+row.source;
      assert(!identities.has(key));
      identities.add(key);
      const query=new URLSearchParams();
      GuideAnchor.write(query,group,row.source);
      assert.equal(query.get("case"),row.source);
      assert.deepEqual(GuideAnchor.read(query),group);
      const [a,b]=row.items;
      totals.A+=Number(a.passed);
      totals.B+=Number(b.passed);
      totals.fixed+=Number(!a.passed&&b.passed);
      totals.lost+=Number(a.passed&&!b.passed);
      totals.new_unsafe+=Number(row.newUnsafe);
      totals.new_from_invalid+=Number(row.newUnsafe&&!!a.failure);
      totals.resolved_unsafe+=Number(row.resolvedUnsafe);
      totals.resolved_to_invalid+=Number(row.resolvedUnsafe&&!!b.failure);
    }
    accepted++;
  }
  assert.equal(identities.size,360);
  assert.deepEqual(totals,AnchorData.total);
  const target={model:"C",table:"silos",code:"en"};
  const part=AnchorData.sessions["C/silos/en"];
  for(const obj of [part.outputs[1],part,AnchorData.rows.silos[0],AnchorData.readers]) {
    const keys=obj===part?["tests","proof"]:[Array.isArray(obj)?3:obj===AnchorData.readers?"C":"label"];
    for(const key of keys) {
      const original=obj[key];
      obj[key]=original+"X";
      await assert.rejects(GuideAnchor.rebuild(target));
      obj[key]=original;
    }
  }
  const last=part.outputs[1].pop();
  await assert.rejects(GuideAnchor.rebuild(target));
  part.outputs[1].push(last);
  await GuideAnchor.rebuild(target);
  await assert.rejects(GuideAnchor.rebuild({...target,model:"constructor"}));
  assert.equal(GuideAnchor.valid("p01","silos"),false);
  assert.equal(GuideAnchor.valid("s13","silos"),false);
  console.log(JSON.stringify({attempts,accepted,totals}));
})().catch(err=>{console.error(err);process.exitCode=1;});
