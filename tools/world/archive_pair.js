"use strict";
// These views can only read an entire registered pair. They never share state
// or a submission format with the editable guide.
function archivedPair(study) {
  const {cases,models,modelOrder}=RecordingData;
  const keys=modelOrder.filter(k=>models[k].study===study);
  const items=Object.values(cases).sort((a,b)=>a.item.id<b.item.id?-1:1);
  if (!["matched","constrained"].includes(study)||keys.length!==2||items.length!==48)
    throw new WorldCore.Problem("generic");
  const project={settings:{languages:["cs","en"]},requests:items.map(c=>c.request),
    cases:items.map(c=>({...c.item,selector:WorldCore.canonical([c.topic,c.item.query]),
      group:[c.topic,c.style,c.item.gold.status].join("/")}))};
  const runs=keys.map(key=>({name:models[key].name,replies:items.map(c=>({
    id:c.request.id,prompt_sha256:c.request.prompt_sha256,outcome:"response",output:c.replies[key].output
  }))}));
  const state={project,runs,mode:"all"};
  const result=WorldGuided.evaluate(state);
  for (const row of result.cases) {
    const sample=items[row.index];
    row.source=sample.item.group;
    row.rows=JSON.parse(sample.request.prompt.trimEnd().split("\n").at(-1)).rows;
    row.items.forEach((v,i)=>{
      const original=sample.replies[keys[i]];
      if (v.passed!==original.passed||v.failure!==original.failure||
          JSON.stringify(v.errors)!==JSON.stringify(original.errors)) throw new WorldCore.Problem("generic");
    });
  }
  return {state,result,study,keys};
}
