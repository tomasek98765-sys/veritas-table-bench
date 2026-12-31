/* Read 1.x evidence with its own validators. Start new work from a separate projection. */
"use strict";
globalThis.VeritasRecovery=(()=>{
  const {el,t,btn,byId,icon,save,saveJSON,go}=Studio;
  const {check,digest}=VeritasFile;
  const {core,guided,workspace,limit}=VeritasClassic;
  function draft(rows){
    const c={schema:VeritasFile.CASE,rules:VeritasFile.TABLE,id:"recovered",
      rows:rows.map(r=>({...r,group:null})),links:[],allow:null,exclude:[],
      query:{op:"lookup",selector:"id",match:rows[0].id,proof:"one",on_missing:"report",on_conflict:"report"}};
    return VeritasProject.create(c);
  }
  async function inspect(text){
    const original_bytes=core.bytes(text);
    check(typeof text==="string"&&original_bytes>0&&original_bytes<=limit);
    const schema=JSON.parse(text).schema;
    let settings,questions,progress,graded;
    if(schema===workspace){
      const {project,sources}=await core.restore(text);
      settings=project.settings;
      questions=project.cases.length;
      graded=core.report(project,sources).runs;
      progress=sources.map(()=>questions);
    }else{
      const data=await guided.restore(text);
      settings=data.project.settings;
      questions=data.project.cases.length;
      progress=data.runs.map(r=>r.replies.length);
      graded=progress.every(n=>n===questions)?guided.evaluate(data).runs:null;
    }
    let copy=null;
    try{copy=draft(settings.rows);}catch{/* Some full 1.x identifiers do not fit the stricter editor. */}
    const receipt={schema:"veritas-recovery-v1",original_sha256:await core.sha(text),
      original_schema:schema,original_bytes,rows:settings.rows.length,questions,
      languages:settings.languages,progress,passed:graded?graded.map(r=>r.summary.passed):null,
      draft_sha256:copy?await digest(copy):null};
    return {receipt,copy};
  }
  function dialog(){
    const body=el("div",{class:"recover-body","aria-live":"polite"});
    const modal=el("dialog",{id:"recovery","aria-labelledby":"recovery-title",
      onclose:()=>modal.remove()},
      el("div",{class:"panel-head"},el("h2",{id:"recovery-title"},icon("open"),t("old_title")),
        btn("old-close","icon-button",null,()=>modal.close(),"bad",{"aria-label":t("old_close")})),
      el("div",{class:"recover-content"},
        el("p",{},t("old_intro")),el("p",{class:"caption"},t("old_types"))));
    function preview(text,info){
      const {receipt:r,copy}=info;
      const frame=el("div",{class:"recover-card"},
        el("strong",{},t("old_success",{rows:r.rows,n:r.questions})),
        el("p",{class:"caption"},el("bdi",{dir:"ltr"},r.original_schema)," · ",el("bdi",{dir:"ltr"},r.languages.join(", "))),
        r.progress.length?el("ol",{},r.progress.map((count,i)=>el("li",{},t("old_progress",{done:count,n:r.questions}),
          r.passed?" · "+t("old_pass",{n:r.passed[i]}):null))):null,
        r.passed===null?el("p",{},t("old_partial")):null,
        el("details",{class:"audit-more"},el("summary",{},"SHA-256"),
          el("pre",{tabindex:"0",dir:"ltr"},r.original_sha256)));
      const download=(stem,label,action)=>btn("old-"+stem,"button subtle",t("old_"+label),action,"save");
      const actions=el("div",{class:"recover-options"},
        download("original","copy",()=>save("original.json",text)),
        download("receipt","receipt",()=>saveJSON("recovery.json",r)),
        copy?download("draft","draft",()=>saveJSON("studio.json",copy)):null);
      // A local file download is always available. Never discard work in the other tab.
      body.replaceChildren(frame,el("p",{},t(copy?"old_explain":"old_unsupported")),actions);
      if(copy&&VeritasAuthor.untouched()){
        body.append(btn("old-edit","button primary",t("old_edit"),async()=>{
          if(!VeritasAuthor.untouched())return;
          modal.close();
          await VeritasAuthor.load(copy);
          await go("studio");
        },"next"));
      }else if(copy)body.append(el("p",{class:"caption"},t("old_draft_only")));
    }
    const picker=el("input",{type:"file",hidden:true,id:"old-file",accept:".json,application/json",
      onchange:async()=>{
        const f=picker.files[0];
        if(!f)return;
        choose.disabled=true;
        body.replaceChildren(el("p",{},t("old_wait")));
        try{
          check(f.size>0&&f.size<=limit);
          const text=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(await f.arrayBuffer());
          const result=await inspect(text);
          if(modal.open)preview(text,result);
        }catch{
          if(modal.open)body.replaceChildren(el("p",{class:"recover-error",role:"alert"},t("old_error")));
        }finally{
          choose.disabled=false;
          picker.value="";
        }
      }});
    const choose=btn("old-select","button primary",t("old_choose"),()=>picker.click(),"open");
    modal.querySelector(".recover-content").append(picker,choose,body,el("p",{class:"caption"},t("old_privacy")));
    document.body.append(modal);
    modal.showModal();
    choose.focus();
  }
  return Object.freeze({inspect,dialog});
})();
