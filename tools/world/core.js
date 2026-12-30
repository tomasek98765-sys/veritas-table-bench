"use strict";
// Browser peer of tools.world.engine and results. The actual CSV parser, paired
// generator and verdicts come from the same Veritas assets as the original dashboard.
const WorldCore = (() => {
  const {codes, catalog, protocol, schema, reportSchema, sample, digits, limits} = WorldData;
  const encoder = new TextEncoder();
  const bytes = s => encoder.encode(s).length;
  const tableFields = VeritasCSV.fields;
  const allOutcomes = ["response","timeout","refusal","context_limit","transport_error"];
  const practice = () => [{rule:"id"},{rule:"both"}];
  const own = (o,k) => Object.prototype.hasOwnProperty.call(o,k);
  const object = v => typeof v==="object" && v!==null && !Array.isArray(v);
  const shape = (o,ks) => object(o) && Object.keys(o).length===ks.length && ks.every(k=>own(o,k));
  const canonical = value => JSON.stringify(value,(_,v)=>{
    if (!object(v)) return v;
    const out = Object.create(null);
    for (const k of Object.keys(v).sort()) out[k]=v[k];
    return out;
  });
  const jsonl = rows => rows.map(v=>canonical(v)+"\n").join("");
  class Problem extends Error {
    static size(limit) {
      return Object.assign(new Problem("size"),{limit});
    }
    constructor(code,line=0,part=0) {
      super(code);
      this.code=code;
      this.line=line;
      this.part=part;
    }
  }
  async function sha(s) {
    let buf;
    try { buf=await WorldIntegrity.subtle.digest("SHA-256",encoder.encode(s)); }
    catch { throw new Problem("crypto"); }
    return Array.from(new Uint8Array(buf),n=>n.toString(16).padStart(2,"0")).join("");
  }
  function question(code,query) {
    return catalog[code].question.replace(/\{(id|label)\}/g,(_,key)=>query[key]);
  }
  function instructions(code,track) {
    const t=catalog[code];
    return t.instructions.replace("{track}",()=>t[track]);
  }
  function checkedRows(input) {
    if (!Array.isArray(input) || input.length<2 || input.length>limits.rows)
      throw new Problem("rowCount");
    const ids=new Set(), names=new Set();
    const rows=input.map((r,i)=>{
      if (!shape(r,tableFields)||!Object.values(r).every(VeritasScore.printable))
        throw new Problem("field",i+2);
      if (Object.values(r).some(x=>Array.from(x).length>160)||Array.from(r.id).length>64)
        throw new Problem("fieldLength",i+2);
      if (r.id.includes(" ")||/["„“”«»「」]/u.test(r.id+r.label))
        throw new Problem("selector",i+2);
      if (!/^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?$/.test(r.value))
        throw new Problem("decimal",i+2);
      const id=r.id.normalize("NFC"), name=VeritasCSV.key(r.label).normalize("NFC");
      if (ids.has(id)) throw new Problem("duplicateRow",i+2);
      if (names.has(name)) throw new Problem("repeatedLabel",i+2);
      ids.add(id);
      names.add(name);
      return {id:r.id,label:r.label,value:r.value,unit:r.unit};
    });
    if (bytes(canonical(rows))>limits.table) throw Problem.size(limits.table);
    return rows;
  }
  function csv(text,comma=false) {
    if (typeof text!=="string"||bytes(text)>limits.csv) throw Problem.size(limits.csv);
    const content=text.replace(/^\uFEFF/,""), first=content.split(/[\n\r]/,1)[0];
    const sep=Object.entries({comma:",",semicolon:";",tab:"\t"})
      .find(([,s])=>tableFields.join(s)===first);
    if (!sep) throw new Problem("header",1);
    let parsed;
    try { parsed=VeritasCSV.parse(content,sep[0]); }
    catch (e) {
      throw new Problem(["short","large"].includes(e.code)?"rowCount":"csv",e.row);
    }
    const converted=parsed.values.map(([id,label,raw,unit],i)=>{
      let value=Array.from(raw,c=>own(digits,c)?digits[c]:c).join("");
      if (comma) {
        if (value.includes(".")) throw new Problem("decimal",i+2);
        value=value.replace(/,/g,".");
      }
      return {id,label,value,unit};
    });
    return checkedRows(converted);
  }
  // Keep the entire source visible, but materialize only the selected questions.
  async function selectCases(cases,samplePairs) {
    const all=[];
    for(let i=0;i<cases.length;i+=48) all.push(...await Promise.all(
      cases.slice(i,i+48).map(async item=>({...item,group:await sha(canonical([item.doc,item.query]))}))));
    if(samplePairs===null) return all;
    if(![1,2].includes(samplePairs)) throw new Problem("selection");
    const ordered=[...all].sort((a,b)=>a.group<b.group?-1:a.group>b.group?1:0);
    const choose=status=>ordered.filter(c=>c.gold.status===status).slice(0,samplePairs);
    const pairs=new Set(choose("answer").map(c=>c.gold.pair));
    const missing=new Set(choose("unknown").map(c=>c.group));
    return all.filter(c=>pairs.has(c.gold.pair)||missing.has(c.group));
  }
  async function build(input,selected=codes,prompts="match",track="text",samplePairs=null) {
    const rows=checkedRows(input);
    if (!Array.isArray(selected)||!selected.length||selected.length!==new Set(selected).size||
        !selected.every(c=>codes.includes(c))||!["match",...codes].includes(prompts)||
        !["text","structured"].includes(track)) throw new Problem("selection");
    const languages=codes.filter(c=>selected.includes(c));
    const base=await WorldBuild.build([rows],"paired","structured",WorldData.version);
    const pairs=await selectCases(base.report.cases.filter(c=>c.lang==="en"),samplePairs);
    if(bytes(canonical(rows))*pairs.length*languages.length>limits.packet) throw Problem.size(limits.packet);
    const pending=[], unique=new Set();
    for (const item of pairs) {
      const {doc,query,group}=item;
      for (const lang of languages) {
        const text=question(lang,query), uniqueKey=lang+"\n"+text;
        if (unique.has(uniqueKey)) throw new Problem("selector");
        unique.add(uniqueKey);
        const visible={doc,lang,question:text};
        if (track==="structured") visible.query=query;
        const intro=instructions(prompts==="match"?lang:prompts,track);
        pending.push(async()=>{
          const id="w-"+(await sha(canonical([protocol,track,intro,visible,rows]))).slice(0,32);
          const prompt=intro+"\n"+canonical({document:doc,rows,questions:[{...visible,id}]})+"\n";
          const request={id,prompt_sha256:await sha(prompt),prompt};
          const pair=item.gold.pair ? lang+"-"+item.gold.pair.split("-")[1] : null;
          const gold={...item.gold,id,pair};
          return {entry:{...visible,id,query,group,gold},request};
        });
      }
    }
    const all=[];
    let size=0;
    for (let i=0;i<pending.length;i+=48) {
      const batch=await Promise.all(pending.slice(i,i+48).map(f=>f()));
      for (const {request} of batch) size+=bytes(canonical(request))+1;
      if(size>limits.packet) throw Problem.size(limits.packet);
      all.push(...batch);
    }
    all.sort((a,b)=>a.entry.id<b.entry.id?-1:a.entry.id>b.entry.id?1:0);
    const cases=all.map(v=>v.entry), requests=all.map(v=>v.request);
    if (new Set(cases.map(c=>c.id)).size!==cases.length ||
        new Set(cases.map(c=>c.group)).size!==3*(samplePairs??rows.length) ||
        cases.length!==3*(samplePairs??rows.length)*languages.length) throw new Problem("selector");
    const packet=jsonl(requests);
    if (bytes(packet)>limits.packet) throw Problem.size(limits.packet);
    const settings={protocol,rows,languages,prompts,track,requests_sha256:await sha(packet)};
    return {settings,cases,requests};
  }
  function rules(p,mode) {
    if (!["id","both"].includes(mode)) throw new Problem("workspace");
    const byId=new Map(p.settings.rows.map(r=>[r.id,r]));
    const byName=new Map(p.settings.rows.map(r=>[VeritasCSV.key(r.label),r]));
    return p.cases.map(({id,query})=>{
      const a=byId.get(query.id), b=byName.get(VeritasCSV.key(query.label));
      const no={id,status:"unknown",value:null,unit:null,citations:[]};
      if (a&&(mode==="id"||a===b)) return {id,status:"answer",value:a.value,unit:a.unit,citations:[a.id]};
      if (a&&b) return {...no,status:"conflict",citations:[a.id,b.id]};
      return no;
    });
  }
  function parseReply(r) {
    if (r.outcome!=="response") return [null,r.outcome];
    // Match the Python reader's four whitespace characters exactly, including on long replies.
    let start=0, end=r.output.length;
    while (start<end&&" \t\r\n".includes(r.output[start])) start++;
    while (end>start&&" \t\r\n".includes(r.output[end-1])) end--;
    const text=r.output.slice(start,end);
    if (!text) return [null,"empty"];
    if (/[\n\r]/.test(text)||text.startsWith("\ufeff")) return [null,"invalid_format"];
    try {
      // Validate the returned id as written. Do not repair fenced JSON or a wrong id.
      const candidate=JSON.parse(text);
      if (!shape(candidate,["id","status","value","unit","citations"])) return [null,"invalid_format"];
      const pred=VeritasScore.responses([{id:candidate.id}],text).get(candidate.id);
      if (pred.id!==r.id) return [null,"wrong_id"];
      return [pred,null];
    } catch { return [null,"invalid_format"]; }
  }
  function strictEnvelope(line,i) {
    try {
      const r=JSON.parse(line);
      if (!shape(r,["id","prompt_sha256","outcome","output"])) throw new Problem("envelope",i);
      // Valid envelopes contain no nested JSON outside the opaque output string.
      const keys=new Set();
      for (const token of line.matchAll(/"(?:[^"\\]|\\.)*"(\s*:)?/g)) {
        if (!token[1]) continue;
        const key=JSON.parse(token[0].slice(0,-token[1].length));
        if (keys.has(key)) throw new Problem("envelope",i);
        keys.add(key);
      }
      if (!allOutcomes.includes(r.outcome) ||
          (r.outcome==="response" ? typeof r.output!=="string"||/[\uD800-\uDFFF]/u.test(r.output)
            : r.output!==null)) throw new Problem("envelope",i);
      return r;
    } catch { throw new Problem("envelope",i); }
  }
  function read(p,text) {
    if (typeof text!=="string"||bytes(text)>limits.output) throw Problem.size(limits.output);
    const content=text.replace(/^\ufeff/,"");
    const lines=content.split(/\r\n?|\n/,p.cases.length+2);
    if (lines.at(-1)==="") lines.pop();
    if (lines.length!==p.cases.length) throw new Problem("count");
    let first;
    try { first=JSON.parse(lines[0]); } catch { throw new Problem("reply",1); }
    const failures=new Map();
    if (object(first)&&own(first,"prompt_sha256")) {
      const expected=new Map(p.requests.map(r=>[r.id,r.prompt_sha256])), predictions=new Map();
      const echoes=new Map(p.cases.filter(c=>c.echo).map(c=>[c.id,c.echo]));
      lines.forEach((line,i)=>{
        const r=strictEnvelope(line,i+1);
        if (!expected.has(r.id)||expected.get(r.id)!==r.prompt_sha256||predictions.has(r.id))
          throw new Problem("identity",i+1);
        const [pred,failure]=parseReply(echoes.has(r.id)?{...r,id:echoes.get(r.id)}:r);
        predictions.set(r.id,pred&&echoes.has(r.id)?{...pred,id:r.id}:pred);
        if (failure) failures.set(r.id,failure);
      });
      return {kind:"raw",predictions,failures};
    }
    if (p.cases[0].echo||content.startsWith("\ufeff")) throw new Problem("reply",1);
    try { return {kind:"predictions",predictions:VeritasScore.responses(p.cases,content),failures}; }
    catch (e) { throw new Problem(["extra","duplicate"].includes(e.code)?"identity":"reply",e.line); }
  }
  function compare(a,b) {
    const fields=[];
    if (a.status!==b.status) fields.push("status");
    else if (a.status==="answer") {
      const [x,xu]=JSON.parse(VeritasScore.amountKey(a));
      const [y,yu]=JSON.parse(VeritasScore.amountKey(b));
      if (x!==y) fields.push("value");
      if (xu!==yu) fields.push("unit");
    }
    if (a.citations.length!==b.citations.length||a.citations.some(id=>!b.citations.includes(id)))
      fields.push("citations");
    return fields;
  }
  function pairs(p,items) {
    const groups=new Map(), codes=p.settings.languages, stats=[];
    for (const c of p.cases) {
      if (!groups.has(c.group)) groups.set(c.group,new Map());
      const g=groups.get(c.group);
      if (g.has(c.lang)) throw new Problem("workspace");
      g.set(c.lang,items[c.id]);
    }
    for (const g of groups.values()) if (g.size!==codes.length) throw new Problem("workspace");
    codes.forEach((left,i)=>codes.slice(i+1).forEach(right=>{
      const m={left,right,total:groups.size,both_passed:0,left_only:0,right_only:0,both_failed:0,
        comparable:0,different:0,same_failed:0,status_changed:0,value_changed:0,
        unit_changed:0,citations_changed:0};
      for (const g of groups.values()) {
        const a=g.get(left), b=g.get(right);
        const result=a.passed?(b.passed?"both_passed":"left_only"):(b.passed?"right_only":"both_failed");
        m[result]++;
        if (a.failure||b.failure) continue;
        m.comparable++;
        const diff=compare(a.prediction,b.prediction);
        if (diff.length) {
          m.different++;
          for (const field of diff) m[field+"_changed"]++;
        } else if (!a.passed) m.same_failed++;
      }
      stats.push(m);
    }));
    return stats;
  }
  function score(p,source) {
    const records=own(source,"rule")
      ? {kind:source.rule,predictions:new Map(rules(p,source.rule).map(r=>[r.id,r])),failures:new Map()}
      : read(p,source.answers);
    return scoreRecords(p,records);
  }
  function scoreReply(p,output) {
    // A single paste has a byte limit of its own. Wrapping it in another JSON
    // document would charge users for generated field names and escaping.
    if (typeof output!=="string"||output.length>limits.output||bytes(output)>limits.output)
      throw Problem.size(limits.output);
    if (/[\uD800-\uDFFF]/u.test(output)) throw new Problem("envelope",1);
    if (p.cases.length!==1||p.requests.length!==1||p.requests[0].id!==p.cases[0].id)
      throw new Problem("identity",1);
    const id=p.requests[0].id;
    const [pred,failure]=parseReply({id,outcome:"response",output});
    return scoreRecords(p,{kind:"raw",predictions:new Map([[id,pred]]),
      failures:failure?new Map([[id,failure]]):new Map()});
  }
  function scoreRecords(p,{kind,predictions,failures}) {
    const items=Object.create(null), languages={}, summary={};
    for (const code of p.settings.languages) {
      const cases=p.cases.filter(c=>c.lang===code);
      const inputs=cases.map(({id})=>predictions.get(id)||
        {id,status:"abstain",value:null,unit:null,citations:[]});
      const run=VeritasScore.score(cases,jsonl(inputs),"world");
      const counts={...run.summary,invalid:0,decision_correct:0,citation_cases:0,grounded:0};
      for (const {id,gold} of cases) {
        const item=run.items[id], failure=failures.get(id)||null;
        const pred=predictions.get(id);
        if (failure) {
          counts.abstained--;
          counts.invalid++;
          item.errors=[failure];
        }
        if (gold.citations.length) counts.citation_cases++;
        if (pred&&pred.status===gold.status) {
          counts.decision_correct++;
          if (gold.citations.length&&gold.citations.length===pred.citations.length&&
              gold.citations.every(k=>pred.citations.includes(k))) counts.grounded++;
        }
        items[id]={...item,id,prediction:pred,failure};
      }
      languages[code]=counts;
      for (const [k,v] of Object.entries(counts)) summary[k]=(summary[k]||0)+v;
    }
    return {kind,summary,languages,pairs:pairs(p,items),items};
  }
  function report(p,sources) {
    if (!Array.isArray(sources)||sources.length>2 ||
        (!sources.every(s=>shape(s,["answers"])) && canonical(sources)!==canonical(practice())))
      throw new Problem("workspace");
    const runs=sources.map((source,i)=>{
      try { return score(p,source); }
      catch (e) { e.part=i+1; throw e; }
    });
    return {schema:reportSchema,project:p.settings,cases:p.cases,runs};
  }
  async function save(p,sources) {
    report(p,sources);
    const payload={schema,project:p.settings,sources};
    const data=canonical({...payload,sha256:await sha(canonical(payload))})+"\n";
    if (bytes(data)>limits.save) throw Problem.size(limits.save);
    return data;
  }
  async function restore(data) {
    if (typeof data!=="string"||bytes(data)>limits.save) throw Problem.size(limits.save);
    try {
      const w=JSON.parse(data);
      if (w.schema!==schema||!shape(w.project,["protocol","rows","languages","prompts","track","requests_sha256"]))
        throw new Problem("workspace");
      const {rows,languages,prompts,track}=w.project;
      const project=await build(rows,languages,prompts,track);
      if (await save(project,w.sources)!==data) throw new Problem("workspace");
      return {project,sources:w.sources};
    } catch(e) { throw new Problem(e.code==="crypto"?"crypto":"workspace"); }
  }
  return Object.freeze({bytes,canonical,jsonl,sha,shape,strictEnvelope,question,instructions,csv,build,rules,practice,
    compare,score,scoreReply,report,save,restore,Problem,standard:VeritasCSV.standard,sample});
})();
