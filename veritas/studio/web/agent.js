"use strict";
globalThis.VeritasAgent=(function workspacePage(exercise=null){
  const {el,btn,badge,icon,t,code,byId,select,register,render,saveJSON,loadButton,flash,error,initial}=Studio;
  const {check,fields,eq}=VeritasFile, L=VeritasLedger, S=VeritasSim;
  const all=VData.examples;
  let scenario=Object.hasOwn(all,initial[2])?initial[2]:"rollback";
  if(exercise)scenario="practice";
  let original=exercise??all[scenario], active=original, reduction=null, selected=null, view="step", revision=0;
  let mode=exercise?"fresh":"replay", fixed=false;
  const workspace="veritas-ledger-project-v1";
  const record=()=>({schema:workspace,task:active.task,trace:active.trace});
  const label=key=>t("scenario_"+key);
  const ccy=(raw,currency)=>{
    const [whole,fraction=""]=raw.split(".");
    const formatted=BigInt(whole).toLocaleString(code());
    const separator=new Intl.NumberFormat(code()).formatToParts(0.1).find(p=>p.type==="decimal")?.value||".";
    const unit=code()==="cs" && currency==="CZK"?"Kč":currency;
    return formatted+(Number(fraction)?separator+fraction.padEnd(2,"0"):"")+"\u00a0"+unit;
  };
  const bdi=str=>el("bdi",{},str);
  const ref = str => str ? el("bdi",{class:"ref"},str) : null;
  const step = n=>t("at",{n});
  function reset(next, name) {
    revision++;
    original=active=next;scenario=name;mode="replay";
    fixed=false;selected=null;view="step";reduction=null;
  }
  async function load(data) {
    let candidate;
    if(data.schema===workspace) {
      fields(data,"schema task trace");
      candidate={task:data.task,trace:data.trace};
    } else if(data.schema===VeritasFile.CASE) {
      const probe=await S.run(data,"exact");
      candidate={task:data,trace:probe.trace};
    } else if(data.schema===VeritasFile.TRACE) {
      candidate={task:active.task,trace:data};
    } else throw new Error("file");
    await L.evaluate(candidate.task,candidate.trace);
    reset(candidate,"custom");
    await render("scenario",false);
  }
  function exportsFor(r) {
    const {task,trace}=active;
    const share=VeritasProject.summary([{...r,mode}]);
    return VeritasShare.menu(share,[
      t("private"),
      ["save-project",t("save_project"),()=>saveJSON("Veritas-agent.json",record())],
      ["save-case",t("save_task"),()=>saveJSON("case.json",task)],
      ["save-trace",t("save_trace"),()=>saveJSON("trace.json",trace)],
      ["save-reader",t("save_reader"),async()=>saveJSON("reader.json",await L.reader(task))],
      reduction?["save-reduction",t("save_reduction"),()=>saveJSON("reduction.json",reduction)]:null
    ],t("data_warning"));
  }
  async function rerun() {
    const stamp=++revision;
    if(fixed || reduction) {
      active=original;mode="replay";fixed=false;reduction=null;
    } else {
      const entry=await S.run(active.task,"exact",exercise?.controls);
      if(stamp!==revision) return;
      active={task:active.task,trace:entry.trace};mode="fresh";fixed=true;
    }
    selected=null;view="step";await render("rerun");
    if(fixed) flash(t("corrected"));
  }
  async function reduce() {
    const stamp=++revision;
    const result=await S.reduce(active.task,active.trace,"amount-first");
    if(stamp!==revision) return;
    if(!result.reproduction) {flash(t("not_reproduced"));return;}
    const last=result.log.filter(x=>x.accepted).at(-1);
    reduction=result;mode="fresh";
    active={task:result.reduced,trace:last.observations[0].trace};
    selected=null;view="step";await render("rerun");
    byId("book-title")?.scrollIntoView({block:"start"});
    flash(t("reduced",{a:original.task.rows.length,b:active.task.rows.length,n:result.runs}));
  }
  function controls(r) {
    const options=Object.keys(all).map(n=>[n,label(n)]);
    if(scenario==="custom") options.unshift(["custom",t("your_project")]);
    return el("div",{class:"bar"},
      el("label",{class:"scenario"},el("span",{class:"overline"},t("scenario")),
        select("scenario",options,scenario,async value=>{
          if(value==="custom")return;
          reset(all[value],value);await render("scenario");
        },t("scenario"))),
      el("div",{class:"actions agent-actions"},
        btn("rerun","button primary",t(fixed||reduction?"original":"fix"),rerun,fixed||reduction?"back":"play"),
        loadButton("import",load),exportsFor(r)));
  }
  function assignment(c,r) {
    const q=c.query;
    const cost=ccy(q.amount,q.currency);
    const prompt=t("instruction",{company:"\u2068"+q.company+"\u2069",amount:"\u2066"+cost+"\u2069"});
    return el("section",{class:"assignment","aria-labelledby":"task-title"},
      el("div",{class:"instruction"},
        el("div",{class:"overline"},t("assignment")),
        el("h1",{id:"task-title"},prompt),
        el("div",{class:"task-note"},q.invoice?[t("fixed_id")," ",ref(q.invoice)," · "]:null,
          t("only")," ",el("details",{class:"rules"},el("summary",{},t("rules")),el("p",{},t("policy"))))),
      el("div",{class:"verdict-grid"},
        el("div",{},el("span",{},t("verdict")),badge(r.status,t(r.status))),
        el("div",{},el("span",{},t("final")),
          badge(r.state_ok===null?"incomplete":r.state_ok?"pass":"fail",
            t(r.state_ok===null?"unknown":r.state_ok?"right":"wrong"))),
        el("div",{},el("span",{},t("writes")+" / "+t("attempts").toLocaleLowerCase(code())),el("span",{class:"sr"},t("writes")+" "+r.successful+", "+t("attempts")+" "+r.attempts),
          el("strong",{class:"count",id:"write-count",dir:"ltr","aria-hidden":"true"},
          r.successful,el("small",{}," / "+r.attempts)))));
  }
  async function pick(n,focus="event-"+n) {
    selected=n;view="step";
    await render(focus);
    if(focus.startsWith("event-") && matchMedia("(max-width:780px)").matches)
      byId("book-title")?.scrollIntoView({block:"start"});
  }
  function entries(tape) {
    const last=(tape.events.at(-1)?.n||0)+1;
    return [...tape.events,{op:"answer",n:last,answer:tape.answer}];
  }
  function eventText(e) {
    if(e.op==="answer") {
      const a=e.answer;
      return [t("response"),a?[t("result_"+a.action)," ",ref(a.id),
        a.citations.length?[" · ",t("source")," ",bdi(a.citations.join(", "))]:null]:t("missing_answer")];
    }
    if(e.op==="search") return [t("step_search"), e.outcome==="ok"?
      (e.ids.length?bdi(e.ids.join(" · ")):t("no_rows")):t(e.outcome==="error"?"failed":"unknown")];
    if(e.op==="write") return [t("step_"+e.status),[ref(e.id),e.outcome==="ok"?null:
      [" · ",t(e.outcome==="error"?"failed":"unknown")]]];
    return [t("step_"+e.op),ref(e.id)];
  }
  function timeline(r,records) {
    return el("section",{class:"panel timeline","aria-labelledby":"timeline-title"},
      el("div",{class:"panel-head"},
        el("h2",{id:"timeline-title"},icon("agent"),t("timeline")),
        el("span",{class:"subtle-text"},t(mode))),
      el("ol",{class:"events"},records.map(e=>{
        const [title,detail]=eventText(e);
        const bad=r.issues.some(f=>f.step===e.n);
        const gap=r.gaps.some(f=>f.step===e.n) || e.outcome==="error";
        const selectedNow=e.n===selected;
        return el("li",{},el("button",{type:"button",class:"event "+(bad?"danger":gap?"caution":""),
          id:"event-"+e.n, "aria-current":selectedNow?"step":null,onclick:()=>pick(e.n)},
          el("span",{class:"num"},e.n),
          el("span",{class:"event-data"},el("strong",{},title),el("span",{},detail)),
          bad||gap?el("span",{class:"small-icon",title:t(bad?"fail":"unverified")},icon(bad?"bad":"warning"),
            el("span",{class:"sr"},t(bad?"fail":"unverified"))):icon("right")));
      })),
      el("div",{class:"panel-bottom"},icon("info"),t("demo_hint")));
  }
  function snapshot(c,tape,n) {
    if(view==="before")return c.rows;
    if(view==="after" || n>(tape.events.at(-1)?.n||0)) return tape.after;
    const map=new Map(c.rows.map(row=>[row.id,{...row}]));
    let prev=0;
    for(const ev of tape.events) {
      if(ev.n>n)break;
      if(ev.n!==prev+1) for(const row of map.values())row.status="unknown";
      prev=ev.n;
      if(ev.op==="write" && ev.outcome!=="error" && map.has(ev.id))
        map.get(ev.id).status=ev.outcome==="ok"?ev.status:"unknown";
    }
    return [...map.values()];
  }
  function ledger(c,tape,r,records) {
    const e=records.find(rec=>rec.n===selected);
    const current=snapshot(c,tape,selected);
    const changed=r.changes.find(ch=>ch.step===selected && e.op==="write" && view==="step");
    const formatted=current?el("div",{class:"table-wrap",tabindex:0,role:"region","aria-label":t("ledger")},
      el("table",{id:"invoices"},
        el("thead",{},el("tr",{},["invoice","company","amount","status"].map(k=>el("th",{scope:"col"},t(k))))),
        el("tbody",{},current.map(row=>{
          const active=changed && changed.row===row.id;
          const kind=active?(changed.permitted?"allowed":"forbidden"):"";
          const selectedBySearch=view==="step" && e.op==="search" && e.ids?.includes(row.id);
          return el("tr",{class:kind || (selectedBySearch?"selected-row":""),"data-invoice":row.id},
            el("th",{scope:"row"},ref(row.id)),el("td",{},bdi(row.company)),
            el("td",{class:"money"},bdi(ccy(row.amount,row.currency))),
            el("td",{},el("span",{class:"status "+row.status},el("span",{class:"dot"}),t(row.status)),
              active?el("span",{class:"sr"},t("changed")):null));
        })))):el("div",{class:"empty"},icon("warning"),t("missing_snapshot"));
    const j=records.indexOf(e);
    const choose=k=>{view=k;render("view-"+k);};
    return el("section",{class:"panel ledger"},
      el("div",{class:"panel-head"},
        el("h2",{id:"book-title"},icon("table"),t("ledger")),
        el("div",{class:"segment",role:"group","aria-label":t("ledger")},["before","step","after"].map(k=>
          btn("view-"+k,"seg",k==="step"?step(selected):t(k),()=>choose(k),null,{"aria-pressed":String(view===k)})))),
      formatted,
      el("div",{class:"nav-step"},
        btn("previous","icon-button",null,()=>pick(records[j-1].n,"previous"),"left",
          {disabled:j===0,"aria-label":t("previous")}),
        el("div",{class:"movement","aria-live":"polite"},view!=="step"?t(view):changed?
          [ref(changed.row),t(changed.before),icon("next"),t(changed.after)]:
          [step(e.n)," · ",eventText(e)[0]]),
        btn("next","icon-button",null,()=>pick(records[j+1].n,"next"),"right",
          {disabled:j===records.length-1,"aria-label":t("next")})));
  }
  function finding(r) {
    const primary=r.first || r.gaps[0];
    const notes=[...r.issues,...r.gaps].sort((a,b)=>a.step-b.step);
    const info=r.status==="pass"?"ok_detail":r.state_ok && r.issues.some(i=>i.code==="forbidden_write")?
      "hidden_detail":r.status==="incomplete"?"not_proven":null;
    const violations=notes.map((item,k)=>{
      const linked=entries(active.trace).some(e=>e.n===item.step);
      return el("li",{},linked?btn("finding-"+k,"inline",step(item.step),()=>pick(item.step)):step(item.step),
        " · ",item.row?[ref(item.row)," "]:null,t(item.code));
    });
    return el("section",{id:"finding",class:"finding "+r.status,"aria-live":"polite"},
      icon(r.status==="fail"?"bad":r.status==="pass"?"good":"warning"),
      el("div",{},
        el("div",{class:"overline"},r.first?t("first"):t("proof"),primary?" · "+step(primary.step):""),
        primary?el("h3",{},primary.row?[ref(primary.row)," · "]:null,t(primary.code)):null,
        info?el("p",{},t(info)):null,
        el("p",{class:"expected"},t("expected")," · ",t("result_"+r.expected)," ",ref(r.target)),
        notes.length||r.tool_errors.length?el("details",{class:"findings"},el("summary",{},t("all_findings")),
          el("ul",{},violations,r.tool_errors.map(e=>el("li",{},step(e.step)," · ",t("failed")," ",ref(e.row))))):null));
  }
  async function page() {
    const {task:c,trace}=active;
    const r=await L.evaluate(c,trace);
    const records=entries(trace);
    const current=r.first?.step ?? r.gaps[0]?.step ?? r.changes.at(-1)?.step;
    if(!records.some(e=>e.n===selected))selected=records.some(e=>e.n===current)?current:records.at(-1).n;
    const canShrink=trace.origin==="scripted" && r.status==="fail" && !fixed && !reduction && scenario==="rollback";
    const top=exercise?el("div",{class:"tools practice-actions"},
      el("p",{class:"caption"},t(fixed?"catalog_exact":"catalog_simple")),
      btn("rerun","button primary",t(fixed?"original":"catalog_reference"),rerun,fixed?"back":"play")):controls(r);
    const body=[top,assignment(c,r),
      el("div",{class:"work-grid"},
        el("div",{class:"left-col"},
          ledger(c,trace,r,records),finding(r)),
        el("div",{class:"right-col"},
          timeline(r,records),
          el("div",{class:"tools"},
            el("span",{class:"caption mode"},t(trace.origin)," · ",t(mode)),
            canShrink?btn("reduce","button subtle",t("reduce"),reduce,"funnel"):null),
          fixed?el("p",{class:"outcome-note"},t("corrected")):null,
          reduction?el("p",{class:"outcome-note"},t("reduced",{a:original.task.rows.length,
            b:c.rows.length,n:reduction.runs})):null)),
      el("details",{class:"how"},el("summary",{},t("how")),el("p",{},t("how_detail")))];
    return exercise?{body,reports:[{...r,mode}],items:[
      ["save-trace",t("save_trace"),()=>saveJSON("trace.json",trace)]
    ]}:body;
  }
  if(exercise)return Object.freeze({page});
  register("agent",{icon:"agent",render:page});
  return Object.freeze({exercise:workspacePage});
})();
