"use strict";
// A report carries evidence and raw answers. Scores are always recomputed.
const VeritasArchive = (() => {
  const csv=VeritasCSV, score=VeritasScore;
  const object=value=>value!==null && typeof value==="object" && !Array.isArray(value);
  const own=(obj,k)=>Object.prototype.hasOwnProperty.call(obj,k);
  function requireValue(condition,code) {
    if (!condition) throw new csv.Problem(code);
  }

  function parse(text) {
    // JSON.parse validates syntax but accepts duplicate members. Inspect keys
    // inside each object separately, including equivalent escaped spellings.
    const source=text.replace(/^\uFEFF/,"");
    const stack=[];
    for (let i=0;i<source.length;i++) {
      const c=source[i];
      if (c==='"') {
        const start=i;
        for (i++;i<source.length && source[i]!=='"';i++) if (source[i]==="\\") i++;
        let next=i+1;
        while (next<source.length && /\s/u.test(source[next])) next++;
        if (source[next]===":") {
          const keys=stack[stack.length-1];
          requireValue(keys,"json");
          const key=JSON.parse(source.slice(start,i+1));
          requireValue(!keys.has(key),"duplicate");
          keys.add(key);
        }
      } else if (c==="{" || c==="[") {
        requireValue(stack.length<48,"json");
        stack.push(c==="{" ? new Set() : null);
      } else if (c==="}" || c==="]") {
        stack.pop();
      }
    }
    return JSON.parse(source,(key,value)=>{
      requireValue(!/\p{Cs}/u.test(key) &&
        !(typeof value==="string" && /\p{Cs}/u.test(value)) &&
        !(typeof value==="number" && !Number.isFinite(value)),"json");
      return value;
    });
  }

  function save(data,selection) {
    const {version,suite_sha256,track,source,documents,cases,runs}=data;
    const changes=runs.slice(1).map(entry=>{
      const diff={base:runs[0].name,candidate:entry.name,fixed:[],regressed:[],new_unsafe:[],resolved_unsafe:[]};
      for (const {id,gold} of cases) {
        const a=runs[0].items[id], b=entry.items[id];
        if (a.passed!==b.passed) diff[b.passed ? "fixed" : "regressed"].push(id);
        if (gold.status!=="answer") {
          const before=a.prediction.status==="answer", after=b.prediction.status==="answer";
          if (before!==after) diff[after ? "new_unsafe" : "resolved_unsafe"].push(id);
        }
      }
      return diff;
    });
    return {version,suite_sha256,track,source,documents,cases,runs,changes,
      title:data.title || "",selection};
  }

  async function generated(saved,version) {
    requireValue(saved.source==="csv","original");
    requireValue(!saved.cases.some(c=>c && typeof c.id==="string" && c.id.startsWith("w")),"original");
    const names=Object.keys(saved.documents).sort();
    requireValue(names.length>0 && names.length<=20,"original");
    const langs=new Set(saved.cases.map(c=>c && c.lang));
    requireValue(langs.size>0 && [...langs].every(v=>v==="cs" || v==="en"),"evidence");
    const tables=names.map((name,i)=>{
      requireValue(name===csv.docName(names.length,i),"original");
      const rows=saved.documents[name];
      requireValue(Array.isArray(rows) && rows.length>=2 && rows.length<=1666,"evidence");
      const values=rows.map(row=>{
        requireValue(object(row) && Object.keys(row).length===4 && csv.fields.every(k=>own(row,k)),"evidence");
        return csv.fields.map(k=>row[k]);
      });
      return csv.select({header:csv.fields,values},csv.fields,false);
    });
    // The prefix selects the generator. open() still verifies all evidence.
    const paired=typeof saved.cases[0]?.id==="string" && saved.cases[0].id.startsWith("b");
    const lang=langs.size===2 ? (paired ? "paired" : "both") : [...langs][0];
    requireValue(tables.reduce((n,t)=>n+t.length,0)*3*langs.size===saved.cases.length,"evidence");
    return (await VeritasBuild.build(tables,lang,saved.track==="structured" ? "structured" : "text",version)).report;
  }

  function rescore(entry,cases,seen) {
    requireValue(object(entry) && score.printable(entry.name) && !seen.has(entry.name),"names");
    seen.add(entry.name);
    const items=entry.items;
    requireValue(object(items) && Object.keys(items).length===cases.length,"runs");
    const predictions=cases.map(({id})=>{
      const item=items[id];
      requireValue(own(items,id) && object(item) && object(item.prediction) && item.prediction.id===id,"runs");
      return JSON.stringify(item.prediction);
    });
    try { return score.score(cases,predictions.join("\n"),entry.name); }
    catch { throw new csv.Problem("runs"); }
  }

  async function open(text,available,versions) {
    let saved;
    try { saved=parse(text); }
    catch (e) { throw new csv.Problem(e.code==="duplicate" ? "duplicate" : "json"); }
    requireValue(object(saved) && versions.includes(saved.version),"version");
    const {track,source,suite_sha256:hash}=saved;
    requireValue(["text","structured","external"].includes(track) && ["csv","pdf"].includes(source),"metadata");
    requireValue(typeof hash==="string" && /^[0-9a-f]{64}$/.test(hash) && object(saved.documents) &&
      Array.isArray(saved.cases) && saved.cases.length && Array.isArray(saved.runs) && saved.runs.length,"full");
    const version=versions[versions.length-1];
    const original=available.find(data=>data.suite_sha256===hash && data.source===source);
    const reference=original || await generated(saved,version);
    const same=(a,b)=>VeritasBuild.canonical(a)===VeritasBuild.canonical(b);
    requireValue(reference.suite_sha256===hash && same(reference.documents,saved.documents) &&
      same(reference.cases,saved.cases),"evidence");
    const {documents,cases}=reference, seen=new Set();
    const runs=saved.runs.map(entry=>rescore(entry,cases,seen));
    const report={version,suite_sha256:hash,track,source,documents,cases,runs,demo:false};
    const pick=object(saved.selection) ? saved.selection : {};
    const valid=i=>Number.isInteger(i) && i>=0 && i<runs.length;
    const selection={run:valid(pick.run) ? pick.run : 0,base:valid(pick.base) ? pick.base : 0,
      id:cases.some(c=>c.id===pick.id) ? pick.id : null};
    const title=score.printable(saved.title) && saved.title.length<=60 ? saved.title : "";
    return {report,selection,title,index:VeritasBuild.crossReferences(documents,cases)};
  }

  return Object.freeze({save,open});
})();
