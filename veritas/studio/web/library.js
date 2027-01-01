/* Known development questions stay separate from the model recordings and editable projects. */
"use strict";
globalThis.VeritasLibrary=(()=>{
  const {t,el,btn,select,icon,save,saveJSON,render,initial,flash}=Studio;
  const {digest,canonical,check,TABLE}=VeritasFile;
  const D=VeritasCatalog, asset=VData.collection, pin=VData.collection_sha256;
  const get=D.open(asset,pin);
  const recent=new Map();
  let citations=initial[1]==="benchmark"&&(initial[2]==="citations"||
    VData.citations.tasks.some(({task})=>task.id===initial[2]));
  let practice=!citations&&initial[1]==="benchmark"&&Boolean(initial[2]);
  let domain="evidence",number=100;
  if(practice&&initial[2]!=="collection"){
    const input=initial[2];
    const n=Number(input.split("-")[1]);
    const d=Number.isInteger(n)&&n>=1&&n<=D.size&&D.domains.find(k=>D.name(k,n)===input);
    if(d){domain=d;number=n;}
    else practice=false;
  }
  function tabs(){
    return el("div",{class:"practice-tabs"},
      el("div",{class:"segment",role:"group","aria-label":t("nav_benchmark")},
        [["pilot","catalog_pilot"],["citations","ev_tab"],["open","catalog_title"]].map(([key,label])=>{
          const id="catalog-"+key;
          const text=t(label).split(/([0-9]+ [0-9]{3})/).map((part,i)=>i%2?el("bdi",{dir:"ltr",class:"ev-count"},part):part);
          return btn(id,"seg",text,()=>{
            practice=key==="open";citations=key==="citations";render(id,false);
          },null,{"aria-pressed":String(key===(citations?"citations":practice?"open":"pilot"))});
        })),
      el("p",{class:"caption"},t(citations?"ev_scope":"catalog_scale")));
  }
  function references(item) {
    return el("details",{class:"panel source-notes"},el("summary",{},t("bench_cells")),
      el("p",{class:"caption"},t("bench_source")),
      el("dl",{dir:"ltr"},Object.entries(item.sources).map(([id,s])=>[
        el("dt",{class:"ref"},id),
        el("dd",{},[s.year,"p. "+s.page,s.district,s.municipality,s.field,s.transform].join(" · "))])),
      el("pre",{dir:"ltr",tabindex:0},asset.credit));
  }
  async function downloads(item,reports,extra){
    const c=item.task;
    const initial=await VeritasSession.messages(c,VData.preview);
    const record={schema:"veritas-assignment-v1",collection_sha256:pin,exposure:"development",
      domain:item.domain,id:c.id,case_sha256:await digest(c),initial_sha256:await digest(initial),
      controls:item.controls,sources:item.sources,key:await D.verify(item)};
    const table=c.rules===TABLE;
    return VeritasShare.menu(reports.length?VeritasProject.summary(reports):null,[
      ["catalog-messages",t("catalog_messages"),()=>save("messages.json",canonical(initial)+"\n")],
      table?["catalog-credit",t("bench_attribution"),()=>save("CREDIT.txt",asset.credit,"text/plain;charset=utf-8")]:null,
      t("private"),
      ["catalog-case",t("save_task"),()=>saveJSON("case.json",c)],
      ["catalog-operator",t("catalog_operator"),()=>saveJSON("assignment.json",record)],
      ...extra
    ],t(table?"bench_credit":"catalog_clarify"));
  }
  function bar(item,menu){
    const id=item.task.id;
    function jump(n,focus){
      if(!Number.isInteger(n)||n<1||n>D.size){
        flash(t("catalog_range"),true);
        return;
      }
      number=n;
      return render(focus);
    }
    const input=el("input",{id:"catalog-number",type:"number",min:1,max:D.size,step:1,value:number,
      required:true,inputmode:"numeric",dir:"ltr","aria-label":t("catalog_number")});
    const stepper=el("form",{class:"practice-step",onsubmit:e=>{
      e.preventDefault();jump(input.valueAsNumber,"catalog-number");
    }},
      btn("catalog-back","icon-button",null,()=>jump(number-1,number===2?"catalog-number":"catalog-back"),
        "left",{disabled:number===1,"aria-label":t("previous")}),
      input,el("span",{dir:"ltr",class:"caption"},"/ "+D.size),
      btn("catalog-go","button subtle",t("catalog_go"),null,null,{type:"submit"}),
      btn("catalog-next","icon-button",null,()=>jump(number+1,number===D.size-1?"catalog-number":"catalog-next"),
        "right",{disabled:number===D.size,"aria-label":t("next")}));
    const choice=select("catalog-domain",D.domains.map(d=>[d,t("bench_"+d)]),domain,d=>{
      domain=d;number=1;render("catalog-domain");
    },t("bench_domain"));
    return el("div",{class:"practice-bar"},
      el("div",{class:"practice-select"},choice,stepper),
      el("div",{class:"practice-exports"},
        el("bdi",{dir:"ltr",class:"ref",id:"catalog-case-id","aria-live":"polite"},id),menu));
  }
  async function prepare(d,n){
    const item=await get(d,n);
    await D.verify(item);
    const work=item.task.rules===TABLE?VeritasAuthor.exercise(item):
      VeritasAgent.exercise({...item,trace:(await VeritasSim.run(item.task,"amount-first",item.controls)).trace});
    return {item,work};
  }
  async function view(pilot){
    const selector=tabs();
    if(citations)return [selector,...await VeritasCitations.page()];
    if(!practice)return [selector,...await pilot()];
    if(typeof DecompressionStream!=="function")return [selector,
      el("section",{class:"panel practice-task"},el("h1",{},t("catalog_title")),el("p",{},t("catalog_support")))];
    const id=D.name(domain,number);
    let load=recent.get(id);
    if(!load){
      load=prepare(domain,number);
      recent.set(id,load);
    }
    const {item,work}=await load;
    const {body,reports,items}=await work.page();
    const menu=await downloads(item,reports,items);
    check(id===item.task.id);
    return [selector,bar(item,menu),...body,el("p",{class:"caption practice-caption"},icon("lock"),t("catalog_local"))];
  }
  return Object.freeze({view,references});
})();
