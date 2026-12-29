(async()=>{
  const {rows,checks=[],reduced=[]}=fixture;
  const C=WorldCore,G=WorldGuided,T=WorldTrial,assert=require("node:assert/strict");
  function details(result) {
    return result.cases.map(row=>({
      id:row.entry.id,transition:({leftOnly:"lost",rightOnly:"fixed"})[row.group]||row.group,
      new_unsafe:row.newUnsafe,resolved_unsafe:row.resolvedUnsafe,
      sides:row.items.map(({passed,errors},i)=>({passed,errors,patterns:row.patterns[i]}))
    }));
  }
  for(const {code,mode,replies,pin,check,retest} of checks) {
    let state=await T.design(rows,code,mode,["",WorldData.reminders[code]],[],"private");
    assert.equal(state.project.settings.requests_sha256,pin);
    for(const entries of replies) state=G.record(state,entries);
    const raw=await G.save(state);
    assert.equal(await C.sha(raw),check.raw);
    const restored=await G.restore(raw);
    assert.equal(await G.save(restored),raw);
    const result=G.evaluate(restored);
    assert.equal(await C.sha(C.canonical(result.runs)),check.verdicts);
    assert.equal(await C.sha(C.canonical(details(result))),check.details);
    const rerun=await T.retest({state:restored,result},0);
    assert.equal(await C.sha(await G.save(rerun)),retest);
    assert.throws(()=>G.combine(restored,restored));
  }
  for(const [text,verdicts] of reduced) {
    const s=await G.restore(text);
    assert.equal(await G.save(s),text);
    assert.equal(s.trial.targets.length,1);
    assert(!text.includes("private-reply"));
    assert.equal(await C.sha(C.canonical(G.evaluate(s).runs)),verdicts);
    const tampered=JSON.parse(text);
    tampered.targets=[];
    delete tampered.sha256;
    await assert.rejects(G.restore(C.canonical({...tampered,sha256:await C.sha(C.canonical(tampered))})+"\n"));
  }
  const ordinary=await G.select(rows,"cs","quick");
  for(const notes of [["x","x"],["{qid}",ordinary.cases[0].id],[" "],["{qid}{qid}"],
                     ["💬".repeat(801)],["x\r\ny"],["\u202e"],[],["a",9],["a","b","c"]])
    await assert.rejects(T.design(rows,"cs","quick",notes));
  console.log(checks.length+reduced.length);
})().catch(err=>{console.error(err);process.exitCode=1;});
