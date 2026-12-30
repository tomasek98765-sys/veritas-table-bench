"use strict";
// Rebuild the public test and every per-question verdict locally. Only known
// public selectors enter links. A new private trial is always created blank.
function recordedTrials(D,kind,title,tableLabels) {
  const C=WorldCore,G=WorldGuided,T=WorldTrial;
  const {order:models,tables}=D;
  const pairCount=D.comparison.total.n;
  if(models.length*tables.length*2*12!==pairCount) throw new C.Problem("generic");
  const cache=new Map();
  const fail=()=>{throw new C.Problem("generic");};
  const valid=(id,table)=>tables.includes(table)&&typeof id==="string"&&
    /^[a-z](?:0[1-9]|1[0-2])$/.test(id)&&id[0]===table[0];
  const path=({model,table,code})=>[model,table,code].join("/");
  function read(params) {
    const table=params.get("table"), lang=params.get("set");
    return {model:models.find(k=>D.routes[k]===params.get("reader"))||models[0],
      code:["cs","en"].includes(lang)?lang:"",table:tables.includes(table)?table:tables[0]};
  }
  function write(query,source,id) {
    query.set("table",source.table);
    query.set("reader",D.routes[source.model]);
    query.set("set",source.code);
    if(valid(id,source.table)) query.set("case",id);
  }
  function describe(row) {
    return {id:row.entry.id,transition:({leftOnly:"lost",rightOnly:"fixed"})[row.group]||row.group,
      new_unsafe:row.newUnsafe,resolved_unsafe:row.resolvedUnsafe,
      sides:row.items.map(({passed,errors},i)=>({passed,errors,patterns:row.patterns[i]}))};
  }
  async function rebuild(source) {
    const {model,table,code}=source, name=path(source);
    if(!models.includes(model)||!tables.includes(table)||!["cs","en"].includes(code)) fail();
    const part=D.sessions[name];
    const state=await T.design(D.rows[table],code,"all",["",WorldData.reminders[code]],[],D.readers[model]);
    if(state.project.cases.length!==12||part.outputs.length!==2) fail();
    state.runs.forEach((run,i)=>{
      if(part.outputs[i].length!==12) fail();
      run.replies=part.outputs[i].map((output,n)=>{
        const {id,prompt_sha256}=state.trial.arms[i].requests[n];
        return {id,prompt_sha256,outcome:"response",output};
      });
    });
    if(await C.sha(await G.save(state))!==part.tests) fail();
    const result=G.evaluate(state),view={state,result,anchor:{...source,kind,title,path:name,pin:part.tests}};
    const figures=result.runs.map((r,i)=>({reader:"AB"[i],scores:GuideInsights.measure(view,i)}));
    const proof={figures,cases:result.cases.map(describe)};
    if(await C.sha(C.canonical(proof))!==part.proof) fail();
    const groups=[...new Set(result.cases.map(c=>c.entry.group))].sort();
    if(groups.length!==12) fail();
    for(const row of result.cases) row.source=table[0]+String(1+groups.indexOf(row.entry.group)).padStart(2,"0");
    return view;
  }
  function overview() {
    const all=el("section","panel inside stack anchor-overview");
    const text=el("div","stack",el("h2","",t[kind+"All"]),el("p","help",t[kind+"Design"]));
    const exact=el("div","stack anchor-exact",el("strong","",t.exact));
    for(const k of "AB") exact.append(GuideInsights.chartLine(bdi(k,"ltr","gr-letter"),"exact",[D.total[k],pairCount]));
    const outcomes=el("dl","gr-pairs");
    for(const [k,title] of [["fixed",t.gains],["lost",t.losses],["new_unsafe",t.newUnsafe],
                            ["resolved_unsafe",t.resolvedUnsafe]]) {
      const n=el("dd","",count(D.total[k]));
      n.id="anchor-total-"+k;
      const label=el("dt","",title);
      if(k==="new_unsafe"&&D.total.new_from_invalid)
        label.append(el("div","",t.invalidBefore," ",bdi(count(D.total.new_from_invalid))));
      if(k==="resolved_unsafe"&&D.total.resolved_to_invalid)
        label.append(el("div","",t.invalidAfter," ",bdi(count(D.total.resolved_to_invalid))));
      outcomes.append(el("div","",label,n));
    }
    all.append(el("div","anchor-split",text,exact),outcomes,
      DecisionUI.archive(D.comparison,models.map(k=>D.readers[k]),tableLabels()));
    return all;
  }
  function controls(source,change) {
    const fields=el("div","anchor-fields");
    for(const [key,title,values] of [
      ["model",t.focusModel,models.map(k=>[k,D.readers[k]])],
      ["table",t.fromSet,tables.map((k,i)=>[k,tableLabels()[i]])],
      ["code",t.questionLocale,langOptions(["cs","en"])]
    ]) {
      const id="anchor-"+key;
      const menu=select(id,values,source[key],value=>change(key,value,id));
      fields.append(el("div","field",labelFor(title,id),menu));
    }
    return el("section","panel inside stack anchor-choices",el("h2","",t.anchorSlice),fields);
  }
  function show(main,source,linked,change,back,begin,focus) {
    const key=path(source);
    main.append(button(t.back,"guide-return",back,"link","back"),
      heading(bdi(title,"ltr"),t[kind+"Note"]),overview(),controls(source,change));
    function paintStudy(view) {
      GuideReview.screen(main,view);
      const save=button(t.anchorSave,"anchor-save",async()=>{
        const raw=await task(()=>G.save(view.state));
        download(title.replaceAll(" ","-")+"-"+key.replaceAll("/","-")+".json",raw);
      },"outline","down");
      const start=button(t.anchorTry,"anchor-begin",async()=>{
        const blank=await task(()=>T.design(D.rows[source.table],source.code,"all",["",WorldData.reminders[source.code]]));
        begin(blank);
      },"solid","arrow");
      const actions=group(start,save);
      if(D.ties) {
        const id=D.ties[source.table];
        const tie=button(t.placesTie,"places-tie",()=>focus(id),"outline","arrow");
        actions.prepend(tie);
      }
      main.querySelector(".anchor-choices").append(actions);
      main.append(TrialUI.actions(view,null));
      if(linked) queueMicrotask(()=>{if(main.isConnected) GuideReview.focusQuestion();});
    }
    if(cache.has(key)) return paintStudy(cache.get(key));
    const waiting=el("p","panel inside",t.busy);
    waiting.setAttribute("role","status");
    main.append(waiting);
    rebuild({...source}).then(view=>{
      cache.set(key,view);
      if(!waiting.isConnected) return;
      waiting.remove();
      paintStudy(view);
    }).catch(error=>{
      if(!main.isConnected) return;
      waiting.remove();
      displayError(error instanceof C.Problem?error:new C.Problem("generic"));
    });
  }
  return {read,write,valid,show,rebuild};
}
const GuideAnchor=recordedTrials(AnchorData,"anchor","Anchor-72 II",
  ()=>[t.ferryRoutes,t.siloStock,t.temperatureProbes]);
