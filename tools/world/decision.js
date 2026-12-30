"use strict";
// Descriptive summaries only. Use complete sessions re-scored by WorldGuided.
// Keep this independent of rendering, routing, historical score proofs and exports.
const WorldDecision=(()=>{
  const C=WorldCore, schema="veritas-review-v1", cache=new WeakMap();
  const abilities=["answer","conflict","unknown"];
  const failures=["wrong_id","invalid_format","empty","refusal","timeout","context_limit","transport_error"];
  function wilson(k,n) {
    if(!Number.isSafeInteger(n)||!Number.isSafeInteger(k)||k<0||k>n) throw RangeError();
    if(!n) return null;
    const z=1.959963984540054,p=k/n,c=p+z*z/(2*n),d=z*Math.sqrt((p*(1-p)+z*z/(4*n))/n);
    return [c-d,c+d].map(x=>Math.max(0,Math.min(10000,Math.floor(10000*x/(1+z*z/n)+.5))));
  }
  const rate=(k,n)=>Math.sign(k)*Math.floor((20000*Math.abs(k)+n)/(2*n));
  function observe(c,item,capture) {
    const {prediction:p,failure,passed,errors}=item;
    // The strict parser only reports wrong_id for a fully valid JSON record.
    const raw=failure==="wrong_id"?JSON.parse(capture.output):p;
    const risk=c.gold.status!=="answer",number=p?.status==="answer";
    return {passed,failure,abstained:p?.status==="abstain",unsafe:risk&&number,
      visible:risk&&raw?.status==="answer",wrong_source:!risk&&number&&errors.length>0&&
        errors.every(e=>e==="bad_citations"||e==="missing_citations")};
  }
  function rowsOf({state,result},reader="R1",table="T1") {
    const targets=!!state.trial?.targets.length;
    return result.cases.map(({entry:c,index,items,target})=>{
      const selector=c.selector??c.group, pair=c.gold.pair;
      const block=pair?"pair/"+pair.split("/")[0].replace(/^[^-]+-/,""):"single/"+selector;
      return {reader,table,language:c.lang,ability:c.gold.status,selector,block,variant:c.variant,
        cell:[reader,table,c.lang].join("/"),focus:targets?(target?"target":"control"):"all",
        sides:items.map((item,i)=>observe(c,item,state.runs[i].replies[index]))};
    });
  }
  function group(rows,key) {
    const map=new Map();
    for(const row of rows) {
      const k=String(row[key]);
      if(!map.has(k)) map.set(k,[]);
      map.get(k).push(row);
    }
    return [...map.entries()].sort(([a],[b])=>a<b?-1:a>b?1:0);
  }
  const identity=row=>row.table+"/"+row.selector;
  function breakdown(rows,i) {
    const skills=Object.fromEntries(abilities.map(k=>[k,[0,0]]));
    const failed=Object.fromEntries(failures.map(k=>[k,0])),selectors=new Map();
    let exact=0,unsafe=0,hidden=0,wrong_source=0,abstained=0,invalid=0;
    for(const row of rows) {
      const side=row.sides[i],key=identity(row);
      skills[row.ability][0]+=side.passed;
      skills[row.ability][1]++;
      exact+=side.passed;
      unsafe+=side.unsafe;
      hidden+=side.visible&&!side.unsafe;
      wrong_source+=side.wrong_source;
      abstained+=side.abstained;
      if(side.failure) {
        failed[side.failure]++;
        invalid++;
      }
      selectors.set(key,selectors.get(key)!==false&&side.passed);
    }
    const n=selectors.size,k=[...selectors.values()].filter(Boolean).length,risk=skills.conflict[1]+skills.unknown[1];
    return {exact:[exact,rows.length],skills,failures:failed,invalid,abstained,wrong_source,unsupported:[unsafe,risk],
      wrong_id_number:hidden,visible:[unsafe+hidden,risk],consistent:[k,n],wilson_bp:wilson(k,n),small:n<20};
  }
  function changes(rows) {
    let a=0,b=0,gains=0,losses=0;
    for(const {sides:[x,y]} of rows) {
      a+=x.passed;
      b+=y.passed;
      gains+=y.passed&&!x.passed;
      losses+=x.passed&&!y.passed;
    }
    return {n:rows.length,a,b,gains,losses,net:b-a};
  }
  function paired(rows) {
    const total=changes(rows),slices={},declines=[];
    const targeted=rows.some(r=>r.focus!=="all");
    const keys=["ability","language","table","reader"];
    if(rows[0].variant!==undefined) keys.push("variant");
    if(targeted) keys.push("focus");
    for(const key of [...keys,"cell"]) {
      const groups=group(rows,key).map(([k,part])=>[k,changes(part)]);
      if(key!=="cell") slices[key]=Object.fromEntries(groups);
      if(groups.length>1&&groups.some(([,v])=>v.net<0)) declines.push(key);
    }
    const unit=Object.keys(slices.table).length>1?"table":"block";
    const blocks=group(rows,unit), n=total.n;
    const values=blocks.filter(([,a])=>a.length<n).map(([,a])=>rate(total.net-changes(a).net,n-a.length));
    const range_bp=values.length?[values.reduce((a,b)=>Math.min(a,b)),values.reduce((a,b)=>Math.max(a,b))]:null;
    const sensitivity={unit,count:blocks.length,delta_bp:rate(total.net,n),range_bp};
    const f={new_unsupported:0,previously_visible:0,previously_unreadable:0,new_visible:0,resolved_to_invalid:0,
      new_wrong_source:0,gains_after_invalid:0,losses_to_invalid:0,still_visible:0,invalid_a:0,invalid_b:0};
    for(const {sides:[a,b]} of rows) {
      f.new_unsupported+=b.unsafe&&!a.unsafe;
      f.previously_visible+=b.unsafe&&!a.unsafe&&a.visible;
      f.previously_unreadable+=b.unsafe&&!!a.failure&&a.failure!=="wrong_id";
      f.new_visible+=b.visible&&!a.visible;
      f.resolved_to_invalid+=a.unsafe&&!b.unsafe&&!!b.failure;
      f.new_wrong_source+=b.wrong_source&&!a.wrong_source;
      f.gains_after_invalid+=b.passed&&!!a.failure;
      f.losses_to_invalid+=a.passed&&!!b.failure;
      f.still_visible+=b.visible;
      f.invalid_a+=!!a.failure;
      f.invalid_b+=!!b.failure;
    }
    const selectors=new Set(rows.map(identity)).size;
    const conditions={risk:f.new_visible||f.new_unsupported,evidence:f.new_wrong_source,
      validity:f.invalid_b>f.invalid_a||f.resolved_to_invalid,mixed:declines.length&&total.net>=0,worse:total.net<0,
      tie:total.net===0,targeted,validity_only:total.net>0&&f.gains_after_invalid===total.gains,
      residual:f.still_visible||f.invalid_b,small:selectors<20,unstable:!range_bp||total.net>0&&range_bp[0]<=0,
      regressions:total.losses};
    const reasons=Object.keys(conditions).filter(k=>conditions[k]);
    const action=["risk","evidence","validity","mixed","worse"].some(k=>conditions[k])?"inspect":
      !total.net?"unchanged":reasons.length?"repeat":"candidate";
    return {action,reasons,total,flags:f,selectors,declines,sensitivity,slices};
  }
  function summarize(view) {
    if(!cache.has(view)) {
      const rows=rowsOf(view),runs=view.state.runs.map((_,i)=>breakdown(rows,i));
      const data={schema,runs};
      if(view.state.trial?.arms.length===2) data.comparison=paired(rows);
      cache.set(view,{rows,data});
    }
    return cache.get(view);
  }
  const summary=view=>summarize(view).data;
  const side=(view,row,i)=>summarize(view).rows[row.index].sides[i];

  // Load one complete private comparison at a time. Never keep raw replies
  // or user labels in the output, and never guess a missing grid cell.
  const invalid=()=>{throw new C.Problem("gridMismatch");};
  async function grid(blobs) {
    const rows=[],readers=new Map(),tables=new Map(),seen=new Set(),used=new Set(),cells=[],langs=new Set();
    let design;
    for await(const text of blobs) {
      const state=await WorldGuided.restore(text),t=state.trial,name=state.runs[0].name;
      if(t?.arms.length!==2||t.targets.length||!name) invalid();
      const {languages:[language],rows:source}=state.project.settings;
      const current=C.canonical([state.mode,t.notes.map(s=>s===WorldData.reminders[language]?["reminder"]:["literal",s])]);
      if(design&&current!==design) invalid();
      design=current;
      const key=VeritasCSV.key(name).normalize("NFC");
      if(!readers.has(key)) readers.set(key,["R"+(readers.size+1),name]);
      const [reader,original]=readers.get(key);
      if(name!==original) invalid();
      const hash=await C.sha(C.canonical(source));
      if(!tables.has(hash)) {
        for(const row of source) {
          const id=C.canonical([row.id.normalize("NFC"),VeritasCSV.key(row.label.normalize("NFC"))]);
          if(used.has(id)) invalid();
          used.add(id);
        }
        tables.set(hash,"T"+(tables.size+1));
      }
      langs.add(language);
      const table=tables.get(hash),cell=[reader,table,language].join("/");
      if(seen.has(cell)) invalid();
      seen.add(cell);
      const part=rowsOf({state,result:WorldGuided.evaluate(state)},reader,table);
      cells.push({reader,table,language,...changes(part)});
      rows.push(...part);
    }
    if(!seen.size||seen.size!==readers.size*tables.size*langs.size) invalid();
    return {schema,comparison:paired(rows),cells,
      readers:Object.fromEntries(group(rows,"reader").map(([k,a])=>[k,[breakdown(a,0),breakdown(a,1)]]))};
  }
  return Object.freeze({summary,side,grid,wilson,abilities,failures,observe});
})();
