"use strict";
// This check matches selectors in a document. It cannot certify a translation.
const VeritasLanguages=(()=>{
  function alignment(cases) {
    const groups=new Map();
    cases.forEach((c,i)=>{
      const key=JSON.stringify([c.doc,c.query.id,VeritasCSV.key(c.query.label)]);
      if (!groups.has(key)) groups.set(key,[]);
      groups.get(key).push(i);
    });
    const pairs=[];
    let unmatched=0,ambiguous=0;
    for (const indices of groups.values()) {
      if (indices.every(i=>cases[i].lang===cases[indices[0]].lang)) unmatched+=indices.length;
      else if (indices.length!==2) ambiguous+=indices.length;
      else pairs.push(cases[indices[0]].lang==="cs" ? indices : indices.reverse());
    }
    return [pairs,unmatched,ambiguous];
  }

  function differences(a,b) {
    const fields=[];
    if (a.status!==b.status) fields.push("status");
    else if (a.status==="answer") {
      const [x,xUnit]=JSON.parse(VeritasScore.amountKey(a));
      const [y,yUnit]=JSON.parse(VeritasScore.amountKey(b));
      if (x!==y) fields.push("value");
      if (xUnit!==yUnit) fields.push("unit");
    }
    const ids=new Set(a.citations);
    if (ids.size!==b.citations.length || b.citations.some(id=>!ids.has(id))) fields.push("citations");
    return fields;
  }

  function analyze(cases,run,index,details=true,baseline=null) {
    const counts={both_passed:0,cs_only:0,en_only:0,both_failed:0,different:0,
      same_failed:0,unsafe_only_cs:0,unsafe_only_en:0,
      status_changed:0,value_changed:0,unit_changed:0,citations_changed:0};
    const byCase=new Map();
    const changed=new Uint8Array(index[0].length);
    const delta={new_differences:0,resolved_differences:0,persistent_differences:0};
    for (const [position,[i,j]] of index[0].entries()) {
      const cs=cases[i],en=cases[j],left=run.items[cs.id],right=run.items[en.id];
      const a=left.prediction,b=right.prediction;
      const outcome=left.passed ? (right.passed ? "both_passed" : "cs_only")
        : (right.passed ? "en_only" : "both_failed");
      const changes=differences(a,b);
      changed[position]=Number(changes.length>0);
      let transition=null;
      if (baseline) {
        if (baseline[position])
          transition=changes.length ? "persistent_differences" : "resolved_differences";
        else if (changes.length) transition="new_differences";
        if (transition) delta[transition]++;
      }
      counts[outcome]++;
      if (changes.length) counts.different++;
      else if (outcome==="both_failed") counts.same_failed++;
      for (const field of changes) counts[field+"_changed"]++;
      let unsafeOnly=null;
      if (cs.gold.status!=="answer" && (a.status==="answer")!==(b.status==="answer")) {
        unsafeOnly=a.status==="answer" ? "cs" : "en";
        counts["unsafe_only_"+unsafeOnly]++;
      }
      if (details) {
        byCase.set(cs,{other:en,outcome,changes,unsafeOnly,transition});
        byCase.set(en,{other:cs,outcome,changes,unsafeOnly,transition});
      }
    }
    return {counts,byCase,changed,delta};
  }

  function aggregate(data,index) {
    const {version,source,track,cases}=data;
    let baseline=null;
    const changes=[];
    const runs=data.runs.map((r,i)=>{
      const name="run-"+(i+1), result=analyze(cases,r,index,false,baseline);
      if (i===0) baseline=result.changed;
      else changes.push({base:"run-1",candidate:name,...result.delta});
      return {name,...result.counts};
    });
    return {schema:"veritas-languages-v1",version,source,track,total:cases.length,
      aligned:index[0].length,unmatched_cases:index[1],ambiguous_cases:index[2],runs,changes};
  }

  return Object.freeze({alignment,analyze,aggregate});
})();
