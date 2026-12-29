// An archive viewer and an isolated, in-memory scratchpad for each original request.
// The location can select known controls. A reply is never read from or written to it.
const SignalReplay=(()=>{
  const {cases,models,modelOrder,labels,topics}=RecordingData;
  const params=new URLSearchParams(location.search);
  const known=(obj,key)=>Object.prototype.hasOwnProperty.call(obj,key);
  const drafts=new Map();
  let selected=known(cases,params.get("replay"))?params.get("replay"):"";
  let key=[...modelOrder,"own"].includes(params.get("model"))?params.get("model"):"qwen";
  let full=false;
  const words=()=>labels[S.ui];
  const current=()=>({sample:cases[selected],key});
  const reading=row=>bdi(localDecimal(row.value)+" "+row.unit,"ltr");
  // Browsers can stop accepting history writes after rapid filter changes.
  // Render each selection now, but combine bursts into one trailing URL update.
  // The explicit copy link always uses the current selection, even during a burst.
  let pending=0, lastWrite=-Infinity;
  function writeLocation() {
    pending=0;
    lastWrite=performance.now();
    try {
      const url=new URL(location.href);
      for (const name of ["replay","model","try","models","study","guide","case","set","table","reader"])
        url.searchParams.delete(name);
      if (selected) {
        url.searchParams.set("replay",selected);
        if (key!=="qwen") url.searchParams.set("model",key);
      }
      if (url.href!==location.href) history.replaceState(null,"",url);
    } catch { /* Local files may disallow URL changes. All controls still work. */ }
  }
  function sync(immediate=false) {
    clearTimeout(pending);
    const remaining=450-(performance.now()-lastWrite);
    if (immediate||remaining<=0) writeLocation();
    else pending=setTimeout(writeLocation,Math.ceil(remaining));
  }
  function leave() {
    if (!selected) return;
    selected="";
    sync(true);
  }
  function open(caseId="s09",model="qwen") {
    selected=known(cases,caseId)?caseId:"s09";
    key=model==="own"||known(models,model)?model:"qwen";
    full=false;
    sync(true);
    paint("heading");
  }
  function invite() {
    const w=words(), value=cases.s09.item.gold;
    const glyph=el("span","replay-sample",
      el("span","",icon("check"),reading(value)),el("span","",icon("cross"),reading(value)));
    glyph.setAttribute("aria-hidden","true");
    const text=el("span","replay-hook",bdi("Signal-48 · Qwen3","ltr"),el("strong","",w.wrongRow));
    const action=el("span","replay-start",w.play,icon("arrow"));
    return button(el("span","replay-inner",glyph,text,action),"replay-open",open,"replay-invite");
  }
  function explanation(text,sample) {
    const part=document.createDocumentFragment();
    const values={...sample.item.query,row:sample.byLabel};
    for (const chunk of text.split(/(\{[a-z]+\}|SVP-\d+|\banswer\b|\bnull\b)/g)) {
      if (chunk.startsWith("{")) part.append(bdi(values[chunk.slice(1,-1)],"ltr","replay-term"));
      else part.append(/^(SVP-\d+|answer|null)$/.test(chunk)?bdi(chunk,"ltr","replay-term"):chunk);
    }
    return part;
  }
  // The axes are checked to form a complete 4 x 3 x 2 x 2 grid at build time.
  // Change exactly one dimension. Never translate or reconstruct a model prompt.
  function related({topic,style,lang,status}) {
    const now=cases[selected];
    return Object.keys(cases).find(id=>{
      const c=cases[id];
      return c.topic===(topic||now.topic)&&c.style===(style||now.style)&&
        c.item.lang===(lang||now.item.lang)&&c.item.gold.status===(status||now.item.gold.status);
    });
  }
  function switchCase(id,focus) {
    selected=id;
    sync();
    paint(focus,true);
  }
  function choose(id,value,label,active,apply) {
    const node=button(label,id+"-"+value,()=>{
      if (active) return;
      apply(value);
      sync();
      paint(node.id,true);
    },"replay-choice");
    node.setAttribute("aria-pressed",String(active));
    return node;
  }
  function selector(label,nodes) {
    const box=el("div","replay-choices",...nodes);
    box.setAttribute("role","group");
    box.setAttribute("aria-label",label);
    return box;
  }
  function browse() {
    const w=words();
    const options=Object.entries(cases).map(([id,c])=>[id,[id,c.item.lang.toUpperCase(),c.unit].join(" · ")]);
    const all=select("replay-index",options,selected,x=>switchCase(x,"replay-index"));
    all.dir="ltr";
    for (const option of all.options) {
      const c=cases[option.value];
      option.title=[w[c.topic],c.item.gold.status==="answer"?w.ties:t[c.item.gold.status],
                    c.excluded?w.withSkip:w.direct].join(" · ");
    }
    return el("div","replay-index",labelFor(w.chooseCase,all.id),all);
  }
  function filters(sample) {
    const w=words(), status=sample.item.gold.status;
    const states=selector(t.status,["answer","conflict","unknown"].map(value=>
      choose("replay-kind",value,value==="answer"?w.ties:t[value],status===value,
        x=>{selected=related({status:x});})));
    const topic=select("replay-topic",topics.map(x=>[x,w[x]]),sample.topic,
      x=>switchCase(related({topic:x}),"replay-topic"));
    topic.setAttribute("aria-label",t.build);
    return el("div","replay-filters",states,topic);
  }
  function jump(id,label,target,glyph) {
    return button(label,id,()=>{
      const node=get(target);
      node.focus({preventScroll:true});
      node.scrollIntoView({block:"start"});
    },"link replay-jump",glyph);
  }
  function question(sample) {
    const w=words(), {item}=sample;
    const choices=selector(w.question,["cs","en"].map(lang=>{
      const id=related({lang});
      return choose("replay-case",id,mark(bdi(catalog[lang].name+" · "+id,"ltr"),lang),
                    selected===id,x=>{selected=x;});
    }));
    const wording=check("replay-skip",w.withSkip,Boolean(sample.excluded),
      on=>switchCase(related({style:on?"excluded":"direct"}),"replay-skip"));
    const text=mark(tag(el("p","replay-text",item.question),"replay-question"),item.lang);
    const box=el("div","replay-question",el("div","caption",w.question),
      el("div","replay-modes",choices,wording),text);
    if (item.lang!==S.ui) {
      if (["s09","s10"].includes(selected)) box.append(el("p","help",explanation(w.brief,sample)));
      else {
        const hint=el("p","help","ID ",bdi(item.query.id,"ltr")," · ",t.label," ",bdi(item.query.label,"ltr"));
        if (sample.excluded) hint.append(" · ",w.excluded," ",bdi(sample.excluded,"ltr"));
        box.append(hint);
      }
    }
    return box;
  }
  function evidence(sample,rows,result) {
    const w=words(), required=sample.item.gold.citations;
    const cited=result?.prediction?.citations||[];
    const focus=new Set([...sample.tied,...cited,sample.byCode,sample.byLabel,sample.excluded]);
    const body=el("tbody");
    const head=el("tr");
    for (const label of ["ID · "+t.label,t.value,t.status]) {
      const th=el("th","",label);
      th.scope="col";
      head.append(th);
    }
    const grid=tag(el("table","replay-grid",el("thead","",head),body),"replay-rows");
    grid.setAttribute("aria-labelledby","replay-question");
    for (const row of rows) {
      if (!full&&!focus.has(row.id)) continue;
      const wanted=required.includes(row.id), used=cited.includes(row.id);
      const witness=sample.item.gold.status!=="answer"&&
        (sample.byCode===row.id?"byCode":sample.byLabel===row.id?"byLabel":"");
      const falseSupport=sample.item.gold.status==="conflict"&&result?.prediction?.status==="answer";
      const role=used&&(!wanted||falseSupport)?"cited":used?"both":witness?"witness":wanted?"expected":
        sample.excluded===row.id?"excluded":sample.tied.includes(row.id)?"sameValue":"";
      const title=el("th","",bdi(row.id,"ltr"),el("span","",bdi(row.label,"ltr")));
      title.scope="row";
      const status=el("td","replay-role");
      if (role) {
        if (witness) status.append(el("span","replay-witness",w[witness]));
        if (role!=="witness") {
          if (used||wanted) status.append(icon(role==="cited"?"cross":"check")," ");
          status.append(w[role]);
        }
      }
      const line=el("tr",role?"is-"+role:"",title,el("td","",reading(row)),status);
      line.dataset.row=row.id;
      body.append(line);
    }
    const toggle=button(el("span","",full?w.focus:w.all," · ",stat(body.rows.length,rows.length)),
      "replay-table",()=>{
        full=!full;
        grid.parentNode.replaceChildren(...evidence(sample,rows,result));
        get("replay-table").focus({preventScroll:true});
        get("replay-table").scrollIntoView({block:"nearest"});
      },"link","table");
    toggle.setAttribute("aria-controls",grid.id);
    toggle.setAttribute("aria-expanded",String(full));
    return [el("div","replay-row-tools",toggle),grid];
  }
  function parts(sample,result,archived) {
    const {gold}=sample.item, {prediction,errors}=result;
    const decision=prediction.status===gold.status&&!errors.includes("wrong_value")&&!errors.includes("wrong_unit");
    const numeric=decision&&prediction.status==="answer";
    const citations=prediction.citations;
    const grounded=!errors.includes("missing_citations")&&!errors.includes("bad_citations");
    // An unsupported guess with no cited rows must not earn a green evidence badge.
    const evidence=!decision&&!gold.citations.length&&!citations.length?null:grounded;
    const value=prediction.status==="answer"?(archived?localDecimal(prediction.value):prediction.value)
      +" "+prediction.unit:t[prediction.status];
    const label=prediction.status==="answer"&&gold.status==="answer"?t.value+" · "+t.unit:t.status;
    return {decision,numeric,citations,evidence,value,label};
  }
  function overview(sample,result) {
    // The full table and the detailed verdict stack on narrow screens. Show the real
    // first reply before scrolling. Personal drafts never appear in this shortcut.
    const w=words();
    const content=el("span","replay-overview"), spoken=[w.jumpScore];
    if (result) {
      content.append(bdi(models[key].name.split(" ")[0],"ltr"));
      spoken.push(models[key].name);
      if (result.failure) {
        content.append(el("span","is-bad",t[result.failure]));
        spoken.push(t[result.failure]);
      }
      else {
        const {decision,evidence,citations,value,label}=parts(sample,result,true);
        for (const [pass,text,field] of [[decision,value,label],[evidence,citations.join(" · ")||"—",t.citations]]) {
          const item=el("span",pass===null?"is-plain":pass?"is-good":"is-bad");
          spoken.push(field,text);
          if (pass!==null) {
            const symbol=icon(pass?"check":"cross");
            spoken.push(pass?t.correct:t.incorrect);
            item.append(symbol);
          }
          item.append(bdi(text));
          content.append(item);
        }
      }
    } else {
      content.append(w.open);
      spoken.push(w.open);
    }
    const action=jump("replay-to-score",content,"replay-stage","arrow");
    action.setAttribute("aria-controls","replay-stage");
    action.setAttribute("aria-label",spoken.join(" · "));
    action.title=w.jumpScore;
    return action;
  }
  function scoreCell(kind,name,value,pass) {
    const cell=el("div","replay-detail "+(pass===null?"is-plain":pass?"is-good":"is-bad"),
      el("span","",name),el("strong","",value));
    if (pass!==null) {
      const status=el("span","replay-mark",icon(pass?"check":"cross"));
      status.setAttribute("role","img");
      status.setAttribute("aria-label",pass?t.correct:t.incorrect);
      cell.append(status);
    }
    return tag(cell,"replay-"+kind);
  }
  function verdict(sample,result,archived) {
    const w=words(), {prediction,errors,passed,failure}=result;
    const proof=tag(el("div","replay-proof"),"replay-verdict");
    proof.tabIndex=-1;
    proof.setAttribute("role","status");
    let title,reason;
    const {gold}=sample.item;
    const explanationKey=gold.status==="conflict"?"conflictReason":gold.status==="unknown"?
      (sample.byCode?"missingLabel":"missingCode"):"";
    if (failure) {
      // Invalid is a separate outcome. Never infer a score from part of a malformed object.
      title=t[failure];
      reason=archived?(selected==="s10"&&key==="smol"?w.invalid:w.invalidReply):w.format;
    } else {
      const {decision,numeric,citations,evidence,value,label}=parts(sample,result,archived);
      const shown=prediction.status==="answer"?bdi(value,"ltr"):value;
      const refs=bdi(citations.length?"":"—","ltr");
      // Keep short row IDs intact on narrow displays. A pasted list can be much
      // longer than this ten-row table. Avoid creating a DOM node for every ID.
      if (citations.length>10) refs.textContent=citations.join(" · ");
      else for (const [i,id] of citations.entries()) {
        if (i) refs.append(" · ");
        refs.append(el("span","replay-term",id));
      }
      proof.append(el("div","replay-pair",scoreCell("number",label,shown,decision),
        scoreCell("citation",t.citations,refs,evidence)));
      if (explanationKey) {
        title=passed?t.exact:t[errors[0]];
        reason=w[explanationKey];
      } else if (passed) {
        title=t.exact;
        reason=w.matched;
      } else if (numeric&&!citations.length) {
        title=t.missing_citations;
        reason=w.missing;
      } else if (numeric&&citations.length>1&&citations.includes(gold.citations[0])) {
        title=t.bad_citations;
        reason=w.extraRows;
      } else if (numeric&&citations.length===1&&sample.tied.includes(citations[0])) {
        title=w.wrongRow;
        reason=["s09","s10"].includes(selected)?w.same:w.tiedRow;
      } else {
        title=t.incorrect;
        reason=errors.map(error=>t[error]).join(" · ");
      }
    }
    const detail=failure==="wrong_id"?el("p","",t.expected," · ",bdi(sample.request.id,"ltr")):
      el("p","",explanation(reason,sample));
    const summary=el("div","replay-summary "+(passed?"is-good":"is-bad"),el("h2","",title),detail);
    if (failure&&explanationKey) summary.append(el("p","",explanation(w[explanationKey],sample)));
    if (!passed)
      summary.append(el("p","",t.expected," · ",answer(sample.item.gold,true)));
    proof.append(summary);
    return proof;
  }
  function recorded(sample,stage,draw) {
    const w=words(), reply=sample.replies[key];
    const result=checkSingle(sample,reply.output);
    if (result.passed!==reply.passed||result.failure!==reply.failure||
        JSON.stringify(result.errors)!==JSON.stringify(reply.errors)) throw new C.Problem("generic");
    draw(result);
    const raw=el("pre","replay-output",reply.output);
    raw.dir="ltr";
    const view=details("replay-raw",w.original,raw);
    const replay=button(w.replay,"replay-repeat",()=>paint("replay-repeat",true),"link","redo");
    const stamp=el("time","fine",bdi(models[key].date,"ltr"));
    stamp.dateTime=models[key].date;
    const meta=el("div","replay-meta",el("div","replay-identity",bdi(models[key].name,"ltr"),stamp),replay);
    stage.append(meta,verdict(sample,result,true),view);
    return result;
  }
  function own(sample,stage,draw) {
    const w=words(), uid=sample.request.id;
    if (!drafts.has(uid)) drafts.set(uid,{text:"",result:null});
    const draft=drafts.get(uid);
    const target=el("div","replay-graded");
    const field=replyField("replay-input",draft,w.paste,()=>{
      if (draft.result) {
        draft.result=null;
        target.replaceChildren();
        draw(null);
      }
    });
    function update() {
      draw(draft.result);
      if (draft.result) target.replaceChildren(verdict(sample,draft.result,false));
    }
    update();
    const grade=button(t.evaluate,"replay-evaluate",()=>{
      draft.result=checkSingle(sample,draft.text);
      update();
      get("replay-verdict").focus();
    },"solid","tick");
    const clear=button(w.clear,"replay-clear",()=>{
      draft.text="";
      draft.result=null;
      field.value="";
      field.wrap="soft";
      target.replaceChildren();
      draw(null);
      field.focus();
    },"ghost");
    stage.append(el("p","help",w.lead),copyPanel(sample),labelFor(w.paste,field.id),field,group(grade,clear),target,
                 el("p","fine",w.scope));
  }
  function copyPanel(sample) {
    const prompt=sample.request.prompt;
    const text=textArea("replay-prompt",prompt,t.preview,()=>{},7);
    text.readOnly=true;
    mark(text,sample.item.lang);
    const hash=el("p","hash",bdi("SHA-256 · "+sample.request.prompt_sha256,"ltr"));
    const preview=details("replay-preview",t.preview,text,hash);
    const receipt=tag(el("span","help"),"replay-copied");
    receipt.setAttribute("role","status");
    const copy=button(t.copy,"replay-copy",async()=>{
      // Keep clipboard access in the initiating click. A denied copy selects the exact text.
      let ok=false;
      try { await navigator.clipboard.writeText(prompt); ok=true; } catch {}
      if (!copy.isConnected) return;
      if (key!=="own") {
        key="own";
        sync();
        paint("replay-copy",true);
      }
      const target=get("replay-copied");
      target.textContent=ok?t.copied:t.manual;
      if (ok) get("replay-input").focus();
      else {
        get("replay-preview").open=true;
        const field=get("replay-prompt");
        field.focus();
        field.select();
      }
    },"solid","copy");
    return el("div","replay-copy",group(copy,receipt),preview);
  }
  function screen(main) {
    const w=words(), {sample}=current();
    const rows=JSON.parse(sample.request.prompt.trimEnd().split("\n").pop()).rows;
    const back=button(t.back+" · "+t.practice,"replay-back",()=>go("practice"),"link","back");
    const nav=el("div","replay-nav",back);
    const state=sample.item.gold.status;
    const title=state==="conflict"?w.split:state==="unknown"?w.absent:sample.topic==="pressure"?w.title:w.two;
    document.title="Veritas · Signal-48 · "+selected+" · "+title;
    const head=heading(title);
    head.prepend(el("div","replay-kicker",bdi("Signal-48 · "+selected,"ltr")," · ",w[sample.topic]));
    const top=el("div","replay-top",head,browse());
    const table=el("div","replay-evidence");
    const source=tag(el("section","panel replay-source",question(sample),table),"replay-source");
    const stage=tag(el("section","panel replay-stage"),"replay-stage");
    source.tabIndex=stage.tabIndex=-1;
    source.setAttribute("aria-label",w.question);
    stage.setAttribute("aria-label",key==="own"?w.open:w.archive);
    const choices=modelOrder.map(id=>{
      const r=sample.replies[id], name=models[id].name;
      const mark=el("span","replay-chip "+(r.passed?"pass":"miss"),icon(r.passed?"check":"cross"));
      const content=el("span","replay-chip-label",mark,bdi(name.split(" ")[0],"ltr"));
      const control=choose("replay-model",id,content,id===key,x=>{key=x;});
      const description=r.passed?t.exact:r.errors.map(issue=>t[issue]).join(" · ");
      control.setAttribute("aria-label",name+" · "+description);
      control.setAttribute("aria-controls","replay-stage");
      return control;
    });
    choices.push(choose("replay-model","own",w.open,key==="own",x=>{key=x;}));
    const tabs=selector(w.archive,choices);
    tabs.classList.add("replay-systems");
    stage.append(el("div","replay-stage-nav",el("span","caption",w.archive),
      jump("replay-to-source",w.jumpSource,"replay-source","back")),tabs);
    const draw=result=>table.replaceChildren(...evidence(sample,rows,result));
    const result=key==="own"?own(sample,stage,draw):recorded(sample,stage,draw);
    head.append(overview(sample,result));
    const protocol=models[key]?.study==="matched"?w.sizeNote:w.constrainedNote;
    const explanation=el("div","replay-context-note",el("p","fine",w.pairs));
    if (key!=="own") explanation.append(el("p","fine",el("strong","",w.constrained)," · ",protocol));
    const foot=el("div","replay-notes",explanation,el("div","replay-links"));
    const columns=el("div","replay-columns"+(key==="own"?"":" replay-run"),source,stage);
    if (key!=="own") columns.append(copyPanel(sample));
    main.append(nav,top,filters(sample),columns,foot);
  }
  return {active:()=>Boolean(selected),current,invite,open,leave,screen};
})();
