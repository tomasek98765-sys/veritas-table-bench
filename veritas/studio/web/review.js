"use strict";
globalThis.VeritasReview=(()=>{
  const {el,btn,badge,icon,t,code,select,register,go,render,saveJSON,loadButton,flash,error}=Studio;
  const {check,TABLE}=VeritasFile, D=VeritasCompare, T=VeritasTable;
  const sets=new Map([["fixture",VData.fixture]]);
  const cached=new WeakMap();
  let selected="fixture", group="all",index=0,repeat=0,serial=0;
  const toText=obj=>typeof obj==="string"?obj:JSON.stringify(obj,null,2);
  const raw=obj=>el("pre",{tabindex:"0",dir:"ltr"},toText(obj));
  const bdi=(s,cls)=>el("bdi",{class:cls},s);
  const letter=side=>side==="left"?"A":"B";
  const issue=code=>code.startsWith("transport_")?t("compare_no_reply")+" · "+code.slice(10):t(code);
  const points=x=>(x/100).toLocaleString(code(),{maximumFractionDigits:1})+"%";
  const proof=ids=>ids.length?ids.map(id=>bdi(id,"ref")):t("table_nocite");
  const heading=(text,ctrl)=>el("div",{class:"panel-head"},el("h2",{},icon("compare"),text),ctrl);
  const details=(title,...body)=>el("details",{class:"audit-more"},el("summary",{},title),...body);
  const pairType=(r,i)=>{
    const a=r.left.rows[i].status,b=r.right.rows[i].status;
    if(![a,b].every(v=>["pass","fail"].includes(v)))return "ungraded";
    return a===b?(a==="pass"?"both":"neither"):(a==="pass"?"left_only":"right_only");
  };
  function indices(r,filter=group) {
    return r.left.rows.map((_,i)=>i).filter(i=>filter==="all"||pairType(r,i)===filter);
  }
  async function verified(data) {
    if(!cached.has(data))cached.set(data,D.analyze(data));
    return await cached.get(data);
  }
  function selectRecord(name,r,i) {
    selected=name;group="all";repeat=0;
    const first=r.left.rows.findIndex((_,j)=>["right_only","left_only"].includes(pairType(r,j)));
    index=i??(first<0?0:first);
    check(Number.isInteger(index)&&index>=0&&index<r.total);
  }
  async function load(data) {
    const n=++serial;
    const r=await verified(data);
    if(n!==serial)return;
    // Keep the paired-date warning for exactly reproduced exports. Matching just
    // the case names could give an unrelated run the original pilot's provenance.
    const name="citations_"+r.axis, original=sets.get(name);
    if(original&&data.cases.length===original.cases.length&&VeritasFile.eq(data,original)){
      selectRecord(name,r);
    }else{
      sets.set("custom",data);selectRecord("custom",r);
    }
    await render("study",false);
  }
  async function choose(name,i,fromLibrary=false) {
    const n=++serial;
    try {
      check(sets.has(name));
      const r=await verified(sets.get(name));
      if(n!==serial)return;
      selectRecord(name,r,i);
      if(fromLibrary)await go("compare");else await render("study",false);
    } catch(e){error(e);}
  }
  function names(data,side) {
    if(data===VData.fixture)return t("compare_fixture_"+letter(side).toLowerCase());
    const cfg=data.cases[0][side][0].config;
    return cfg.model.replace(/\.gguf$/i,"");
  }
  const isCitation=name=>name==="citations_model"||name==="citations_instruction";
  const studyTitle=name=>isCitation(name)?t("ev_tab")+" · "+t("compare_title_"+name.slice("citations_".length)):t("compare_title_"+name);
  function bar(data,r) {
    const options=[...sets.keys()].map(k=>[k,k==="custom"?t("your_project"):k==="fixture"?
      t("compare_example"):studyTitle(k)]);
    const pilot=["model","instruction"].includes(selected);
    return el("div",{class:"bar review-bar"},
      el("label",{class:"scenario"},el("span",{class:"overline"},t("compare_mode")),
        select("study",options,selected,k=>choose(k),t("compare_mode"))),
      el("div",{class:"actions"},loadButton("review-open",load,t("compare_open")),
        VeritasShare.menu(r,pilot?VeritasBenchmark.downloads():[t("private"),
          ["review-save",t("compare_save"),()=>saveJSON("review.json",data)],
          ["review-task",t("save_task"),()=>saveJSON("case.json",data.cases[index].task)],
          ...D.sides.map(s=>["review-"+s,t("compare_all_inputs")+" · "+letter(s),
            ()=>saveJSON("session-"+letter(s)+".json",data.cases[index][s][repeat])])],t(pilot?"bench_credit":"compare_private"))));
  }
  function settings(data,r) {
    return details(t("compare_settings"),
      el("div",{class:"pair-grid"},D.sides.map(s=>{
        const cfg=data.cases[0][s][0].config;
        return el("section",{},el("h3",{},letter(s)+" · ",bdi(cfg.model)),
          el("p",{},t("compare_instruction")),raw(cfg.instruction||t("compare_base")),
          raw(Object.fromEntries(Object.entries(cfg).filter(([k])=>k!=="instruction"))));
      })),
      el("p",{class:"caption"},t("compare_variants")+" · "+r.repeats+". "+t("compare_how"),
        isCitation(selected)?null:" "+t("compare_limit")));
  }
  function metrics(data,r) {
    const origin=r.left.rows[0].origin,demo=data===VData.fixture;
    const supplement=isCitation(selected);
    const title=demo?t("compare_title_fixture"):studyTitle(supplement?selected:r.axis);
    return el("section",{class:"panel compare-overview"},
      el("div",{class:"overview-copy"},
        el("span",{class:"overline"},t(origin)+" · "+t("replay")),
        el("h1",{id:"compare-title"},title),
        el("p",{},t(demo?"compare_fixture":supplement?"ev_scope":"compare_source"))),
      !demo?el("div",{class:"score-pair"},D.sides.map(s=>{
        const side=r[s],num=side.counts.pass, range=side.wilson95_bp.map(points).join(" – ");
        return el("div",{class:"score-side"},
          el("div",{class:"score-model"},el("strong",{},letter(s)),bdi(names(data,s))),
          el("div",{class:"score-value"},el("strong",{id:"score-"+s,dir:"ltr"},num+" / "+r.total),t("pass")),
          el("progress",{max:r.total,value:num,"aria-label":t("compare_total")+" · "+letter(s)}),
          !supplement?el("p",{class:"caption"},t("compare_interval")+" · ",el("bdi",{dir:"ltr"},range)):null,
          r.repeats>1?el("p",{class:"caption"},t("compare_attempts")+" · ",el("bdi",{dir:"ltr"},side.all_attempts.counts.pass+
            " / "+side.all_attempts.total)):null);
      })):null,
      !demo?el("div",{class:"outcomes"},
        el("b",{},t("compare_delta",{n:r.difference,total:r.total})),
        Object.entries(r.paired).map(([k,n])=>el("span",{},t("compare_"+k)+" ",el("strong",{},n)))):null,
      settings(data,r));
  }
  function filters(data,r) {
    const visible=indices(r);
    const pick=(n,focus)=>{
      index=Number(n);repeat=0;render(focus);
    };
    const opts=[["all",r.total],...Object.entries(r.paired)].filter(([,n])=>n)
      .map(([k,n])=>[k,t("compare_"+k)+" ("+n+")"]);
    const move=(d,id)=>{
      const next=visible[visible.indexOf(index)+d];
      if(next!==undefined)pick(next,visible[visible.indexOf(next)+d]===undefined?"review-case":id);
    };
    if(r.total===1&&r.repeats===1)return null;
    return el("div",{class:"review-options"},
      r.total>1?el("label",{class:"field"},el("span",{},t("compare_group")),
        select("review-filter",opts,group,k=>{group=k;pick(indices(r)[0],"review-filter");},t("compare_group"))):null,
      r.total>1?el("div",{class:"field"},el("span",{},t("report_case")),
        el("div",{class:"pager"},
          btn("case-prev","icon-button","",()=>move(-1,"case-prev"),"left",{
            "aria-label":t("compare_previous"),disabled:index===visible[0]}),
          select("review-case",visible.map(i=>[String(i),(i+1)+" · "+data.cases[i].task.id]),
            String(index),v=>pick(v,"review-case"),t("report_case")),
          btn("case-next","icon-button","",()=>move(1,"case-next"),"right",{
            "aria-label":t("compare_next"),disabled:index===visible.at(-1)}))):null,
      r.repeats>1?el("label",{class:"field"},el("span",{},t("attempts")),
        select("review-repeat",Array.from({length:r.repeats},(_,j)=>[String(j),t("compare_trial",{n:j+1})]),
          String(repeat),v=>{repeat=Number(v);render("review-repeat");},t("attempts"))):null);
  }
  function question(c) {
    const q=c.query;
    if(c.rules!==TABLE)return [
      t("instruction",{company:"\u2068"+q.company+"\u2069",amount:"\u2066"+q.amount+" "+q.currency+"\u2069"}),
      q.invoice?[" · ",bdi(q.invoice,"ref")]:null];
    return [t("query_"+q.op)," · ",t((["all","join"].includes(q.selector)?"sel_":"col_")+q.selector),
      q.match!==null?[" = ",bdi(q.match,"ref")]:null,q.as_of?[" · ",bdi(q.as_of,"ref")]:null];
  }
  function evidenceRows(c,key) {
    const table=c.rules===TABLE;
    const cols=table?["col_id","col_label","col_value","col_unit","col_group","source"]:
      ["invoice","company","amount","col_unit","status"];
    const allowed=id=>!c.exclude.includes(id)&&(!c.allow||c.allow.includes(id));
    const witnesses=new Set(key?.groups.flat()??[]);
    const citations=D.sides.map(s=>{
      const r=sets.get(selected).cases[index][s][repeat];
      return new Set(r.reason==="complete"&&Array.isArray(r.evidence.answer?.citations)?
        r.evidence.answer.citations:[]);
    });
    const rows=c.rows.map(r=>{
      const off=table&&T.inactive(c,r),ok=!table||allowed(r.id)&&!off, part=witnesses.has(r.id);
      const kind=!ok?"forbidden":part?"allowed":"irrelevant";
      const names=D.sides.filter((_,i)=>citations[i].has(r.id)).map(letter);
      const permitted=el("span",{class:"proof-state "+(!ok?"no":part?"yes":"maybe")},
        icon(!ok?"bad":part?"good":"info"),t(off?"date_exception":!ok?"proof_banned":part?"proof_part":"proof_other"));
      const td=(col,value)=>el("td",{"data-title":t(col)},value);
      return el("tr",{class:table&&names.length?kind:""},
        el("th",{scope:"row","data-title":t(cols[0])},bdi(r.id,"ref")),td(cols[1],[bdi(table?r.label:r.company),
          r.except_on?el("small",{class:"ev-note"},t("ev_except")," ",bdi(r.except_on)):null,
          names.length?el("small",{class:"used-by"},
          t("proof_used",{who:names.join(" + ")})):null]),
        td(cols[2],bdi(table?r.value??"—":r.amount)),td(cols[3],bdi(table?r.unit:r.currency)),
        td(cols[4],bdi(table?r.group??"—":t(r.status))),table?td("col_cite",permitted):null);
    });
    return el("div",{class:"table-wrap review-table"+(table?" evidence-data":""),role:"region",tabindex:0,"aria-label":t("table_input")},
      el("table",{},el("thead",{},el("tr",{},cols.map(k=>el("th",{scope:"col"},t(k))))),el("tbody",{},rows)));
  }
  function taskPanel(item,key) {
    const c=item.task,s=item.left[repeat],table=c.rules===TABLE;
    return el("section",{class:"panel task-review"},heading(question(c),
        el("span",{class:"caption"},t("report_case")+" "+(index+1)+" · ",bdi(c.id,"ref"))),
      evidenceRows(c,key),
      table&&["model","instruction"].includes(selected)?
        details(t("bench_cells"),el("p",{},t("bench_source")),
          raw(VData.pilot.tasks[index].item.sources),raw(VData.pilot.credit)):null,
      table&&c.links.length?details(t("table_links"),raw(c.links)):null,
      el("div",{class:"review-key"},
        el("span",{class:"overline"},t("expected")),
        table?[el("strong",{},key.status==="answer"?Studio.quantity(key.value,key.unit):t("answer_"+key.status)),
          el("span",{class:"chips"},proof(key.groups[0])),
          key.groups.length>1?details(t("table_options",{n:1,total:key.groups.length}),raw(key.groups)):null]:
          [el("strong",{},t("result_"+(s.controls.clarification?"paid":s.result.expected))),
           bdi(s.controls.clarification||s.result.target||"—","ref")]),
      details(t("compare_input"),raw(s.initial),item.right[repeat].initial[0].content!==s.initial[0].content?
        raw(item.right[repeat].initial):null,raw(c),!table?el("p",{},t("compare_controls")):null,
        !table?raw(s.controls):null));
  }
  function chip(label,v) {
    return el("div",{class:"check-item "+(v===null?"maybe":v?"yes":"no")},
      icon(v===null?"warning":v?"good":"bad"),t(label),el("span",{class:"sr"},t(v===null?"unknown":v?"right":"wrong")));
  }
  function resultCard(data,side,key) {
    const record=data.cases[index][side][repeat],r=record.result,table=r.rules===TABLE;
    const answer=record.evidence.answer, bad=r.first||r.gaps[0];
    const valid=answer&&!r.issues.some(f=>f.code==="invalid_reply");
    const dimensions=table?[chip("col_value",r.value_ok),chip("col_unit",r.unit_ok),chip("source",r.citations_ok)]:
      [chip("final",r.state_ok),el("span",{},t("writes")+" / "+t("attempts")+" · ",el("bdi",{dir:"ltr"},r.successful+" / "+r.attempts))];
    const description=valid?
      (table?(answer.status==="answer"?Studio.quantity(answer.value,answer.unit):t("answer_"+answer.status)):
        [t("result_"+answer.action)," ",bdi(answer.id||"")]):"—";
    const rawTurns=record.turns.map(turn=>el("div",{class:"turn"},
      el("p",{},t("at",{n:turn.index})+" · ",bdi(turn.output.finish)),
      raw(turn.output.content??t("compare_no_reply")),
      turn.tool?raw({result:turn.tool}):null));
    return el("section",{class:"panel side-card",id:"answer-"+side},
      el("div",{class:"panel-head"},el("h2",{},el("span",{class:"arm"},letter(side)),bdi(names(data,side))),
        badge(r.status,t(r.status))),
      el("div",{class:"response-pair"},el("strong",{},description),
        el("div",{class:"chips"},valid?proof(answer.citations):null)),
      el("div",{class:"pair-checks"},dimensions),
      el("div",{class:"review-reason "+r.status},icon(bad?"warning":"good"),
        bad?el("span",{},bad.row?[bdi(bad.row,"ref")," · "]:null,issue(bad.code),
          !table?" "+t("at",{n:bad.step}):null):t("pass")),
      table&&valid?Studio.proofDiff(key,answer,r):null,
      details(t("compare_raw"),rawTurns),
      details(t("compare_all_inputs"),raw(record)));
  }
  async function page() {
    const data=sets.get(selected),r=await verified(data);
    const item=data.cases[index],key=item.task.rules===TABLE?await T.derive(item.task):null;
    return [bar(data,r),el("div",{class:"comparison-work"},metrics(data,r),filters(data,r),
      el("div",{class:"pair-grid",id:"compare-outcomes","aria-live":"polite"},D.sides.map(s=>resultCard(data,s,key))),
      taskPanel(item,key),details(t("compare_guide"),el("p",{},t("compare_help")),
        raw("python -m veritas.studio compare runs/a runs/b --out runs/report --private-out runs/private")),
      el("p",{class:"caption"},t("compare_evidence")))];
  }
  function add(name,data) {
    check((["model","instruction"].includes(name)||isCitation(name))&&!sets.has(name));
    sets.set(name,data);
  }
  register("compare",{icon:"compare",render:page,foot:()=>t("compare_foot")});
  return Object.freeze({add,verified,show:(name,i)=>choose(name,i,true)});
})();
