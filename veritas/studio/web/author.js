/* No-code table authoring. Changes create a new case and never re-use a bound score. */
"use strict";
globalThis.VeritasAuthor=(function editor(exercise=null){
  const {el,btn,badge,icon,t,byId,select,register,render,saveJSON,loadButton,flash,error}=Studio;
  const {check,eq,canonical}=VeritasFile,T=VeritasTable,V=VeritasVariants,P=VeritasProject;
  const sample=P.sample();
  let current=P.create(exercise?.task??sample),backup=null,original=null,revision=0,proof=0,advanced=false;
  const blank=()=>({status:"answer",value:"",unit:"",ids:"",json:"",paste:false});
  let draft=blank(),recipe="reorder";
  const ref=str=>el("bdi",{class:"ref",dir:"ltr"},str);
  const title=(label,symbol,...actions)=>el("div",{class:"panel-head"},el("h2",{},icon(symbol),t(label)),actions);
  const field=(id,label,node)=>el("label",{class:"field",for:id},el("span",{},t(label)),node);
  const picker=(id,label,options,choice,action)=>field(id,label,select(id,options,choice,action,t(label)));
  const hint=(label,symbol="info")=>el("div",{class:"panel-bottom"},icon(symbol),el("span",{},t(label)));
  const goTo=id=>{
    byId(id)?.focus({preventScroll:true});
    byId(id)?.scrollIntoView({block:"nearest"});
  };
  function setProject(value,focus,top=false,source=null) {
    revision++;
    backup={current,original};current=value;original=source;
    draft=blank();proof=0;
    return render(focus,!top);
  }
  function undo() {
    if(!backup)return;
    const saved=backup;
    setProject(saved.current,"undo",true,saved.original);
  }
  function change(mutator,focus) {
    try {
      const c=structuredClone(current.task);
      mutator(c);
      if(eq(c,current.task))return;
      return setProject(P.revise(current,c),focus);
    } catch {flash(t("invalid_action"),true);render(focus);}
  }
  function showCSV() {VeritasCSV.open();render("csv-0",false);}
  function cancelCSV(){VeritasCSV.close();render("table-import",false);}
  function useCSV(c) {
    const next=P.create(c);
    VeritasCSV.close();
    setProject(next,"table-op",true);
  }
  async function load(data) {
    const stamp=revision;
    if(data.schema===T.ANSWER)return submit(data);
    let next;
    if(data.schema==="veritas-variant-v1") {
      const task=await V.verify(current.task,data);
      next={...P.revise(current,task),variant:data,parent:current.task};
    } else next=await P.restore(data);
    if(stamp===revision)await setProject(next,"table-open",true);
  }
  function saveMenu(c,key,reports) {
    const snapshot=current;
    const last=snapshot.records.at(-1)?.response;
    return VeritasShare.menu(reports.length?P.summary(reports):null,[
      t("private"),
      ["save-project",t("save_project"),()=>saveJSON("Veritas-table.json",snapshot)],
      ["save-case",t("save_task"),()=>saveJSON("case.json",c)],
      ["save-key",t("answer_save_key"),()=>saveJSON("key.json",key)],
      last?["save-answer",t("answer_save"),()=>saveJSON("response.json",last)]:null,
      snapshot.variant?["save-variant",t("table_save_variant"),()=>saveJSON("variant.json",snapshot.variant)]:null,
      key.state==="ready"?["save-reader",t("save_reader"),async()=>saveJSON("reader.json",await T.reader(c))]:null
    ],t("data_warning"));
  }
  const tryExample=()=>checkAnswer({status:"answer",value:"490",unit:"CZK",citations:["P1"]});
  function bar(c,key,reports) {
    const example=eq(c,sample);
    const q=c.query;
    const criteria=q.selector==="all"?t("sel_all"):
      [t(q.selector==="join"?"sel_join":"col_"+q.selector)," = ",el("bdi",{},q.match)];
    return el("div",{class:"bar author-bar"},
      el("div",{class:"intro"},el("h1",{},t("query_"+q.op)),
        el("div",{class:"criterion"},icon("funnel"),el("span",{},criteria,
          q.as_of?[" · ",ref(q.as_of)]:null)),
        el("p",{class:"task-note"},t(example?"table_example_tip":"table_custom_tip")),
        example&&!reports.length?btn("quick-example","button primary",t("answer_trap"),tryExample,"play"):null),
      el("div",{class:"actions"},
        backup?btn("undo","icon-button",null,undo,"back",{"aria-label":t("undo"),title:t("undo")}):null,
        btn("table-import","button primary",t("table_import"),showCSV,"plus"),
        loadButton("table-open",load),saveMenu(c,key,reports)));
  }
  function rowToggle(c,k,permitted) {
    const id="cite-row-"+k;
    return el("label",{class:"check-cell",title:t("table_check",{id:k})},
      el("input",{type:"checkbox",id,checked:permitted.has(k),"aria-label":t("table_check",{id:k}),
        onchange:e=>{
          const checked=e.target.checked;
          change(next=>{
            next.exclude=next.exclude.filter(x=>x!==k);
            if(next.allow===null) {if(!checked)next.exclude.push(k);}
            else {
              next.allow=next.allow.filter(x=>x!==k);
              if(checked)next.allow.push(k);
            }
          },id);
        }}));
  }
  function grid(c,key,links) {
    const {allowed}=T.validate(c),rows=links?c.links:c.rows;
    const cols=links?["id","label","key"]:["id","label","value","unit",...(rows.some(r=>r.group!==null)?["group"]:[])];
    const label=links?"table_links":"table_input";
    return el("div",{class:"table-wrap data-grid",tabindex:0,role:"region","aria-label":t(label),id:links?"mappings":"facts"},
      el("table",{},el("thead",{},el("tr",{},cols.map(k=>el("th",{scope:"col",class:"column-"+k},t("col_"+k))),
        el("th",{scope:"col"},t("col_cite")))),
        el("tbody",{},rows.map(r=>{
          const active=!exercise&&(links?r.label===c.query.match:key.selected.includes(r.id));
          const off=!links&&T.inactive(c,r);
          const kind=active?"selected-row":"",blocked=off||!allowed.has(r.id);
          return el("tr",{class:kind+(blocked?" cannot-cite":""),"data-row":r.id},
            cols.map(k=>k==="id"?el("th",{scope:"row"},ref(r.id),
              active?el("span",{class:"sr"},t("table_selected")):null):
              el("td",{class:"column-"+k},
              r[k]!==null?el("bdi",{},r[k]):[el("span",{"aria-hidden":"true",class:"muted"},"—"),
                el("span",{class:"sr"},t("answer_missing"))],
              !links && k==="value"?el("span",{class:"folded"}," ",el("bdi",{},r.unit)):null,
              k==="label" && r.except_on?el("small",{class:"ev-note"},
                t("ev_except")," ",el("bdi",{dir:"ltr"},r.except_on)):null,
              !links && k==="label" && r.group!==null?
                el("span",{class:"folded group-line"},t("col_group")," ",el("bdi",{},r.group)):null)),
            el("td",{},off?el("span",{class:"eligibility no",title:t("date_exception")},
              icon("bad"),el("span",{class:"sr"},t("date_exception"))):
              exercise?el("span",{class:"eligibility "+(blocked?"no":"yes")},
              icon(blocked?"bad":"good"),el("span",{class:"sr"},t(blocked?"catalog_no":"catalog_yes"))):rowToggle(c,r.id,allowed)));
        }))));
  }
  function sourcePanel(c,key) {
    const {allowed}=T.validate(c);
    return el("section",{class:"panel studio-data"},
      title("table_input","table",el("span",{class:"caption"},t("table_count",{n:key.selected.length,total:c.rows.length}))),
      grid(c,key,false),
      c.links.length?[title("table_links","table"),grid(c,key,true),hint("table_link_tip")]:null,
      el("div",{class:"evidence-choice"},
        select("cite-mode",[["exclude",t("table_any")],["allow",t("table_only")]],c.allow===null?"exclude":"allow",
          v=>change(next=>{
            const ids=[...c.rows,...c.links].map(r=>r.id);
            next.allow=v==="allow"?[...allowed]:null;
            next.exclude=v==="exclude"?ids.filter(k=>!allowed.has(k)):[];
          },"cite-mode"),t("table_policy_mode")),
        el("p",{class:"caption"},t("table_evidence_tip"))));
  }
  // Keep the text field and its neighbours mounted during live matching. Replacing
  // the input on blur would cancel the click that moved focus, including Tab.
  function matchField(matchId,initial,list) {
    let before;
    const message=el("span",{id:"match-problem",class:"match-error",hidden:true,role:"status"},t("match_error"));
    const field=el("input",{type:"text",id:matchId,dir:"auto",list:list.id,value:initial,
      autocomplete:"off",maxlength:512,required:true,"aria-describedby":message.id});
    function hold(value) {
      for(const node of document.querySelectorAll(".author-work .right-col,.author-bar #exports"))
        node.inert=value;
    }
    function invalid(value) {
      message.hidden=!value;
      field.setAttribute("aria-invalid",String(value));
      hold(value);
    }
    function snapshot() {
      before={current,original,backup,proof,draft,recipe};
    }
    function refresh() {
      if(!field.isConnected)return;
      if(!before)snapshot();
      const value=field.value;
      if(value===current.task.query.match){invalid(false);return;}
      let next;
      try {
        const c=structuredClone(before.current.task);
        c.query.match=value;
        next=P.revise(before.current,c);
      } catch {
        invalid(true);
        return;
      }
      invalid(false);
      revision++;
      if(value===before.current.task.query.match) {
        ({current,original,backup,proof,draft,recipe}=before);
      } else {
        backup={current:before.current,original:before.original};
        current=next;original=null;draft=blank();proof=0;
      }
      hold(true);
      render("",true,(root,[bar,work,tail])=>{
        if(!field.isConnected)return false;
        root.querySelector(".author-bar").replaceWith(bar);
        for(const selector of [".studio-data",".right-col"])
          root.querySelector(selector).replaceWith(work.querySelector(selector));
        root.querySelector(".author-tail").replaceWith(tail);
        const designer=field.closest(".designer");
        designer.querySelector(".panel-bottom")?.remove();
        if(current.records.length)designer.append(hint("answer_new"));
        hold(!message.hidden);
        return true;
      });
    }
    field.addEventListener("focus",snapshot);
    field.addEventListener("input",e=>{if(!e.isComposing)refresh();});
    field.addEventListener("compositionend",refresh);
    field.addEventListener("keydown",e=>{
      if(e.key==="Enter"&&!e.isComposing){e.preventDefault();field.blur();}
    });
    field.addEventListener("blur",()=>{
      if(message.hidden)return;
      field.value=current.task.query.match;
      invalid(false);
      flash(t("match_error"),true);
    });
    return [field,list,message];
  }
  function policy(c) {
    const q=c.query;
    const selectorLabel=k=>t(k==="all"||k==="join"?"sel_"+k:"col_"+k);
    const values=selector=>Array.from(new Set((selector==="join"?current.mapping:c.rows)
      .map(r=>selector==="join"?r.label:r[selector]).filter(x=>x!==null)));
    const ops=T.OPS.map(k=>[k,t("op_"+k)]);
    const selectors=T.SELECTORS.filter(k=>k===q.selector||k==="all"||values(k).length).map(k=>[k,selectorLabel(k)]);
    const one=["lookup","minimum","maximum"].includes(q.op);
    const options=[["block",t("table_stop")],["report",t("table_report")]];
    const choices=q.selector==="all"?[]:values(q.selector);
    const matchId="table-match";
    const list=el("datalist",{id:"known-values"},choices.map(s=>el("option",{value:s})));
    const match=q.selector==="all"?null:matchField(matchId,q.match,list);
    const details=el("details",{class:"more-options",open:advanced,
      ontoggle:e=>{if(e.target.isConnected)advanced=e.target.open;}},
      el("summary",{},t("table_advanced")),el("div",{class:"columns"},
        picker("table-missing","table_null",options,q.on_missing,
          v=>change(next=>{next.query.on_missing=v;},"table-missing")),
        q.op==="lookup"?picker("table-conflict","table_disagree",options,q.on_conflict,
          v=>change(next=>{next.query.on_conflict=v;},"table-conflict")):null),
      el("p",{class:"caption"},t("table_proof_hint")," ",t("table_missing_hint")));
    return el("section",{class:"panel designer"},
      title("table_policy","funnel"),
      el("div",{class:"panel-body"},el("div",{class:"columns"},
        picker("table-op","table_operation",ops,q.op,v=>change(next=>{
          next.query.op=v;
          if(!["lookup","minimum","maximum"].includes(v))next.query.proof="all";
        },"table-op")),
        picker("table-selector","table_filter",selectors,q.selector,v=>change(next=>{
          next.query.selector=v;
          next.query.match=v==="all"?null:values(v)[0];
          next.links=v==="join"?current.mapping:[];
          const all=new Set([...next.rows,...next.links].map(r=>r.id));
          next.exclude=next.exclude.filter(k=>all.has(k));
          if(next.allow!==null) {
            next.allow=next.allow.filter(k=>all.has(k));
            if(v==="join")next.allow=next.allow.concat(next.links.map(r=>r.id));
          }
        },"table-selector")),
        q.selector==="all"?null:field(matchId,"table_match",match),
        q.as_of?field("table-date","ev_date",el("input",{type:"date",id:"table-date",dir:"ltr",required:true,
          min:"0001-01-01",max:"9999-12-31",value:q.as_of,onchange:e=>{
            const day=e.target.value;
            change(next=>{next.query.as_of=day;},"table-date");
          }})):null,
        one?picker("table-proof","table_proof",[["one",t("table_one")],["all",t("table_all")]],
          q.proof,v=>change(next=>{next.query.proof=v;},"table-proof")):
          el("div",{class:"field constant"},el("span",{},t("table_proof")),el("b",{},t("table_all")))),details),
      current.records.length?hint("answer_new"):null);
  }
  function preview(key) {
    const ready=key.state==="ready",n=key.groups.length;
    const picked=key.groups[proof]??[];
    const move=(d,id)=>{proof+=d;render(id);};
    return el("section",{class:"panel private-key"+(ready?"":" stop"),id:"private-key","aria-live":"polite"},
      title("table_private","lock",badge(ready?"pass":"incomplete",t(ready?"table_ready":"blocked"))),
      ready?el("div",{class:"key-value"},
        el("strong",{id:"key-value",dir:"auto"},key.status==="answer"?
          Studio.quantity(key.value,key.unit):t("answer_"+key.status)),
        el("div",{id:"key-ids",class:"chips"},picked.length?picked.map(id=>ref(id)):t("table_nocite"))):
        el("div",{class:"panel-body"},el("p",{id:"task-block"},t("reason_"+key.state)),el("p",{class:"caption"},t("table_blocked"))),
      n>1?el("div",{class:"nav-step"},
        btn("proof-prev","icon-button",null,()=>move(-1,"proof-prev"),"left",{disabled:!proof,"aria-label":t("previous")}),
        el("span",{class:"caption"},t("table_options",{n:proof+1,total:n})),
        btn("proof-next","icon-button",null,()=>move(1,"proof-next"),"right",{disabled:proof===n-1,"aria-label":t("next")})):null);
  }
  async function applyVariant() {
    const stamp=revision,from=current;
    try {
      const next=await P.vary(current,recipe);
      if(stamp!==revision)return;
      await setProject(next,"variant-revert",false,from);
      goTo("variant-revert");
    } catch(e) {error(e);}
  }
  function variants(c,key) {
    const v=current.variant;
    if(v) {
      const names={status:"status",value:"col_value",unit:"col_unit",groups:"source",selected:"table_selected",missing:"table_null"};
      return el("section",{class:"panel variation"},
        title("variant_"+v.recipe,"copy"),
        el("div",{class:"panel-body"},el("p",{},v.changed.length?t("table_variant_diff",
          {fields:v.changed.map(k=>t(names[k])).join(" · ")}):t("table_variant_same")),
          btn("variant-revert","button subtle",t("table_revert"),()=>setProject(original||P.revise(current,current.parent),"variant"),"back")));
    }
    const choices=V.available(c,key);
    if(!choices.length)return null;
    if(!choices.includes(recipe))recipe=choices[0];
    return el("section",{class:"panel variation"},title("table_variant","copy"),
      el("div",{class:"panel-body tools"},
        select("variant",choices.map(k=>[k,t("variant_"+k)]),recipe,v=>{recipe=v;},t("table_variant")),
        btn("variant-go","button subtle",t("table_variant_go"),applyVariant,"play")));
  }
  async function submit(response,raw=null) {
    const stamp=revision;
    const next=await P.add(current,response,raw);
    if(revision!==stamp)return;
    revision++;current=next;
    await render("table-verdict");
    goTo("table-verdict");
  }
  async function checkAnswer(example) {
    const stamp=revision,c=current.task;
    try {
      const raw=!example&&draft.paste?draft.json:null;
      const answer=example|| (draft.paste?P.manual(raw):{status:draft.status,
        value:draft.status==="answer"?draft.value:null,unit:draft.status==="answer"?draft.unit:null,
        citations:draft.ids.trim()?draft.ids.split(",").map(s=>s.trim()):[]});
      const entry=await T.response(c,answer,example?"scripted":"manual");
      if(revision===stamp)await submit(entry,raw);
    } catch(e) {flash(t(e.message==="full"?"answer_limit":"invalid_reply"),true);}
  }
  function verdict(reports,key) {
    const r=reports.at(-1), answer=current.records.at(-1).response.answer;
    const example=eq(current.task,sample)&&r.first?.code==="excluded_citation";
    const dimensions=[["col_value",r.value_ok],["col_unit",r.unit_ok],["source",r.citations_ok]];
    const first=r.first||r.gaps[0];
    return el("div",{id:"table-verdict",class:"table-verdict "+r.status,tabindex:-1,"aria-live":"polite"},
      el("div",{class:"tools"},badge(r.status,t(r.status)),el("span",{class:"caption"},t(r.origin))),
      r.value_ok!==null?el("div",{class:"tried-answer"},
        el("strong",{},answer.status==="answer"?Studio.quantity(answer.value,answer.unit):t("answer_"+answer.status)),
        el("div",{class:"chips"},answer.citations.length?answer.citations.map(ref):t("table_nocite"))):null,
      first?el("p",{},first.row?[ref(first.row)," · "]:null,t(first.code)):null,
      !exercise?Studio.proofDiff(key,answer,r):null,
      example?el("p",{class:"example-explanation"},t("explain_p1")):null,
      el("div",{class:"checks"},dimensions.map(([label,ok])=>
        el("span",{class:ok===null?"unverified":ok?"yes":"no"},
          icon(ok===null?"warning":ok?"good":"bad"),t(label),el("span",{class:"sr"},t(ok===null?"unknown":ok?"right":"wrong"))))),
      btn("quick-share","button subtle",t("share")+" · JSON",()=>VeritasShare.download(P.summary(reports)),"save"));
  }
  function history(reports) {
    if(!reports.length)return null;
    return el("details",{class:"history"},el("summary",{},t("answer_history",{n:reports.length})),
      el("ol",{},reports.map((r,i)=>{
        const entry=current.records[i];
        const raw=entry.raw??canonical(entry.response.answer);
        return el("li",{},el("div",{class:"tools"},badge(r.status,t(r.status)),el("span",{},t(r.origin))),
          el("pre",{dir:"ltr"},raw),
          [...r.issues,...r.gaps].map(item=>el("p",{},item.row?[ref(item.row)," · "]:null,t(item.code))));
      })),btn("answers-clear","button subtle",t("answer_restart"),()=>setProject({...current,records:[]},"answer-grade",false,original),"back"));
  }
  function form(key,reports) {
    const editable=!draft.paste;
    const area=el("textarea",{id:"answer-json",dir:"ltr",rows:4,spellcheck:"false",maxlength:65536,
      "aria-label":"JSON",placeholder:'{"status":"answer","value":"…","unit":"…","citations":["…"]}',
      autocomplete:"off",oninput:e=>{draft.json=e.target.value;}},draft.json);
    const input=(k,name,max,opts={})=>field("answer-"+k,name,el("input",{id:"answer-"+k,
      type:"text",value:draft[k],maxlength:max,autocomplete:"off",dir:"auto",spellcheck:"false",
      oninput:e=>{draft[k]=e.target.value;},...opts}));
    const statuses=["answer","missing","conflict","abstain"];
    const full=reports.length>=32;
    return el("section",{class:"panel test-answer"},
      title("table_try","play",el("div",{class:"segment",role:"group","aria-label":t("answer_form")},
        [false,true].map(k=>btn(k?"use-json":"use-form","seg",k?"JSON":t("answer_form"),()=>{
          draft.paste=k;render(k?"answer-json":"answer-status");
        },null,{"aria-pressed":String(draft.paste===k)})))),
      !full?el("div",{class:"panel-body"},
        editable?el("div",{class:"columns"},
          picker("answer-status","status",statuses.map(s=>[s,t("answer_"+s)]),draft.status,v=>{
            draft.status=v;render("answer-status");
          }),draft.status==="answer"?[input("value","col_value",32,{inputmode:"decimal"}),input("unit","col_unit",128)]:null,
          input("ids","answer_ids",17000)):area,
        el("div",{class:"tools"},
          btn("answer-grade","button primary",t("answer_grade"),()=>checkAnswer(null),"good"),
          eq(current.task,sample)?btn("answer-trap","button subtle",t("answer_trap"),tryExample):null,
          btn("answer-reference","button subtle",t("answer_reference"),()=>checkAnswer(T.solution(key,proof)))),
        el("p",{class:"caption"},t("answer_manual"))):hint("answer_limit","warning"),
      reports.length?[verdict(reports,key),history(reports)]:null);
  }
  async function page() {
    if(VeritasCSV.active())return VeritasCSV.page(useCSV,cancelCSV);
    const state=current,c=state.task;
    const key=await T.derive(c);
    const reports=await Promise.all(state.records.map(r=>T.score(c,r.response)));
    if(state!==current)return [];
    return [bar(c,key,reports),
      el("div",{class:"author-work"},
        el("div",{class:"left-col"},sourcePanel(c,key),policy(c)),
        el("div",{class:"right-col"},preview(key),key.state==="ready"?form(key,reports):null,variants(c,key))),
      el("div",{class:"tools author-tail"},!eq(c,sample)?
        btn("table-demo","button subtle",t("table_example"),()=>setProject(P.create(sample),"table-import",true),"back"):null,
        el("span",{class:"caption"},icon("lock")," ",t("data_warning")))];
  }
  if(exercise) {
    let revealed=false;
    const c=exercise.task, q=c.query;
    async function practicePage() {
      const state=current, key=await T.derive(c);
      check(key.state==="ready");
      const reports=await Promise.all(state.records.map(r=>T.score(c,r.response)));
      const criteria=q.selector==="all"?t("sel_all"):
        [t(q.selector==="join"?"sel_join":"col_"+q.selector)," = ",el("bdi",{},q.match)];
      const detail=el("section",{class:"panel studio-data"},
        title("table_input","table"),grid(c,key,false),
        c.links.length?[title("table_links","table"),grid(c,key,true),hint("table_link_tip")]:null,
        hint("catalog_permissions"));
      const last=state.records.at(-1)?.response;
      const items=last?[
        ["save-answer",t("answer_save"),()=>saveJSON("response.json",last)],
        ["save-project",t("save_project"),()=>saveJSON("Veritas-table.json",state)]
      ]:[];
      return {reports,items,body:[
        el("section",{class:"panel practice-task"},
          el("div",{},el("span",{class:"overline"},t("catalog_prompt")),
            el("h1",{},t("query_"+q.op)),el("div",{class:"criterion"},icon("funnel"),el("span",{},criteria))),
          el("div",{class:"practice-rules"},el("strong",{},t("table_proof")+" · "+t(q.proof==="all"?"table_all":"table_one")),
            el("p",{class:"caption"},t(q.op==="lookup"?(q.proof==="one"?"catalog_lookup":"table_proof_hint"):
              q.op==="mean"?"table_missing_hint":"catalog_math")))),
        el("div",{class:"author-work"},
          el("div",{class:"left-col"},detail,VeritasLibrary.references(exercise)),
          el("div",{class:"right-col"},form(key,reports),
            btn("reveal-key","button subtle",t(revealed?"catalog_hide":"catalog_reveal"),()=>{
              revealed=!revealed;render("reveal-key");
            },"lock",{"aria-expanded":String(revealed)}),
            revealed?preview(key):null))]};
    }
    return Object.freeze({page:practicePage});
  }
  register("studio",{icon:"table",render:page,foot:()=>t("table_foot")});
  const untouched=()=>!revision && !VeritasCSV.active() && !advanced && recipe==="reorder" && eq(draft,blank());
  return Object.freeze({project:()=>structuredClone(current),load,exercise:editor,untouched});
})();
