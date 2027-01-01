/* Two synthetic challenges. Row toggles are illustrative and cannot change a first attempt. */
"use strict";
globalThis.VeritasCitations=(()=>{
  const {t,el,btn,badge,icon,quantity,proofDiff,render,save,saveJSON,menu,initial}=Studio;
  const {check,digest,canonical}=VeritasFile;
  const T=VeritasTable,R=VeritasReview,D=VeritasCompare,p=VData.citations;
  const cases=p.tasks, arms=["small","large","reminder"], studies=[];
  const idTag=id=>el("bdi",{dir:"ltr",class:"ref"},id);
  const number=r=>quantity(r.value,r.unit);
  const raw=text=>el("pre",{dir:"ltr",tabindex:0},text);
  const entry=initial[1]==="benchmark"?cases.findIndex(({task})=>task.id===initial[2]):-1;
  let index=Math.max(0,entry),day=index||1,audit;
  const decoy=i=>i===1?"R1":"R2";
  const picks=[new Set([decoy(0)]),new Set([decoy(day)])];
  for(const [axis,other] of [["model","large"],["instruction","reminder"]]){
    const data={schema:D.schema,cases:cases.map(({task,runs})=>({
      task,left:[runs.small],right:[runs[other]]
    }))};
    R.add("citations_"+axis,data);
    studies.push(data);
  }
  async function verify(){
    check(await digest(p)===VData.citations_sha256);
    const [model,instruction]=await Promise.all(studies.map(R.verified));
    check(model.axis==="model"&&instruction.axis==="instruction"&&
      [model,instruction].every(s=>s.repeats===1&&s.total===3));
    check(cases.map(({task})=>task.id).join(",")==="counter-total,pass-01,pass-02");
  }
  function exportsFor({task,runs}){
    return menu("exports",t("export"),[
      ["ev-input",t("catalog_messages"),()=>save("messages.json",canonical(runs.small.initial)+"\n")],
      ["ev-case",t("save_task"),()=>saveJSON("case.json",task)],
      ["ev-save",t("ev_records")+" · JSON",()=>saveJSON("citation-pilot.json",p)]
    ],t("ev_scope"));
  }
  function switchTo(i,id){
    index=i;
    if(i)day=i;
    return render(id);
  }
  function controls(item){
    return el("div",{class:"ev-top"},
      el("div",{class:"segment",role:"group","aria-label":t("ev_tab")},
        [[0,"op_sum"],[day,"ev_day"]].map(([i,k])=>{
          const id=i?"ev-fare":"ev-sum";
          return btn(id,"seg",t(k),()=>switchTo(i,id),null,{"aria-pressed":String(index===i)});
        })),
      exportsFor(item));
  }
  function dates(){
    return el("div",{class:"ev-dates"},el("span",{class:"overline"},t("ev_date")),
      el("div",{class:"segment",role:"group","aria-label":t("ev_date")},
        [1,2].map(i=>{
          const id="ev-day-"+i;
          return btn(id,"seg",el("bdi",{dir:"ltr"},cases[i].task.query.as_of),
            ()=>switchTo(i,id),null,{"aria-pressed":String(index===i)});
        })));
  }
  function rowButton(r,selected){
    const id="ev-row-"+r.id,active=selected.has(r.id);
    const title=r.label==="Day pass"?t("ev_pass"):r.group==="summary"?t("ev_total"):
      t("ev_counter",{name:"\u2066"+r.label.slice(-1)+"\u2069"});
    return btn(id,"ev-row",[
      el("span",{class:"ev-tick","aria-hidden":"true"},icon(active?"good":"plus")),idTag(r.id),
      el("span",{class:"ev-name"},title,r.except_on?
        el("small",{class:"ev-note"},t("ev_except")," ",el("bdi",{dir:"ltr"},r.except_on)):null),
      el("strong",{},number(r))],()=>{
        if(selected.has(r.id))selected.delete(r.id);else selected.add(r.id);
        return repaint(id);
      },null,{"aria-pressed":String(active)});
  }
  // Preserve focus, open replies and the live region during row selection.
  function repaint(id){
    return render(id,true,(main,body)=>{
      const box=main.querySelector("#ev-work"),fresh=body.find(node=>node.id==="ev-work");
      if(!box||!fresh||box.dataset.case!==fresh.dataset.case)return false;
      for(const row of fresh.querySelectorAll(".ev-row")){
        const old=box.querySelector("#"+row.id);
        old.setAttribute("aria-pressed",row.getAttribute("aria-pressed"));
        old.replaceChildren(...row.childNodes);
      }
      const updated=fresh.querySelector("#ev-status"),current=box.querySelector("#ev-status");
      current.className=updated.className;
      current.replaceChildren(...updated.childNodes);
      return true;
    });
  }
  function verdict(key,answer,result,selected,i){
    const reason=result.first;
    const valid=result.status==="pass";
    const change=(ids,id)=>{
      selected.clear();
      ids.forEach(x=>selected.add(x));
      return repaint(id);
    };
    return el("section",{class:"panel ev-feedback"},
      el("div",{id:"ev-status",class:"ev-status "+result.status,role:"status","aria-atomic":"true"},
        el("div",{class:"ev-title"},el("span",{class:"overline"},t("ev_pick")),
          badge(result.status,t(valid?"ev_proof_ok":"ev_proof_bad"))),
        el("div",{class:"ev-amount"},el("strong",{class:"ev-number"},number(answer)),
          el("span",{},icon("good"),t("bench_good_value"))),
        el("div",{class:"chips"},el("span",{class:"caption"},t("source")),
          answer.citations.length?answer.citations.map(idTag):t("table_nocite")),
        el("p",{},reason?.code==="date_exception"?[idTag(reason.row)," · ",t(reason.code)]:
          t(valid?"ev_ok":!i?"ev_sum_rule":reason.code)),
        proofDiff(key,answer,result)),
      el("div",{class:"tools"},
        btn("ev-fix","button primary",t("ev_fix"),()=>change(key.groups[0],"ev-fix"),"good"),
        btn("ev-reset","button subtle",t("ev_reset"),()=>change([decoy(i)],"ev-reset"),"back")));
  }
  function recorded(runs,arm){
    const r=runs[arm],a=r.evidence.answer,v=r.result,first=v.first;
    const name=arm==="large"?"1.5B":"0.5B";
    const label=[el("bdi",{dir:"ltr"},"Qwen2.5 · "+name),arm==="reminder"?" · "+t("bench_reminder"):null];
    return el("article",{class:"ev-capture",id:"ev-"+arm},
      el("h3",{},label),
      v.value_ok!==null?el("div",{class:"chips"},
        el("strong",{},number(a)),a.citations.length?a.citations.map(idTag):t("table_nocite")):null,
      el("p",{class:"ev-why "+v.status},icon(first?"bad":"good"),el("span",{},
        first?.row?[idTag(first.row)," · "]:null,t(first?.code??"pass"))),
      el("details",{class:"audit-more"},el("summary",{},t("ev_raw")),
        raw(r.turns[0].output.content??t("compare_no_reply"))));
  }
  function records(item,i){
    return el("section",{class:"panel ev-records"},
      el("div",{class:"ev-title"},el("h2",{},icon("bars"),t("ev_records")),idTag(item.task.id)),
      el("div",{class:"ev-models"},arms.map(arm=>recorded(item.runs,arm))),
      el("div",{class:"tools"},["model","instruction"].map(axis=>
        btn("ev-review-"+axis,"button subtle",t("compare_title_"+axis),
          ()=>R.show("citations_"+axis,i),"compare"))),
      el("details",{class:"audit-more"},el("summary",{},t("catalog_messages")),
        el("h3",{},t("compare_base")),raw(JSON.stringify(item.runs.small.initial,null,2)),
        el("h3",{},t("bench_reminder")),raw(JSON.stringify(item.runs.reminder.initial,null,2))));
  }
  async function page(){
    audit??=verify();
    await audit;
    const i=index,item=cases[i],c=item.task,selected=picks[i?1:0];
    const key=await T.derive(c);
    const answer={...T.solution(key),citations:c.rows.filter(r=>selected.has(r.id)).map(r=>r.id)};
    const result=await T.score(c,await T.response(c,answer,"scripted"));
    return [el("div",{id:"ev-work","data-case":c.id},
      controls(item),
      el("div",{class:"ev-grid"},
        el("section",{class:"panel ev-panel"},
          el("h1",{},t(i?"ev_q_day":"ev_q_sum")),
          el("p",{class:"caption"},t(i?"ev_tip_date":"ev_tip_sum")),
          i?dates():null,
          el("div",{class:"ev-rows",role:"group","aria-label":t("table_input")},
            c.rows.map(r=>rowButton(r,selected)))),
        verdict(key,answer,result,selected,i)),
      records(item,i))];
  }
  return Object.freeze({page});
})();
