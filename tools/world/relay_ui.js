"use strict";
// The browser checks packet, captures and aggregate figures against the offline
// audit before rendering. Keep prerecorded results out of editable sessions.
const GuideRelay=(()=>{
  const valid=id=>/^r(?:0[1-9]|[1-3][0-9]|4[0-8])$/.test(id);
  const loaded=new Map();
  const fail=()=>{throw new WorldCore.Problem("generic");};
  async function rebuild(code) {
    if(code!=="cs"&&code!=="en") fail();
    const G=WorldGuided,source=RelayData.languages[code],mode="stress-all";
    const project=await G.select(RelayData.rows,code,mode);
    if(project.settings.requests_sha256!==source.requests||project.requests.length!==48||
        RelayData.names.length!==5||source.outputs.length!==5) fail();
    const runs=RelayData.names.map((name,i)=>({name,replies:source.outputs[i].map((output,n)=>{
      const {id,prompt_sha256}=project.requests[n];
      return {id,prompt_sha256,outcome:"response",output};
    })}));
    const state={project,mode,runs};
    if(await WorldCore.sha(await G.save(state))!==source.tests) fail();
    const result=G.evaluate(state),view={state,result,relay:code};
    const figures=result.runs.map((r,i)=>({reader:GuideInsights.letters[i],
      scores:GuideInsights.measure(view,i),stability:r.stability}));
    if(await WorldCore.sha(WorldCore.canonical(figures))!==source.figures) fail();
    // Stable link numbers follow selector then variant, not the language-specific packet order.
    const groups=[...new Set(project.cases.map(c=>c.selector))].sort();
    if (groups.length!==12) fail();
    for(const row of result.cases) {
      const n=1+4*groups.indexOf(row.entry.selector)+row.entry.variant;
      row.source="r"+String(n).padStart(2,"0");
    }
    return view;
  }
  function show(main,code,linked) {
    if(loaded.has(code)) {GuideReview.screen(main,loaded.get(code));return;}
    const waiting=el("p","panel inside",t.busy);
    waiting.setAttribute("role","status");
    main.append(waiting);
    rebuild(code).then(view=>{
      loaded.set(code,view);
      if(!waiting.isConnected) return;
      waiting.remove();
      GuideReview.screen(main,view);
      if(linked) GuideReview.focusQuestion();
      else get("heading").focus({preventScroll:true});
    }).catch(error=>{
      if(!main.isConnected) return;
      waiting.remove();
      displayError(error instanceof WorldCore.Problem?error:new WorldCore.Problem("generic"));
    });
  }
  return {valid,show,rebuild};
})();
