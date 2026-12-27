// An archive viewer and an isolated, in-memory scratchpad for each original request.
// The location can select known controls. A reply is never read from or written to it.
const SignalReplay=(()=>{
  const {cases,models,labels}=RecordingData;
  const params=new URLSearchParams(location.search);
  const known=(obj,key)=>Object.prototype.hasOwnProperty.call(obj,key);
  const drafts=new Map();
  let selected=known(cases,params.get("replay"))?params.get("replay"):"";
  let key=["qwen","smol","own"].includes(params.get("model"))?params.get("model"):"qwen";
  let full=false;
  const words=()=>labels[S.ui];
  const current=()=>({sample:cases[selected],key});
  const reading=row=>bdi(localDecimal(row.value)+" "+row.unit,"ltr");
  function sync() {
    try {
      const url=new URL(location.href);
      for (const name of ["replay","model","try","models","study"]) url.searchParams.delete(name);
      if (selected) {
        url.searchParams.set("replay",selected);
        if (key!=="qwen") url.searchParams.set("model",key);
      }
      history.replaceState(null,"",url);
    } catch { /* Local files may disallow URL changes. All controls still work. */ }
  }
  function leave() {
    if (!selected) return;
    selected="";
    sync();
  }
  function open() {
    selected="s09";
    key="qwen";
    full=false;
    sync();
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
  function explanation(text) {
    const part=document.createDocumentFragment();
    for (const chunk of text.split(/(SVP-\d+|answer|null)/g))
      part.append(/^(SVP-\d+|answer|null)$/.test(chunk)?bdi(chunk,"ltr","replay-term"):chunk);
    return part;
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
  function question(sample) {
    const w=words(), {item}=sample;
    const choices=selector(w.question,Object.entries(cases).map(([id,{item}])=>
      choose("replay-case",id,mark(bdi(catalog[item.lang].name+" · "+id,"ltr"),item.lang),
             selected===id,x=>{selected=x;})));
    const text=mark(tag(el("p","replay-text",item.question),"replay-question"),item.lang);
    const box=el("div","replay-question",el("div","caption",w.question),choices,text);
    if (item.lang!==S.ui) box.append(el("p","help",explanation(w.brief)));
    return box;
  }
  function evidence(sample,rows,result) {
    const w=words(), required=sample.item.gold.citations;
    const cited=result?.prediction?.citations||[];
    const focus=new Set([...sample.tied,...cited]);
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
      const role=wanted?(used?"both":"expected"):used?"cited":sample.tied.includes(row.id)?"excluded":"";
      const title=el("th","",bdi(row.id,"ltr"),el("span","",bdi(row.label,"ltr")));
      title.scope="row";
      const status=el("td","replay-role");
      if (role) {
        if (wanted||used) status.append(icon(wanted?"check":"cross")," ");
        status.append(w[role]);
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
    return [toggle,grid];
  }
  function scoreCell(kind,name,value,pass) {
    const status=el("span","replay-mark",icon(pass?"check":"cross"));
    status.setAttribute("role","img");
    status.setAttribute("aria-label",pass?t.correct:t.incorrect);
    const cell=el("div","replay-detail "+(pass?"is-good":"is-bad"),
      el("span","",name),el("strong","",value),status);
    return tag(cell,"replay-"+kind);
  }
  function verdict(sample,result,archived) {
    const w=words(), {prediction,errors,passed,failure}=result;
    const proof=tag(el("div","replay-proof"),"replay-verdict");
    proof.tabIndex=-1;
    proof.setAttribute("role","status");
    let title,reason;
    if (failure) {
      // Invalid is a separate outcome. Never infer a score from part of a malformed object.
      title=t[failure];
      reason=archived?w.invalid:w.format;
    } else {
      const numeric=prediction.status==="answer"&&!errors.includes("wrong_value")&&!errors.includes("wrong_unit");
      const grounded=!errors.includes("missing_citations")&&!errors.includes("bad_citations");
      const value=prediction.status==="answer"?bdi((archived?localDecimal(prediction.value):prediction.value)
        +" "+prediction.unit,"ltr"):t[prediction.status];
      const citations=prediction.citations;
      proof.append(el("div","replay-pair",scoreCell("number",t.value+" · "+t.unit,value,numeric),
        scoreCell("citation",t.citations,bdi(citations.join(" · ")||"—","ltr"),grounded)));
      if (passed) {
        title=t.exact;
        reason=w.matched;
      } else if (numeric&&!citations.length) {
        title=t.missing_citations;
        reason=w.missing;
      } else if (numeric&&citations.length===1&&citations[0]===sample.tied[1]) {
        title=w.wrongRow;
        reason=w.same;
      } else {
        title=t.incorrect;
        reason=errors.map(error=>t[error]).join(" · ");
      }
    }
    const summary=el("div","replay-summary "+(passed?"is-good":"is-bad"),
      el("h2","",title),el("p","",explanation(reason)));
    if (!archived&&!passed&&!failure)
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
    const meta=el("div","replay-meta",bdi(models[key].name,"ltr"),replay);
    stage.append(meta,verdict(sample,result,true),view);
  }
  function own(sample,stage,draw) {
    const w=words(), uid=sample.request.id;
    if (!drafts.has(uid)) drafts.set(uid,{text:"",result:null});
    const draft=drafts.get(uid);
    const target=el("div","replay-graded");
    const field=textArea("replay-input",draft.text,w.paste,value=>{
      draft.text=value;
      if (draft.result) {
        draft.result=null;
        target.replaceChildren();
        draw(null);
      }
      if (S.warnings) {S.warnings=null; notice();}
    },4);
    field.placeholder="JSON";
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
    document.title="Veritas · Signal-48 · "+selected+" · "+w.title;
    const back=button(t.back+" · "+t.practice,"replay-back",()=>go("practice"),"link","back");
    const nav=el("div","replay-nav",back);
    const head=heading(w.title);
    head.prepend(el("div","replay-kicker",bdi("Signal-48","ltr")," · ",key==="own"?w.open:w.archive+" · ",
                    key==="own"?"":bdi(models[key].name.split("-")[0],"ltr")));
    const table=el("div","replay-evidence");
    const source=el("section","panel replay-source",question(sample),table);
    const stage=el("section","panel replay-stage");
    const choices=["qwen","smol","own"].map(id=>
      choose("replay-model",id,id==="own"?w.open:bdi(models[id].name.split("-")[0],"ltr"),
             id===key,x=>{key=x;}));
    stage.append(selector(w.archive,choices));
    const draw=result=>table.replaceChildren(...evidence(sample,rows,result));
    if (key==="own") own(sample,stage,draw);
    else recorded(sample,stage,draw);
    const foot=el("div","replay-notes",el("p","fine",el("strong","",w.constrained)," · ",w.constrainedNote),
      el("div","replay-links"));
    const columns=el("div","replay-columns"+(key==="own"?"":" replay-run"),source,stage);
    if (key!=="own") columns.append(copyPanel(sample));
    main.append(nav,head,columns,foot);
  }
  return {active:()=>Boolean(selected),current,invite,open,leave,screen};
})();
