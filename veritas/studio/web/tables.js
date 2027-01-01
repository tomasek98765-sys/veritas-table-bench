/* Table Studio. Quantities are decimal strings, represented internally as BigInt millionths. */
"use strict";
globalThis.VeritasTable = (() => {
  const {CASE,TABLE,PACKET,RESULT,check,fields,text,ids,digest,eq,canonical,ident}=VeritasFile;
  const OPS=["lookup","sum","count","maximum","minimum","mean","range"];
  const SELECTORS=["label","id","group","all","join"];
  const ANSWER="veritas-response-v1", SCALE=1000000n;
  const origins=["scripted","manual","model","recorded"];
  function units(s,result=false) {
    check(typeof s==="string" && /^-?(?:0|[1-9][0-9]{0,20})(?:\.[0-9]{1,6})?$/.test(s),"number");
    const [whole,part=""]=s.replace(/^-/,"").split(".");
    check(result || whole.length<=18,"precision");
    return (s[0]==="-"?-1n:1n)*(BigInt(whole)*SCALE+BigInt(part.padEnd(6,"0")));
  }
  function decimal(n) {
    const a=n<0n?-n:n;
    const frac=(a%SCALE).toString().padStart(6,"0").replace(/0+$/,"");
    return (n<0n?"-":"")+String(a/SCALE)+(frac?"."+frac:"");
  }
  function mean(total,length) {
    const n=BigInt(length), a=total<0n?-total:total, q=a/n, twice=(a%n)*2n;
    return (total<0n?-1n:1n)*(q+BigInt(twice>n || (twice===n && q%2n===1n)));
  }
  function day(s) {
    check(typeof s==="string" && /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(s) && !s.startsWith("0000"));
    const d=new Date(s+"T00:00:00Z");
    check(Number.isFinite(d.getTime()) && d.toISOString().slice(0,10)===s);
  }
  const inactive=(c,r)=>Boolean(c.query.as_of && r.except_on===c.query.as_of);
  function validate(c) {
    canonical(c);
    fields(c,"schema rules id query rows links allow exclude");
    check(c.schema===CASE && c.rules===TABLE,"schema");
    ident(c.id);
    const {rows,links,query:q,allow,exclude}=c;
    const dated=VeritasFile.object(q)&&Object.hasOwn(q,"as_of");
    fields(q,"op selector match proof on_missing on_conflict"+(dated?" as_of":""));
    if(dated)day(q.as_of);
    check(OPS.includes(q.op) && SELECTORS.includes(q.selector));
    if(q.selector==="all") check(q.match===null);
    else text(q.match);
    check(q.proof==="all" || (q.proof==="one" && ["lookup","maximum","minimum"].includes(q.op)));
    check(["block","report"].includes(q.on_missing) && ["block","report"].includes(q.on_conflict));
    check(Array.isArray(rows) && rows.length>0 && Array.isArray(links) && rows.length+links.length<=256,"rows");
    check(Boolean(links.length)===(q.selector==="join"),"mapping");
    for(const r of rows) {
      const exception=VeritasFile.object(r)&&Object.hasOwn(r,"except_on");
      fields(r,"id label value unit group"+(exception?" except_on":""));
      if(exception) {check(dated);day(r.except_on);}
      text(r.label);text(r.unit,64);
      if(r.group!==null)text(r.group);
      if(r.value!==null)units(r.value);
    }
    for(const r of links) {fields(r,"id key label");text(r.key);text(r.label);}
    const all=[...rows,...links].map(r=>r.id);
    ids(all);ids(exclude);
    if(allow!==null)ids(allow);
    const keys=new Set(all);
    check([...(allow??[]),...exclude].every(k=>keys.has(k)),"unknown_rule");
    check(!allow || !exclude.some(k=>allow.includes(k)),"contradiction");
    return {keys,allowed:new Set((allow??all).filter(k=>!exclude.includes(k)))};
  }
  function select(c) {
    const {links,query:q}=c,rows=c.rows.filter(r=>!inactive(c,r));
    if (q.selector==="all") return [rows,[],null];
    if (q.selector!=="join") return [rows.filter(r=>r[q.selector]===q.match),[],null];
    const map=links.filter(r=>r.label===q.match), keys=new Set(map.map(r=>r.key));
    if(keys.size>1 || links.some(r=>keys.has(r.key) && r.label!==q.match)) return [[],[],"ambiguous_key"];
    return [rows.filter(r=>keys.has(r.group)),map.map(r=>r.id),null];
  }
  function* conflicts(known) {
    for(let i=0;i<known.length;i++)for(let j=i+1;j<known.length;j++) {
      const a=known[i],b=known[j];
      if(a.n!==b.n || a.unit!==b.unit)yield [a.id,b.id];
    }
  }
  function compareIDs(a,b) {
    for (let i=0;i<Math.min(a.length,b.length);i++) if(a[i]!==b[i])return a[i]<b[i]?-1:1;
    return a.length-b.length;
  }
  async function derive(c) {
    const {allowed}=validate(c), q=c.query;
    const [rows,bridges,invalid]=select(c);
    const selected=rows.map(r=>r.id).sort();
    const known=rows.filter(r=>r.value!==null).map(r=>({...r,n:units(r.value)}));
    const missing=rows.filter(r=>r.value===null).map(r=>r.id).sort();
    let state=invalid, status="answer", value=null, unit=null, ranges=[];
    if(!state) {
      if(q.op==="count") {value=String(rows.length);unit="rows";ranges=[selected];}
      else if(q.op!=="lookup" && new Set(rows.map(r=>r.unit)).size>1) state="mixed_units";
      else if(!known.length || (missing.length && q.op!=="lookup")) {
        status="missing";
        if(q.on_missing==="block") state=rows.length?"missing_value":"no_match";
        else ranges=q.proof==="all" || !rows.length ? [selected] : missing.map(k=>[k]);
      } else if(q.op==="lookup" && known.some(r=>r.n!==known[0].n || r.unit!==known[0].unit)) {
        status="conflict";
        if(q.on_conflict==="block") state="conflicting_values";
        else ranges=q.proof==="all"?[selected]:conflicts(known);
      } else {
        const numbers=known.map(r=>r.n);
        const sum=numbers.reduce((a,b)=>a+b), min=numbers.reduce((a,b)=>a<b?a:b),
          max=numbers.reduce((a,b)=>a>b?a:b);
        const answer={sum,minimum:min,maximum:max,range:max-min,mean:mean(sum,numbers.length),lookup:numbers[0]}[q.op];
        value=decimal(answer);unit=known[0].unit;
        ranges=q.proof==="all"?[selected]:known.filter(r=>r.n===answer).map(r=>[r.id]);
      }
    }
    const groups=[];
    if(!state) {
      build: for(const range of ranges) {
        if(!range.every(k=>allowed.has(k))) continue;
        for(const id of bridges.length?bridges:[null]) {
          if(id!==null && !allowed.has(id))continue;
          groups.push((id===null?[...range]:[...range,id]).sort());
          if(groups.length>4096) {state="too_many_proofs";break build;}
        }
      }
      if(!groups.length)state="no_permitted_proof";
    }
    return {schema:"veritas-key-v1",case_sha256:await digest(c),state:state||"ready",
      status:state?null:status, value:state?null:value,unit:state?null:unit,
      groups:state?[]:groups.sort(compareIDs), selected, missing};
  }
  async function reader(c) {
    check((await derive(c)).state==="ready","blocked");
    const {rules,rows,links,query,allow,exclude}=c;
    const data={schema:PACKET,rules,rows,links,query,allow,exclude};
    return structuredClone({...data,id:"q-"+(await digest(data)).slice(0,24)});
  }
  function solution(key,n=0) {
    check(key.state==="ready" && key.groups[n],"blocked");
    return {status:key.status,value:key.value,unit:key.unit,citations:[...key.groups[n]]};
  }
  function validateReply(a) {
    fields(a,"status value unit citations");ids(a.citations);
    check(["answer","missing","conflict","abstain"].includes(a.status));
    if(a.status==="answer"){units(a.value,true);text(a.unit,64);}
    else check(a.value===null && a.unit===null);
  }
  async function response(c,answer,origin="manual") {
    check(origins.includes(origin));
    canonical(answer);
    return {schema:ANSWER,case_sha256:await digest(c),origin,answer:structuredClone(answer)};
  }
  async function score(c,record) {
    const key=await derive(c);
    fields(record,"schema case_sha256 origin answer");
    check(record.schema===ANSWER && record.case_sha256===key.case_sha256 && origins.includes(record.origin));
    const a=record.answer, issues=[], gaps=[];
    const note=(code,row=null)=>issues.push({code,step:1,row});
    let status, value_ok=null,unit_ok=null,citations_ok=null;
    if(key.state!=="ready")status="blocked";
    else if(a===null){
      status="incomplete";
      gaps.push({code:"missing_answer",step:1,row:null});
    } else {
      try { validateReply(a); } catch { note("invalid_reply"); }
      if(!issues.length) {
        value_ok=unit_ok=a.status===key.status;
        if(!value_ok)note("wrong_decision");
        else if(a.status==="answer") {
          value_ok=decimal(units(a.value,true))===key.value;
          unit_ok=a.unit===key.unit;
          if(!value_ok)note("wrong_value");
          if(!unit_ok)note("wrong_unit");
        }
        const {keys,allowed}=validate(c), cited=[...a.citations].sort();
        citations_ok=key.groups.some(g=>compareIDs(g,cited)===0);
        if(!citations_ok) {
          const off=new Set(c.rows.filter(r=>inactive(c,r)).map(r=>r.id));
          for(const k of cited) {
            if(!keys.has(k))note("unknown_citation",k);
            else if(off.has(k))note("date_exception",k);
            else if(!allowed.has(k))note("excluded_citation",k);
          }
          note(key.groups.some(g=>g.every(k=>cited.includes(k)))?"extra_citation":"insufficient_evidence");
        }
      }
      status=issues.length?"fail":"pass";
    }
    return {schema:RESULT,rules:TABLE,case_sha256:key.case_sha256,trace_sha256:await digest(record),
      origin:record.origin,mode:"replay",status,task_state:key.state,first:issues[0]??null,
      issues,gaps,value_ok,unit_ok,citations_ok};
  }
  return Object.freeze({OPS,SELECTORS,ANSWER,units,decimal,validate,inactive,derive,reader,solution,response,score});
})();
