"use strict";
// Four independently delivered prompts per selector. Only the routing key changes
// when the wording or row order changes. The model must echo the same visible ID.
const WorldRobust=(()=>{
  const C=WorldCore;
  const modes=["stress","stress-six","stress-all"];
  const fail=()=>{throw new C.Problem("testDamaged");};
  async function expand(base) {
    const {languages,rows}=base.settings, code=languages[0];
    if(C.bytes(C.canonical(rows))*base.cases.length*4>WorldData.limits.packet)
      throw C.Problem.size(WorldData.limits.packet);
    const intro=C.instructions(code,"text"), seen=new Set(), work=[];
    for (const c of base.cases) {
      const echo="r-"+c.id.slice(2,12);
      if (seen.has(echo)||c.variant!==undefined) fail();
      seen.add(echo);
      const alt=WorldData.alternate[code].replace(/\{(id|label)\}/g,(_,k)=>c.query[k]);
      if (alt===c.question) fail();
      for (let variant=0;variant<4;variant++) work.push(async()=>{
        const question=variant&2?alt:c.question;
        const q={doc:c.doc,lang:code,id:echo,question};
        const body={document:c.doc,questions:[q],rows:variant&1?[...rows].reverse():rows};
        const prompt=intro+"\n"+C.canonical(body)+"\n";
        const prompt_sha256=await C.sha(prompt), id="v-"+prompt_sha256.slice(0,32);
        const suffix="/"+variant, pair=c.gold.pair;
        const gold={...c.gold,id,pair:pair?pair+suffix:null};
        return {entry:{...c,question,id,gold,echo,selector:c.group,variant,group:c.group+suffix},
                request:{id,prompt_sha256,prompt}};
      });
    }
    const all=[];
    let size=0;
    for(let i=0;i<work.length;i+=40) {
      const batch=await Promise.all(work.slice(i,i+40).map(fn=>fn()));
      for(const {request} of batch) size+=C.bytes(C.canonical(request))+1;
      if(size>WorldData.limits.packet) throw C.Problem.size(WorldData.limits.packet);
      all.push(...batch);
    }
    all.sort((a,b)=>a.entry.id<b.entry.id?-1:1);
    const cases=all.map(v=>v.entry), requests=all.map(v=>v.request);
    if(new Set(cases.map(c=>c.id)).size!==cases.length) fail();
    const full=C.jsonl(requests);
    if(C.bytes(full)>WorldData.limits.packet) throw C.Problem.size(WorldData.limits.packet);
    return {cases,requests,settings:{...base.settings,requests_sha256:await C.sha(full)}};
  }
  function summarize(cases,items) {
    const grouped=new Map();
    for(const c of cases) {
      if(!grouped.has(c.selector)) grouped.set(c.selector,[]);
      const row=grouped.get(c.selector);
      if(row[c.variant]||!(c.variant>=0&&c.variant<4)||!items[c.id]) fail();
      row[c.variant]=items[c.id];
    }
    const stats={groups:grouped.size,all_passed:0,none_passed:0,mixed:0};
    for (const row of grouped.values()) {
      if (row.filter(Boolean).length!==4) fail();
      const n=row.filter(i=>i.passed).length;
      stats[n===4?"all_passed":n===0?"none_passed":"mixed"]++;
    }
    for (const [axis,pairs] of [["order",[[0,1],[2,3]]],["wording",[[0,2],[1,3]]]]) {
      const s={total:2*grouped.size,losses:0,gains:0,comparable:0,changed:0};
      for (const row of grouped.values()) for (const [left,right] of pairs) {
        const a=row[left],b=row[right];
        if(a.passed&&!b.passed) s.losses++;
        if(!a.passed&&b.passed) s.gains++;
        if(a.failure||b.failure) continue;
        s.comparable++;
        if(C.compare(a.prediction,b.prediction).length) s.changed++;
      }
      stats[axis]=s;
    }
    return stats;
  }
  return Object.freeze({modes,expand,summarize});
})();
