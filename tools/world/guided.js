"use strict";
// The Python peer in veritas.world.guided rebuilds and checks exactly these bytes.
const WorldGuided=(()=>{
  const C=WorldCore;
  const v1="veritas-guided-test-v1",v2="veritas-guided-test-v2",maxReaders=5;
  const bad=()=>{throw new C.Problem("testDamaged");};
  const modes=["quick","six","all",...WorldRobust.modes];

  async function select(rows,language,mode) {
    if (!modes.includes(mode)||!WorldData.codes.includes(language)) bad();
    if(WorldRobust.modes.includes(mode))
      return WorldRobust.expand(await select(rows,language,mode==="stress"?"quick":mode.slice(7)));
    const p=await C.build(rows,[language]);
    if (mode==="all") return p;
    const n=mode==="quick"?1:2;
    const ordered=[...p.cases].sort((a,b)=>a.group<b.group?-1:a.group>b.group?1:0);
    const choose=status=>ordered.filter(c=>c.gold.status===status).slice(0,n);
    const pairs=new Set(choose("answer").map(c=>c.gold.pair));
    const missing=new Set(choose("unknown").map(c=>c.id));
    const cases=p.cases.filter(c=>pairs.has(c.gold.pair)||missing.has(c.id));
    const keep=new Set(cases.map(c=>c.id));
    if (keep.size!==3*n) bad();
    const requests=p.requests.filter(r=>keep.has(r.id));
    const settings={...p.settings,requests_sha256:await C.sha(C.jsonl(requests))};
    return {settings,cases,requests};
  }

  function source(project,run,complete=false) {
    if (!C.shape(run,["name","replies"])) bad();
    const {name,replies}=run;
    if (name!==""&&(!VeritasScore.printable(name)||Array.from(name).length>60))
      throw new C.Problem("nameError");
    const rows=project.requests;
    if (!Array.isArray(replies)||replies.length>rows.length||
        (complete&&replies.length!==rows.length)) bad();
    let size=0;
    const answers=replies.map((row,i)=>{
      if (!C.shape(row,["id","prompt_sha256","outcome","output"])||
          row.id!==rows[i].id||row.prompt_sha256!==rows[i].prompt_sha256) bad();
      const line=C.canonical(row);
      size+=C.bytes(line)+1;
      if (size>WorldData.limits.output) throw C.Problem.size(WorldData.limits.output);
      C.strictEnvelope(line,i+1);
      return line+"\n";
    }).join("");
    return {answers};
  }

  function validate(state,complete=false) {
    const {project,mode,runs}=state;
    if (!modes.includes(mode)||!Array.isArray(runs)||runs.length<1||runs.length>maxReaders) bad();
    if(state.trial&&(state.trial.arms.length!==runs.length||runs.some(r=>r?.name!==runs[0]?.name))) bad();
    if(WorldRobust.modes.includes(mode)!==(project.cases[0].variant!==undefined)) bad();
    return runs.map((r,i)=>{
      try { return source(state.trial?.arms[i]||project,r,complete); }
      catch(e) { e.part=i+1; throw e; }
    });
  }

  function record(state,entries) {
    // Atomically accept a question. An error on side B must not consume side A.
    if (!Array.isArray(entries)||entries.length!==state.runs.length) bad();
    const next=Math.min(...state.runs.map(r=>r.replies.length));
    const runs=state.runs.map((r,i)=>{
      if (r.replies.length>next&&entries[i]===null) return r;
      if (r.replies.length!==next) bad();
      const request=(state.trial?.arms[i]||state.project).requests[r.replies.length];
      if (!request||!C.shape(entries[i],["outcome","output"])) bad();
      const row={...entries[i],id:request.id,prompt_sha256:request.prompt_sha256};
      return {...r,replies:[...r.replies,row]};
    });
    const updated={...state,runs};
    validate(updated);
    return updated;
  }

  async function save(state) {
    validate(state);
    const schema=WorldRobust.modes.includes(state.mode)||state.runs.length>2?v2:v1;
    const payload=state.trial?WorldTrial.payload(state):{schema,mode:state.mode,project:state.project.settings,runs:state.runs};
    const data=C.canonical({...payload,sha256:await C.sha(C.canonical(payload))})+"\n";
    if (C.bytes(data)>WorldData.limits.save) throw C.Problem.size(WorldData.limits.save);
    return data;
  }

  async function restore(data) {
    if (typeof data!=="string"||C.bytes(data)>WorldData.limits.save) throw C.Problem.size(WorldData.limits.save);
    try {
      const w=JSON.parse(data);
      if(w.schema===WorldTrial.schema) return await WorldTrial.restore(w,data);
      if (![v1,v2].includes(w.schema)||!Array.isArray(w.project.languages)||w.project.languages.length!==1) bad();
      const project=await select(w.project.rows,w.project.languages[0],w.mode);
      const state={project,mode:w.mode,runs:w.runs};
      if (await save(state)!==data) bad();
      return state;
    } catch(e) {
      if (e.code==="crypto") throw e;
      bad();
    }
  }

  function combine(first,second) {
    const n=first.project.cases.length;
    if (first.trial||second.trial||first.runs.length+second.runs.length>maxReaders||
        [first,second].some(v=>v.runs.some(run=>run.replies.length!==n))||
        C.canonical(first.project.settings)!==C.canonical(second.project.settings)||
        C.jsonl(first.project.requests)!==C.jsonl(second.project.requests)) throw new C.Problem("testMismatch");
    const joined={...first,runs:[...first.runs,...second.runs]};
    validate(joined,true);
    return joined;
  }

  function evaluate(state) {
    const sources=validate(state,true);
    const scored={runs:sources.map((source,i)=>C.score(state.trial?.arms[i]||state.project,source))};
    if(WorldRobust.modes.includes(state.mode)) for(const run of scored.runs)
      run.stability=WorldRobust.summarize(state.project.cases,run.items);
    const changes={bothPass:0,leftOnly:0,rightOnly:0,bothFail:0,different:0};
    const cases=state.project.cases.map((c,index)=>{
      const items=scored.runs.map(r=>r.items[c.id]);
      const [a,b]=items;
      let group="",different=false;
      if (items.length>2) {
        const n=items.filter(i=>i.passed).length;
        group=n===items.length?"allPass":n===0?"allFail":"mixedPass";
        different=items.slice(1).some(x=>a.failure||x.failure?a.failure!==x.failure:C.compare(a.prediction,x.prediction).length);
        changes[group]=(changes[group]||0)+1;
        if(different) changes.different++;
      } else if (b) {
        group=a.passed?(b.passed?"bothPass":"leftOnly"):(b.passed?"rightOnly":"bothFail");
        changes[group]++;
        different=!!(a.failure||b.failure?a.failure!==b.failure:C.compare(a.prediction,b.prediction).length);
        if (different) changes.different++;
      }
      const row={entry:c,index,items,group,different};
      if(c.variant!==undefined) row.rows=c.variant&1?[...state.project.settings.rows].reverse():state.project.settings.rows;
      if(state.project.settings.rows) {
        Object.assign(row,WorldTrial.classify(row,row.rows||state.project.settings.rows,state.runs));
        if(state.trial) row.target=state.trial.targets.includes(c.id);
      }
      return row;
    });
    return {runs:scored.runs,cases,changes};
  }
  return Object.freeze({select,validate,record,save,restore,combine,evaluate,maxReaders});
})();
