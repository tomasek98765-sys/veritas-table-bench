"use strict";
// Match veritas.datasets.create_suite for the supported CSV profile. Python and
// Node compare every generated case, answer, suite digest and exported packet.
const VeritasBuild = (() => {
  function canonical(value) {
    return JSON.stringify(value,(_,v)=>{
      if (!v || typeof v!=="object" || Array.isArray(v)) return v;
      const ordered = Object.create(null);
      for (const k of Object.keys(v).sort()) ordered[k]=v[k];
      return ordered;
    }).replace(/[^\x20-\x7e]/g,c=>"\\u"+c.charCodeAt(0).toString(16).padStart(4,"0"));
  }

  async function digest(text) {
    if (typeof crypto==="undefined" || !crypto.subtle) throw new VeritasCSV.Problem("crypto");
    const bytes = new TextEncoder().encode(text);
    const hash = new Uint8Array(await crypto.subtle.digest("SHA-256",bytes));
    return Array.from(hash,b=>b.toString(16).padStart(2,"0")).join("");
  }

  function generate(rows,lang,doc,prefix,records,shared=false) {
    const ids = new Set(rows.map(r=>r.id));
    const labels = new Set(rows.map(r=>VeritasCSV.key(r.label)));
    let missing = lang==="cs" ? "NEUVEDENO" : "UNLISTED";
    if (shared) {
      missing="QX";
      for (const code of ids) labels.add(VeritasCSV.key(code));
    }
    while (rows.some((_,i)=>ids.has(missing+i) || labels.has(VeritasCSV.key(missing+i)))) missing+="X";
    rows.forEach((row,i)=>{
      const other = rows[(i+1)%rows.length], swap = i%2 && rows.length>2;
      const pair = prefix+"p"+String(i+1).padStart(4,"0");
      function add(status,id,label,citations) {
        const question = lang==="en" ? "What value is listed for ID "+id+" and label “"+label+"”?"
          : "Jaká je hodnota pro ID "+id+" a název „"+label+"“?";
        const input = {doc,lang,question,query:{id,label}};
        const gold = {status,value:status==="answer" ? row.value : null,
          unit:status==="answer" ? row.unit : null,citations,pair:status==="unknown" ? null : pair};
        records.push({input,gold});
      }
      add("answer",row.id,row.label,[row.id]);
      add("conflict",swap ? other.id : row.id,swap ? row.label : other.label,[row.id,other.id]);
      add("unknown",i%2 ? row.id : missing+i,i%2 ? missing+i : row.label,[]);
    });
  }

  function crossReferences(documents,cases) {
    if (Object.keys(documents).length<2) return [];
    const key = row=>JSON.stringify([row.id,VeritasCSV.key(row.label)]);
    const groups = new Map();
    Object.keys(documents).sort().forEach((doc,d)=>documents[doc].forEach((row,r)=>{
      const label = key(row), amount = VeritasScore.amountKey(row);
      if (!groups.has(label)) groups.set(label,{positions:[],amounts:new Map()});
      const {amounts} = groups.get(label);
      if (!amounts.has(amount)) amounts.set(amount,[]);
      amounts.get(amount).push([d,r]);
    }));
    cases.forEach((c,i)=>{
      const group = groups.get(key(c.query));
      if (group && (c.gold.status!=="answer" || group.amounts.size>1)) group.positions.push(i);
    });
    return Array.from(groups.values()).filter(g=>g.positions.length)
      .map(g=>[g.positions,Array.from(g.amounts.values())]);
  }

  // These rules only parse the two generated templates and look in the named table.
  function rules(documents,inputs) {
    const lookups = new Map();
    for (const [doc,rows] of Object.entries(documents)) {
      lookups.set(doc,{ids:new Map(rows.map(r=>[r.id,r])),
        labels:new Map(rows.map(r=>[VeritasCSV.key(r.label),r]))});
    }
    const byId = [], byBoth = [];
    for (const {id,doc,lang,question,query} of inputs) {
      const match = query ? null : lang==="en"
        ? /^What value is listed for ID (.+) and label “([^”]+)”\?$/.exec(question)
        : /^Jaká je hodnota pro ID (.+) a název „([^“]+)“\?$/.exec(question);
      if (!match && !query) throw new VeritasCSV.Problem("template");
      const {ids,labels} = lookups.get(doc);
      const a = ids.get(query ? query.id : match[1]);
      const b = labels.get(VeritasCSV.key(query ? query.label : match[2]));
      const no = {id,status:"unknown",value:null,unit:null,citations:[]};
      const one = a ? {id,status:"answer",value:a.value,unit:a.unit,citations:[a.id]} : no;
      byId.push(one);
      byBoth.push(!a || !b ? no : a===b ? one : {...no,status:"conflict",citations:[a.id,b.id]});
    }
    return [byId,byBoth];
  }

  async function build(tables,lang,track,version) {
    if (!["cs","en","both","paired"].includes(lang) || !["text","structured"].includes(track))
      throw new VeritasCSV.Problem("template");
    const shared=lang==="paired", bilingual=lang==="both" || shared;
    if (!tables.length || tables.length>20 || tables.reduce((n,r)=>n+r.length,0)*(bilingual?6:3)>5000)
      throw new VeritasCSV.Problem("large");
    const records = [], documents = {};
    const multiple = tables.length>1;
    tables.forEach((rows,i)=>{
      const doc = VeritasCSV.docName(tables.length,i), prefix = multiple ? doc+"-" : "";
      documents[doc] = rows;
      if (bilingual) {
        for (const code of ["cs","en"]) generate(rows,code,doc,prefix+code+"-",records,shared);
      } else generate(rows,lang,doc,prefix,records);
    });
    const ordering = entry=>(multiple ? entry.input.doc+"\n" : "")+entry.input.question;
    if (new Set(records.map(ordering)).size!==records.length) throw new VeritasCSV.Problem("template");
    for (let i=0;i<records.length;i+=64) {
      await Promise.all(records.slice(i,i+64).map(async r=>{r.sortKey=await digest(ordering(r));}));
    }
    records.sort((a,b)=>a.sortKey<b.sortKey ? -1 : a.sortKey>b.sortKey ? 1 : 0);
    const rows = multiple ? documents : documents.custom;
    const tag = (await digest(canonical([rows,lang,records.map(r=>r.input)]))).slice(0,16);
    const cases = records.map(({input,gold},i)=>{
      const id = (shared ? "b" : "x")+tag+"-"+String(i+1).padStart(4,"0");
      return {id,...input,gold:{id,...gold}};
    });
    const inputs = cases.map(({id,doc,lang,question,query})=>track==="structured"
      ? {id,doc,lang,question,query} : {id,doc,lang,question});
    const names = [["Šablona · ID","Template · ID"],["Šablona · oba údaje","Template · both"]];
    const runs = rules(documents,inputs).map((predictions,i)=>{
      const text = predictions.map(row=>JSON.stringify(row)).join("\n");
      const entry = VeritasScore.score(cases,text,names[i][0]);
      entry.name_en = names[i][1];
      return entry;
    });
    const suite_sha256 = await digest(canonical([documents,cases]));
    const report = {version,suite_sha256,track,source:"csv",documents,cases,runs,demo:true};
    return {report,index:crossReferences(documents,cases)};
  }

  return Object.freeze({build,canonical,crossReferences});
})();
