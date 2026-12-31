/* Private projects carry inputs and raw submissions. Verdicts are always re-computed. */
"use strict";
globalThis.VeritasProject=(()=>{
  const {check,fields,eq,canonical,parse,MAX_BYTES,LEDGER,CASE}=VeritasFile;
  const T=VeritasTable,V=VeritasVariants;
  const schema="veritas-table-project-v1", mapped="veritas-table-project-v2";
  const size=s=>new TextEncoder().encode(s).length;
  function sample() {
    return {schema:CASE,rules:VeritasFile.TABLE,id:"task",rows:[
      {id:"P1",label:"Aloe",value:"490",unit:"CZK",group:"A"},
      {id:"P2",label:"Aloe",value:"490",unit:"CZK",group:"A"},
      {id:"K8",label:"Aloe XL",value:"690",unit:"CZK",group:"B"},
      {id:"H7",label:"Mint",value:null,unit:"CZK",group:"B"}],
      links:[],query:{op:"lookup",selector:"label",match:"Aloe",proof:"one",
        on_missing:"report",on_conflict:"report"},allow:null,exclude:["P1"]};
  }
  function manual(raw) {
    check(typeof raw==="string" && size(raw)<=65536);
    try {return parse(raw);} catch {return {};}
  }
  function create(task,mapping=task.links,excluded=[]) {
    check(Array.isArray(mapping));
    VeritasFile.ids(excluded);
    T.validate(task);
    if(task.links.length)check(eq(mapping,task.links));
    else if(mapping.length)T.validate({...task,query:{...task.query,selector:"join",match:"check"},links:mapping});
    const base={schema,task,mapping,records:[],parent:null,variant:null};
    if(!excluded.length)return base;
    const known=new Set(mapping.map(r=>r.id));
    check(!task.links.length&&excluded.every(id=>known.has(id)));
    return {...base,schema:mapped,mapping_exclude:excluded};
  }
  // An inactive mapping is private. Remember which rows were barred even if
  // the user switches between a permit list and a ban list while editing.
  function revise(project,task) {
    const {mapping}=project;
    if(task.links.length) {
      if(!project.task.links.length) {
        const barred=new Set(project.mapping_exclude??[]);
        task=task.allow===null?
          {...task,exclude:[...task.exclude,...barred]}:
          {...task,allow:task.allow.filter(k=>!barred.has(k))};
      }
      return create(task,mapping);
    }
    if(!project.task.links.length)return create(task,mapping,project.mapping_exclude);
    const {allowed}=T.validate(project.task);
    return create(task,mapping,mapping.map(r=>r.id).filter(k=>!allowed.has(k)));
  }
  async function restore(obj) {
    if(obj.schema===CASE)return create(obj);
    const detached=obj.schema===mapped;
    fields(obj,"schema task mapping records parent variant"+(detached?" mapping_exclude":""));
    check((detached||obj.schema===schema) && Array.isArray(obj.records) && obj.records.length<=32);
    check(create(obj.task,obj.mapping,obj.mapping_exclude).schema===obj.schema);
    if(obj.variant!==null) {
      check(eq(await V.verify(obj.parent,obj.variant),obj.task));
    } else check(obj.parent===null);
    for(const entry of obj.records) {
      fields(entry,"response raw");
      if(entry.raw!==null)check(entry.response.origin==="manual"&&eq(entry.response.answer,manual(entry.raw)));
      check(size(canonical(entry.response))<=69632);
      await T.score(obj.task,entry.response);
    }
    return structuredClone(obj);
  }
  async function add(project,response,raw=null) {
    check(project.records.length<32,"full");
    await T.score(project.task,response);
    check(size(canonical(response))<=69632);
    const out={...project,records:[...project.records,{response,raw}]};
    check(size(canonical(out))+256<MAX_BYTES);
    return out;
  }
  async function vary(project,recipe) {
    const variant=await V.variant(project.task,recipe);
    return {...revise(project,variant.task),parent:project.task,variant};
  }
  function summary(reports) {
    const counts={pass:0,fail:0,incomplete:0,blocked:0};
    const rows=reports.map((r,i)=>{
      const flags=r.rules===LEDGER?
        {attempts:r.attempts,writes:r.successful,state_ok:r.state_ok,tool_errors:r.tool_errors.length}:
        {value_ok:r.value_ok,unit_ok:r.unit_ok,citations_ok:r.citations_ok,task_state:r.task_state};
      counts[r.status]++;
      return {index:i+1,rule:r.rules,origin:r.origin,mode:r.mode,status:r.status,
        first:r.first?.code??null,step:r.first?.step??null,issues:r.issues.length,gaps:r.gaps.length,...flags};
    });
    return {schema:"veritas-summary-v1",total:rows.length,scored:counts.pass+counts.fail,counts,rows};
  }
  return Object.freeze({schema,mapped,sample,manual,create,revise,restore,add,vary,summary});
})();
