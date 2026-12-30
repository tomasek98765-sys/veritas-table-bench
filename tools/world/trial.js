"use strict";
// This explicit protocol keeps edited prompts out of historical comparisons.
// It uses the original selectors, strict scoring and stable visible question IDs.
const WorldTrial=(()=>{
  const C=WorldCore,schema="veritas-prompt-trial-v1";
  const bad=()=>{throw new C.Problem("testDamaged");};
  const invalid=()=>{throw new C.Problem("trialInvalid");};
  function block(c) {
    return c.gold.pair?"pair/"+c.gold.pair.split("/")[0]:"single/"+(c.selector||c.group);
  }
  function selected(base,targets) {
    if(!Array.isArray(targets)||targets.length>base.cases.length) bad();
    if(!targets.length) return base.cases;
    const ids=new Set(targets),focus=base.cases.filter(c=>ids.has(c.id));
    if(C.canonical(focus.map(c=>c.id))!==C.canonical(targets)) bad();
    const groups=new Set(focus.map(block));
    return base.cases.filter(c=>groups.has(block(c)));
  }
  async function arm(base,cases,note) {
    const ids=new Set(cases.map(c=>c.id));
    const source=base.requests.filter(r=>ids.has(r.id));
    const requests=note?[]:source;
    const edit=async(r,i)=>{
      const extra=note.replace("{qid}",()=>cases[i].echo||r.id);
      const start=r.prompt.lastIndexOf("\n",r.prompt.length-2)+1;
      const prompt=r.prompt.slice(0,start)+extra+"\n"+r.prompt.slice(start);
      return {id:r.id,prompt,prompt_sha256:await C.sha(prompt)};
    };
    if(note) {
      let size=0;
      for(let offset=0;offset<source.length;offset+=32) {
        const batch=await Promise.all(source.slice(offset,offset+32).map((r,i)=>edit(r,i+offset)));
        for(const row of batch) size+=C.bytes(C.canonical(row))+1;
        if(size>WorldData.limits.packet) throw C.Problem.size(WorldData.limits.packet);
        requests.push(...batch);
      }
    }
    const packet=C.jsonl(requests);
    if(C.bytes(packet)>WorldData.limits.packet) throw C.Problem.size(WorldData.limits.packet);
    return {cases,requests,settings:{...base.settings,requests_sha256:await C.sha(packet)}};
  }
  async function design(rows,code,mode,notes,targets=[],name="") {
    if(!Array.isArray(notes)||![1,2].includes(notes.length)) invalid();
    for(const s of notes) if(typeof s!=="string"||Array.from(s).length>800||
        s.split("{qid}").length>2||s.startsWith("\n")||s.endsWith("\n")||
        (s!==""&&!VeritasScore.printable(s.replaceAll("\n"," ")))) invalid();
    const base=await WorldGuided.select(rows,code,mode);
    const cases=selected(base,targets);
    const arms=await Promise.all(notes.map(s=>arm(base,cases,s)));
    if(arms.length===2&&arms[0].requests.some((r,i)=>r.prompt_sha256===arms[1].requests[i].prompt_sha256))
      invalid();
    const pins=arms.map(p=>p.settings.requests_sha256);
    const sha=await C.sha(C.canonical({schema,arms:pins,targets}));
    const project={...arms[0],settings:{...base.settings,requests_sha256:sha}};
    const state={project,mode,runs:arms.map(()=>({name,replies:[]})),
      trial:{arms,notes:[...notes],targets:[...targets]}};
    WorldGuided.validate(state);
    return state;
  }
  function payload(state) {
    const {arms,notes,targets}=state.trial;
    return {schema,project:state.project.settings,mode:state.mode,notes,targets,
      arms:arms.map(a=>a.settings.requests_sha256),runs:state.runs};
  }
  async function restore(obj,text) {
    if(!Array.isArray(obj.project.languages)||obj.project.languages.length!==1) bad();
    const state=await design(obj.project.rows,obj.project.languages[0],obj.mode,obj.notes,obj.targets);
    state.runs=obj.runs;
    if(await WorldGuided.save(state)!==text) bad();
    return state;
  }
  function failures(view,i) {
    if(view.study||!view.result.runs[i]) bad();
    return view.result.cases.filter(r=>!r.items[i].passed).map(r=>r.entry.id);
  }
  async function retest(view,i) {
    const {project,mode,trial}=view.state;
    const targets=failures(view,i);
    if(!targets.length) bad();
    return design(project.settings.rows,project.settings.languages[0],mode,[trial?.notes[i]||""],targets);
  }
  // Inspect a rejected ID only after the original parser validated the whole schema.
  function patterns(c,rows,item,capture) {
    if(item.failure&&item.failure!=="wrong_id") return [];
    const p=item.failure?JSON.parse(capture.output):item.prediction;
    const visible=c.echo||c.id, keys=[], byId=new Map(rows.map(x=>[x.id,x]));
    if(item.failure==="wrong_id"&&byId.has(p.id)) keys.push("rowInId");
    if(p.citations.includes(visible)&&!byId.has(visible)) keys.push("questionInCitations");
    if(item.failure) return keys;
    const g=c.gold,required=new Set(g.citations),wrong=p.citations.filter(x=>!required.has(x));
    if(wrong.some(x=>!byId.has(x)&&x!==visible)) keys.push("absentRow");
    if(wrong.some(x=>byId.has(x))) {
      keys.push("unrelatedRow");
      if(g.status==="answer"&&p.status==="answer"&&!item.errors.some(x=>x==="wrong_unit"||x==="wrong_value")
         &&wrong.some(x=>byId.has(x)&&VeritasScore.amountKey(p)===VeritasScore.amountKey(byId.get(x))))
        keys.push("sameAmount");
    }
    if(g.status==="conflict"&&p.status==="conflict"&&p.citations.filter(x=>required.has(x)).length===1)
      keys.push("halfConflict");
    if(g.status!=="answer"&&p.status==="answer") keys.push("unsupported");
    return keys;
  }
  function classify(row,rows,runs) {
    const tags=row.items.map((item,i)=>patterns(row.entry,rows,item,runs[i].replies[row.index]));
    const out={patterns:tags};
    if(tags.length===2) {
      const [a,b]=tags.map(x=>x.includes("unsupported"));
      out.newUnsafe=b&&!a;
      out.resolvedUnsafe=a&&!b;
    }
    return out;
  }
  return Object.freeze({design,schema,payload,restore,selected,failures,retest,patterns,classify});
})();
