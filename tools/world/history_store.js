"use strict";
// The only storage boundary for scores. No raw cases, workspace, generated
// prompt, reply, URL or model name crosses it. Series labels are supplied by
// the user expressly for this purpose. Read only when the panel is opened.
const GuideStore=(()=>{
  const key="veritas-table-bench.history.v1",schema="veritas-score-history-v1";
  const limit=256*1024,maximum=250;
  const fail=()=>{throw new WorldCore.Problem("historyInvalid");};
  const identity=entry=>WorldCore.canonical([entry.series,entry.prompt,entry.at]);
  const group=entry=>WorldCore.canonical([entry.series,entry.prompt]);
  function validLabel(value) {
    return typeof value==="string"&&value!==""&&value===value.trim().normalize("NFC")&&
      Array.from(value).length<=48&&VeritasScore.printable(value);
  }
  function check(entry) {
    if(!WorldCore.shape(entry,["series","prompt","at","scores"])||
        !validLabel(entry.series)||typeof entry.prompt!=="string"||!/^[a-f0-9]{64}$/.test(entry.prompt)||
        !Number.isSafeInteger(entry.at)||entry.at<0||entry.at>253402300799999||
        !WorldCore.shape(entry.scores,GuideInsights.metrics)) fail();
    const m=entry.scores;
    for(const k of GuideInsights.metrics) {
      const pair=m[k];
      if(!Array.isArray(pair)||pair.length!==2||!pair.every(Number.isSafeInteger)||
          pair[0]<0||pair[1]<pair[0]) fail();
    }
    const n=m.exact[1], a=n/3;
    if(n<3||n>480||n%3||n>120&&n%12) fail();
    for(const k of GuideInsights.metrics) {
      const expected=k==="rightNumber"?a:k==="unsafe"||k==="grounded"?2*a:n;
      if(m[k][1]!==expected) fail();
    }
    // Only the answerable third can be grounded yet have a wrong value
    // or unit. Only the unknown third can pass with no required citation.
    if(m.exact[0]>m.decisions[0]||m.grounded[0]>m.decisions[0]||
       Math.abs(m.exact[0]-m.grounded[0])>a||
       m.rightNumber[0]+m.grounded[0]>m.decisions[0]||
       m.grounded[0]+m.citationsOff[0]+m.invalid[0]>n||
       m.decisions[0]>m.grounded[0]+m.citationsOff[0]+a||
       m.formatErrors[0]>m.invalid[0]||m.rightNumber[0]>m.citationsOff[0]||
       m.rightNumber[0]+m.exact[0]>m.decisions[0]||
       m.invalid[0]+m.decisions[0]+m.unsafe[0]>n||
       m.citationsOff[0]+m.exact[0]+m.invalid[0]>n) fail();
    return entry;
  }
  function create(series,prompt,scores,at) {
    if(typeof series!=="string") fail();
    return check({series:series.trim().normalize("NFC"),prompt,scores,at});
  }
  function merge(old,added) {
    if(!Array.isArray(old)||!Array.isArray(added)||old.length>maximum||added.length>maximum) fail();
    const all=new Map(),lengths=new Map();
    for(const entry of [...old,...added]) {
      const id=identity(check(entry));
      // Never compute a change in counts over different denominators.
      // A packet digest fixes the number of questions across all labels.
      const total=entry.scores.exact[1];
      if(lengths.has(entry.prompt)&&lengths.get(entry.prompt)!==total) fail();
      lengths.set(entry.prompt,total);
      if(all.has(id)&&WorldCore.canonical(all.get(id))!==WorldCore.canonical(entry)) fail();
      all.set(id,entry);
    }
    if(all.size>maximum) throw new WorldCore.Problem("historyError");
    return [...all.values()].sort((a,b)=>a.at-b.at);
  }
  function encode(entries) {
    const data=WorldCore.canonical({schema,entries:merge([],entries)})+"\n";
    if(WorldCore.bytes(data)>limit) fail();
    return data;
  }
  function parse(data) {
    if(typeof data!=="string"||WorldCore.bytes(data)>limit) fail();
    let value;
    try {value=JSON.parse(data);} catch {fail();}
    if(!WorldCore.shape(value,["entries","schema"])||value.schema!==schema) fail();
    const entries=merge([],value.entries);
    // Exact backup bytes also exclude duplicate fields and silently rewritten scores.
    if(encode(entries)!==data) fail();
    return entries;
  }
  let transient=null;
  function read() {
    if(transient!==null) return {entries:parse(transient),temporary:true};
    let value;
    try {value=window.localStorage.getItem(key);}
    catch {transient=encode([]);return {entries:[],temporary:true};}
    return {entries:value===null?[]:parse(value),temporary:false};
  }
  function write(entries) {
    const data=encode(entries);
    if(transient!==null) transient=data;
    else {
      try {
        if(entries.length) window.localStorage.setItem(key,data);
        else window.localStorage.removeItem(key);
      } catch {
        // A read-only profile may still expose earlier records. Never claim
        // deletion or replace those with a hidden, divergent temporary history.
        if(!entries.length||read().entries.length) throw new WorldCore.Problem("historyError");
        transient=data;
      }
    }
    return read();
  }
  function add(entries) { return write(merge(read().entries,entries)); }
  function remove(entry) {
    if(!entry) return write([]);
    const current=read().entries;
    const match=current.find(e=>identity(e)===identity(entry));
    if(!match||WorldCore.canonical(match)!==WorldCore.canonical(entry)) fail();
    return write(current.filter(e=>e!==match));
  }
  return Object.freeze({limit,create,encode,parse,group,read,add,remove});
})();
