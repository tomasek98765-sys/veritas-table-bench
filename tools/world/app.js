// Standalone interface. File data are rendered as text and never inserted into HTML.
const C=WorldCore;
const {codes,catalog,limits}=WorldData;
const app=document.getElementById("app");
const root=document.documentElement;
const S={
  ui:EvidencePreview && !window.location.hash ? "cs" : WorldLocale.initial(window), tab:GuideUI.initial(), lesson:0, picks:[],
  draft:{table:C.sample,comma:false,languages:[...codes],prompts:"match",track:"text"},
  project:null, sources:[], result:null, editors:["",""], run:0, left:null, right:null,
  offset:0, prompt:0, previewLang:null, filter:"allResults", warnings:null, busy:false, dirty:false, draftDirty:false
};
let t, locale;
const get=id=>document.getElementById(id);
function el(tag,cls="",...content) {
  const node=document.createElement(tag);
  if (cls) node.className=cls;
  node.append(...content);
  return node;
}
function tag(node,id) { node.id=id; return node; }
function mark(node,code) {
  node.lang=catalog[code].tag;
  node.dir=catalog[code].dir;
  return node;
}
function bdi(text,dir="auto",cls="") {
  const value=el("bdi",cls,String(text));
  value.dir=dir;
  return value;
}
const count=n=>Intl.NumberFormat(locale.tag,{useGrouping:false}).format(n);
// Preserve every digit, including trailing zeros. Localize the tutorial only.
function localDecimal(value) {
  const format=Intl.NumberFormat(locale.tag,{useGrouping:false});
  const sep=format.formatToParts(1.1).find(p=>p.type==="decimal")?.value||".";
  return value.replace(/[0-9.]/g,c=>c==="."?sep:format.format(Number(c)));
}
const stat=(a,b)=>bdi(count(a)+" / "+count(b),"ltr","stat");
const labelFor=(label,id)=>{const l=el("label","caption",label); l.htmlFor=id; return l;};
const filename=(type,index)=>type+(index===undefined?"":"-"+index)+".jsonl";
function icon(kind) {
  const d={
    arrow:"M4 12h16m-6-6 6 6-6 6", back:"M20 12H4m6-6-6 6 6 6",
    check:"M4.5 12.5 10 18l10-12", cross:"m6 6 12 12M6 18 18 6",
    down:"M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4",
    up:"M12 16V4m-5 5 5-5 5 5M4 16v4h16v-4",
    globe:"M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM3 12h18M12 3c5 5 5 13 0 18-5-5-5-13 0-18Z",
    table:"M3 5h18v14H3zM3 10h18M3 14.5h18M10 5v14",
    copy:"M8 8h12v13H8zM15 5V3H4v13h1",
    redo:"M4 10a8 8 0 1 1 1 7M4 4v6h6",
    lock:"M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3M12 14v3",
    tick:"M4 7h16M4 12h8M4 17h6M14 16l2 2 5-6"
  };
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
  svg.setAttribute("viewBox","0 0 24 24");
  svg.setAttribute("aria-hidden","true");
  svg.setAttribute("class","icon "+kind);
  const path=document.createElementNS(svg.namespaceURI,"path");
  path.setAttribute("d",d[kind]);
  svg.append(path);
  return svg;
}
function button(text,id,action,cls="",glyph="") {
  const b=el("button",cls);
  b.type="button";
  if (id) b.id=id;
  if (glyph) b.append(icon(glyph));
  b.append(el("span","",text));
  b.addEventListener("click",()=>perform(action));
  return b;
}
function select(id,options,current,apply) {
  const s=tag(el("select"),id);
  for (const [value,name,code] of options) {
    const o=el("option","",name);
    o.value=value;
    o.selected=current===value;
    if (code) mark(o,code);
    s.append(o);
  }
  s.addEventListener("change",()=>{
    if (id==="language") apply(s.value);
    else perform(()=>apply(s.value));
  });
  return s;
}
const langOptions=langs=>langs.map(code=>[code,catalog[code].name,code]);
function check(id,label,checked,act) {
  const l=el("label","check"), e=tag(el("input"),id);
  e.type="checkbox";
  e.checked=checked;
  e.addEventListener("change",()=>act(e.checked));
  l.append(e,el("span","",label));
  return l;
}
function textArea(id,value,label,act,rows=6) {
  const a=tag(el("textarea"),id);
  a.dir="ltr"; a.spellcheck=false; a.autocomplete="off"; a.autocapitalize="off";
  a.rows=rows; a.value=value;
  a.setAttribute("aria-label",label);
  a.addEventListener("input",()=>act(a.value));
  return a;
}
function details(id,name,...content) {
  const d=tag(el("details","panel disclosure",el("summary","",name),...content),id);
  return d;
}
function group(...nodes) { return el("div","actions",...nodes); }
function download(name,data,type="application/json") {
  const url=URL.createObjectURL(new Blob([data],{type:type+";charset=utf-8"}));
  const a=el("a");
  a.href=url; a.download=name; a.hidden=true;
  document.body.append(a);
  a.click(); a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),20000);
}
function pick(id,name,accept,limit,handle) {
  const file=tag(el("input"),id);
  file.type="file"; file.accept=accept; file.hidden=true;
  file.addEventListener("change",()=>{
    const f=file.files[0];
    file.value="";
    if (!f) return;
    perform(async()=>{
      if (f.size>limit) throw C.Problem.size(limit);
      let text;
      try { text=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(await f.arrayBuffer()); }
      catch { throw new C.Problem("read"); }
      await handle(text);
    });
  });
  return el("div","file",file,button(name,id+"-open",()=>file.click(),"outline","up"));
}
function isolate(text) {
  // Isolate names, IDs and machine field names from surrounding RTL text.
  const part=document.createDocumentFragment();
  for (const token of text.split(/(K-\d+|QX\d+|Bříza|Lípa|Dub|Olše|id,label,value,unit|workspace\.json|prompt_sha256|Web Crypto|JSONL|UTF-8|CSV)/g)) {
    if (token&&/^(K-\d+|QX\d+|Bříza|Lípa|Dub|Olše|id,label,value,unit|workspace\.json|prompt_sha256|Web Crypto|JSONL|UTF-8|CSV)$/.test(token))
      part.append(bdi(token,"ltr"));
    else part.append(token);
  }
  return part;
}
function questionText(code,query,alternate=false) {
  const q=mark(el("span","questionText"),code);
  const wording=alternate?WorldData.alternate[code]:catalog[code].question;
  for (const s of wording.split(/(\{(?:id|label)\})/)) {
    if (s==="{id}") q.append(bdi(query.id,"auto","token"));
    else if (s==="{label}") q.append(bdi(query.label));
    else q.append(s);
  }
  return q;
}
function displayError(e) {
  S.warnings={code:e.code,line:e.line,part:e.part,limit:e.limit};
  notice(true);
}
function notice(focus=false) {
  const n=get("notice");
  if (!n) return;
  n.replaceChildren();
  n.hidden=!S.warnings;
  if (!S.warnings) return;
  const {code,line,part,limit}=S.warnings;
  const msg=Object.prototype.hasOwnProperty.call(t,code)?t[code]:t.generic;
  if (part) n.append(el("strong","",part===1?t.runA:part===2?t.runB:bdi("ABCDE"[part-1],"ltr"))," · ");
  if (line) n.append(t.line," ",bdi(count(line))," · ");
  n.append(isolate(msg));
  if (code==="size"&&Number.isSafeInteger(limit)&&limit>0) {
    const [unit,scale]=limit%1048576===0?["MiB",1048576]:limit%1024===0?["KiB",1024]:["B",1];
    n.append(" ",bdi("≤ "+count(limit/scale)+" "+unit,"ltr"));
    if(limit===limits.packet) n.append(" ",t.packetHelp);
  }
  if (focus) n.focus();
}
async function perform(fn) {
  if (S.busy) return;
  S.warnings=null;
  notice();
  try { await fn(); }
  catch(e) { displayError(e); }
}
async function task(fn) {
  if (S.busy) return;
  S.busy=true;
  app.inert=true;
  app.setAttribute("aria-busy","true");
  const layer=el("div","busy",t.busy);
  layer.setAttribute("role","status");
  document.body.append(layer);
  try { return await fn(); }
  finally {
    layer.remove(); S.busy=false; app.inert=false;
    app.removeAttribute("aria-busy");
  }
}
function confirmReplace(needed,action) {
  if (!needed) return action();
  const dlg=el("dialog","",tag(el("p","",t.replace),"warning"));
  dlg.setAttribute("aria-labelledby","warning");
  const cancel=button(t.cancel,"cancel",()=>dlg.close(),"ghost");
  cancel.autofocus=true;
  dlg.append(group(cancel,button(t.confirm,"confirm",()=>{
    dlg.close();
    return action();
  },"solid")));
  dlg.addEventListener("close",()=>dlg.remove(),{once:true});
  document.body.append(dlg); dlg.showModal();
}
function go(tab) {
  MapUI.close();
  SignalReplay.leave();
  EvidenceLab.leave();
  /*@navigate*/if (tab==="results"&&!S.project) return demo();
  GuideUI.navigate(tab);
  S.tab=tab;
  paint("heading");
}
function header() {
  const skip=el("a","skip",t.skip); skip.href="#main";
  const logo=el("div","brand",el("span","brandmark",el("i"),el("i"),el("i")),
    el("b","","Veritas"),el("span","subbrand","Table Bench"));
  logo.dir="ltr";
  const options=langOptions(codes);
  options.push([WorldLocale.automatic,t.automatic]);
  const chosen=select("language",options,S.ui,value=>{
    S.ui=WorldLocale.choose(window,value);
    paint("language",true);
  });
  chosen.setAttribute("aria-label",t.language);
  mark(chosen,S.ui);
  const globe=el("div","locale",icon("globe"),chosen);
  const band=el("div","bar wrap",logo,el("div","right",el("span","online",/*@local*/t.local),/*@support*/globe));
  const nav=el("nav","wrap steps");
  ["practice","guide","build","results"].forEach((key,i)=>{
    const control=button(t[key],"tab-"+key,()=>go(key),"tab");
    control.prepend(el("b","",count(i+1)));
    if (!SignalReplay.active()&&!EvidenceLab.active()&&S.tab===key/*@current*/) control.setAttribute("aria-current","page");
    nav.append(control);
  });
  return el("header",EvidenceLab.active()?"mast ev-mast":"mast",skip,band,nav);
}
function heading(title,lead) {
  const h=tag(el("h1","",title),"heading");
  h.tabIndex=-1;
  const content=el("div","intro",h);
  if (lead) content.append(el("p","lead",isolate(lead)));
  return content;
}
function rowSearch(wrap,body,rows,evidence) {
  const box=el("div","row-search"), input=el("input","guide-text");
  input.type="search";input.autocomplete="off";input.dir="auto";
  const label=el("label","",el("span","",t.findRows),input),status=el("span","pill");
  status.setAttribute("role","status");
  const fold=s=>VeritasCSV.key(s).normalize("NFC");
  const index=rows.map(r=>Object.values(r).map(fold));
  const only=el("input");only.type="checkbox";
  function update() {
    const needle=fold(input.value.trim());
    let shown=0;
    for(let i=0;i<rows.length;i++) {
      const row=body.children[i];
      row.hidden=!(index[i].some(s=>s.includes(needle))&&
        (!only.checked||row.matches(".gr-needed,.gr-stray")));
      if(!row.hidden) shown++;
    }
    status.replaceChildren(stat(shown,rows.length));
    wrap.scrollTop=0;
  }
  input.addEventListener("input",update);
  box.append(label,status);
  if(evidence) {
    only.addEventListener("change",update);
    box.append(el("label","check",only,el("span","",t.evidenceOnly)));
  }
  wrap.prepend(box);
  wrap.classList.add("searchable");
  update();
}
function table(rows,selected=[],sample=false,mode="view") {
  const cap=el("caption","",icon("table"),sample?t.table:t.build);
  const thead=el("thead","",el("tr"));
  for (const name of ["ID",t.label,t.value,t.unit]) {
    const th=el("th","",name); th.scope="col"; thead.firstChild.append(th);
  }
  const body=el("tbody");
  for (const r of rows) {
    const tr=el("tr",selected.includes(r.id)?"highlight":"");
    for (const k of ["id","label","value","unit"]) {
      const value=sample&&k==="value"?localDecimal(r[k]):r[k];
      const field=el(k==="id"?"th":"td",k,bdi(value,k==="value"?"ltr":"auto"));
      if (k==="id") field.scope="row";
      tr.append(field);
    }
    body.append(tr);
  }
  const wrap=el("div","tableWrap",el("table","",cap,thead,body));
  wrap.tabIndex=0;
  wrap.setAttribute("role","region");
  wrap.setAttribute("aria-label",sample?t.table:t.build);
  if(rows.length>12&&mode!=="print") rowSearch(wrap,body,rows,mode==="evidence");
  return wrap;
}
function answer(reply,localized=false) {
  const body=el("span","reply");
  if (!reply) return el("span","",t.invalid);
  if (reply.status==="answer") {
    const number=el("strong","",bdi(localized?localDecimal(reply.value):reply.value,"ltr")," ",bdi(reply.unit));
    number.dir="ltr";
    body.append(number);
  }
  else body.append(el("strong","",t[reply.status]));
  const cites=el("span","cites",t.citations," ");
  if (!reply.citations.length) cites.append("—");
  reply.citations.forEach((v,i)=>{ if (i) cites.append(" · "); cites.append(bdi(v,"auto","cit")); });
  body.append(cites);
  return body;
}
function practice(main) {
  if (!S.picks.length) main.append(SignalReplay.invite());
  const {lessons,rows}=Tutorial, index=S.lesson;
  const current=lessons[index], picked=S.picks[index], done=picked!==undefined;
  const right=current.choices.find(c=>c.passed);
  const intro=heading(t.title,t.lead);
  const source=el("section","panel source",table(rows,done?right.reply.citations:[],true));
  const status=el("div","sequence",el("span","",t.question," ",stat(index+1,lessons.length)));
  const meter=el("span","track");
  for (let i=0;i<lessons.length;i++) {
    const answer=S.picks[i];
    const part=answer===undefined?(i===index?"now":""):(lessons[i].choices[answer].passed?"pass":"miss");
    meter.append(el("i",part));
  }
  meter.setAttribute("aria-hidden","true");
  status.append(meter);
  const h=tag(el("h2","",questionText(S.ui,current.query)),"task");
  h.tabIndex=-1;
  const groupBox=el("fieldset","answers",el("legend","caption",t.choose));
  current.choices.forEach((choice,k)=>{
    const option=button(answer(choice.reply,true),"choice-"+k,()=>{
      if (S.picks[index]!==undefined) return;
      S.picks[index]=k;
      paint("feedback");
    },"option");
    option.prepend(bdi("ABC"[k],"ltr","letter"));
    if (done) {
      option.disabled=true;
      if (choice.passed || k===picked) {
        option.classList.add(choice.passed?"positive":"negative");
        option.append(icon(choice.passed?"check":"cross"));
      }
    }
    groupBox.append(option);
  });
  const quiz=el("section","panel quiz",status,h,groupBox);
  if (done) {
    const chosen=current.choices[picked];
    const feedback=tag(el("div","feedback "+(chosen.passed?"positive":"negative")),"feedback");
    feedback.setAttribute("role","status");
    feedback.tabIndex=-1;
    feedback.append(el("strong","",chosen.passed?t.correct:t.incorrect));
    if (!chosen.passed) feedback.append(el("p","",t.solution," · ",answer(right.reply,true)));
    feedback.append(el("p","",isolate(locale.explain[index])));
    quiz.append(feedback);
  }
  const actions=group();
  if (index>0) actions.append(button(t.back,"back",()=>{S.lesson--;paint("task");},"ghost","back"));
  if (done&&index<lessons.length-1)
    actions.append(button(t.next,"next",()=>{S.lesson++;paint("task");},"solid","arrow"));
  if (done&&index===lessons.length-1) {
    const n=S.picks.filter((a,i)=>lessons[i].choices[a].passed).length;
    quiz.append(el("div","tally",t.score,stat(n,lessons.length)));
    actions.append(button(t.again,"again",()=>{S.lesson=0;S.picks=[];paint("task");},"ghost","redo"),
      button(S.project?t.results:t.demo,"lesson-results",()=>go("results"),"solid","arrow"));
  }
  if (actions.childElementCount) quiz.append(actions);
  const link=button(t.start,"toBuild",()=>go("build"),"link","arrow");
  const guided=button(t.testTitle,"guide-open",()=>go("guide"),"solid","arrow");
  main.append(intro,el("div","columns practice",el("div","stack",source,group(guided,link)),quiz));
  main.append(EvidenceLab.invite());
  if (S.picks.length) main.append(SignalReplay.invite());
}

function showProject(project,sources,fromFile=false) {
  const result=C.report(project,sources);
  S.project=project; S.sources=sources; S.result=result;
  S.editors=[sources[0]?.answers??"",sources[1]?.answers??""];
  S.dirty=false;
  if (fromFile) {
    const {rows,languages,prompts,track}=project.settings;
    S.draft={table:C.standard(rows),comma:false,languages:[...languages],prompts,track};
    S.draftDirty=false;
  }
  S.run=0; S.filter="allResults"; S.offset=0; S.prompt=0;
  const langs=project.settings.languages;
  S.left=langs.includes(S.ui)?S.ui:langs[0];
  S.right=langs.find(code=>code!==S.left)??null;
  S.previewLang=S.left;
  go("results");
}
function loadWorkspace() {
  return pick("workspace",t.open,".json,application/json",limits.save,async data=>{
    const {project,sources}=await task(()=>C.restore(data));
    return confirmReplace(S.dirty||S.draftDirty,()=>showProject(project,sources,true));
  });
}
async function demo() {
  const p=await task(()=>C.build(C.csv(C.sample)));
  showProject(p,C.practice());
}
async function generate() {
  const d=S.draft;
  const p=await task(()=>C.build(C.csv(d.table,d.comma),d.languages,d.prompts,d.track));
  return confirmReplace(S.dirty,()=>{
    S.draftDirty=false;
    showProject(p,C.practice());
    S.dirty=true;
  });
}
function buildPanel(main) {
  const d=S.draft;
  const changed=()=>{S.draftDirty=true;};
  const intro=heading(t.buildTitle,t.buildLead);
  const a=textArea("csv",d.table,t.tableInput,text=>{d.table=text; changed();},8);
  const setText=(text,comma)=>{
    d.table=text;
    d.comma=comma;
    a.value=text;
    get("comma").checked=comma;
    changed();
  };
  const upload=pick("tableFile",t.loadTable,".csv,.tsv,.txt,text/csv,text/tab-separated-values",
    limits.csv,text=>setText(text,d.comma));
  const help=tag(el("p","help",isolate(t.csvHelp)),"csvHint");
  a.setAttribute("aria-describedby","csvHint");
  const input=el("section","panel inside stack",
    labelFor(t.tableInput,"csv"),
    group(upload,button(t.mapOpen,"build-map",()=>MapUI.open(d.table,d.comma,rows=>{
      d.table=C.standard(rows); d.comma=false; changed();paint("generate");
    }),"outline","table"),button(t.example,"sample",()=>setText(C.sample,false),"ghost","redo")),
    a,check("comma",t.comma,d.comma,x=>{d.comma=x;changed();}),help,
    bdi("id,label,value,unit","ltr","schema"));
  const choices=el("fieldset","languages",el("legend","caption",t.languages));
  const countBox=el("span","pill");
  const update=()=>{
    countBox.replaceChildren(stat(d.languages.length,codes.length));
    for (const code of codes) {
      const field=get("lang-"+code);
      if (field) field.checked=d.languages.includes(code);
    }
    changed();
  };
  countBox.append(stat(d.languages.length,codes.length));
  const links=group(button(t.all,"selectAll",()=>{d.languages=[...codes];update();},"link"),
    button(t.only,"selectOne",()=>{d.languages=[S.ui];update();},"link"),countBox);
  const grid=el("div","chips");
  for (const code of codes) {
    const c=check("lang-"+code,mark(bdi(catalog[code].name),code),d.languages.includes(code),yes=>{
      d.languages=codes.filter(k=>k===code?yes:d.languages.includes(k));
      update();
    });
    grid.append(c);
  }
  choices.append(links,grid);
  const prompts=select("prompts",[["match",t.match],...langOptions(codes)],d.prompts,v=>{
    d.prompts=v; changed();
    prompts.dir=v==="match"?locale.dir:catalog[v].dir;
  });
  prompts.dir=d.prompts==="match"?locale.dir:catalog[d.prompts].dir;
  const track=select("track",[["text",t.text],["structured",t.structured]],d.track,v=>{d.track=v;changed();});
  const settings=el("section","panel inside stack",choices,
    el("div","twins",el("div","field",labelFor(t.prompts,"prompts"),prompts),
      el("div","field",labelFor(t.track,"track"),track)),
    group(button(t.generate,"generate",generate,"solid","arrow"),loadWorkspace()));
  main.append(intro,el("div","columns builder",input,settings));
}
function changeLanguage(which,value) {
  const other=which==="left"?"right":"left";
  if (value===S[other]) S[other]=S[which];
  S[which]=value;
  S.offset=0;
  paint(which,true);
}
function rangeSelector(name,current) {
  const options=langOptions(S.project.settings.languages);
  const input=select(name,options,current,value=>changeLanguage(name,value));
  mark(input,current);
  const nr=name==="left"?1:2;
  const caption=t.languages+" · "+count(nr);
  input.setAttribute("aria-label",caption);
  return el("div","langPicker",bdi(count(nr),"ltr","letter"),input);
}
function activeCases() {
  const p=S.project, left=p.cases.filter(c=>c.lang===S.left);
  const other=new Map(p.cases.filter(c=>c.lang===S.right).map(c=>[c.group,c]));
  return left.map(c=>[c,other.get(c.group)].filter(Boolean));
}
function pageControls(n,index,onChange,prefix) {
  const a=button(t.back,prefix+"Back",()=>onChange(index-1),"ghost","back");
  const b=button(t.next,prefix+"Next",()=>onChange(index+1),"ghost","arrow");
  a.disabled=index===0; b.disabled=index===n-1;
  return el("div","pager",a,stat(index+1,n),b);
}
function previewPanel() {
  const p=S.project;
  const box=details("preview",t.preview,el("p","help",isolate(t.instructions)));
  const display=el("div","stack");
  const picker=select("previewLanguage",langOptions(p.settings.languages),S.previewLang,value=>{
    S.previewLang=value; S.prompt=0; update();
  });
  const control=el("div","field",labelFor(t.languages,"previewLanguage"),picker);
  const update=()=>{
    const code=picker.value;
    mark(picker,code);
    const entries=p.cases.map((c,i)=>({c,i})).filter(v=>v.c.lang===code);
    const {c,i}=entries[S.prompt];
    const request=p.requests[i];
    const text=textArea("prompt",request.prompt,t.preview,()=>{},10);
    text.readOnly=true;
    const guide=p.settings.prompts==="match"?code:p.settings.prompts;
    mark(text,guide);
    const copied=tag(el("span","help"),"copied");
    copied.setAttribute("role","status");
    const copy=button(t.copy,"copy",async()=>{
      try { await navigator.clipboard.writeText(request.prompt); copied.textContent=t.copied; }
      catch { text.focus(); text.select(); copied.textContent=t.manual; }
    },"outline","copy");
    const pager=pageControls(entries.length,S.prompt,n=>{
      const forward=n>S.prompt;
      S.prompt=n; update();
      const direction=n===0||(forward&&n<entries.length-1)?"Next":"Back";
      get("prompt"+direction).focus({preventScroll:true});
    },"prompt");
    display.replaceChildren(el("h3","",questionText(code,c.query)),text,
      group(copy,copied),bdi(request.id,"ltr","schema"),pager);
  };
  update();
  box.append(control,display);
  return box;
}
function importPanel() {
  const box=details("import",t.loadAnswers,el("p","help",isolate(t.rawHelp)),
    el("p","schemaFields",bdi("id, status, value, unit, citations","ltr","schema"),
       bdi("id, prompt_sha256, outcome, output","ltr","schema")));
  const columns=el("div","twins");
  for (const i of [0,1]) {
    const id="answers"+i, title=i===0?t.runA:t.runB;
    const edit=textArea(id,S.editors[i],title,v=>{S.editors[i]=v; S.dirty=true;},5);
    edit.placeholder=t.paste;
    const upload=pick(id+"File",i===0?t.fileA:t.fileB,".jsonl,.ndjson,.txt,application/x-ndjson",
      limits.output,content=>{S.editors[i]=content; edit.value=content; S.dirty=true;});
    columns.append(el("div","field",group(labelFor(title,id),upload),edit));
  }
  box.append(columns,group(button(t.evaluate,"evaluate",()=>{
    if (!S.editors[0]) throw new C.Problem("count",0,1);
    const sources=S.editors.filter(v=>v!=="").map(answers=>({answers}));
    const report=C.report(S.project,sources);
    S.sources=sources;
    S.result=report; S.run=0; S.dirty=true; S.offset=0; S.filter="allResults";
    paint("overview");
  },"solid","tick")));
  return box;
}
function metric(label,value) {
  return el("div","metric",el("dt","",label),el("dd","",value));
}
function overview(runs) {
  const apart=tag(el("section","stack"),"overview");
  apart.tabIndex=-1;
  const controls=S.sources[0]?.rule!==undefined;
  const tiles=el("div",runs.length===2?"twins":"");
  for (const [i,r] of runs.entries()) {
    const label=controls?(r.kind==="id"?t.idOnly:t.both):(i===0?t.runA:t.runB);
    const m=r.summary, status=el("span","tagline",label);
    const n=el("span","big",stat(m.passed,m.total));
    const pct=bdi(Intl.NumberFormat(locale.tag,{style:"percent",maximumFractionDigits:1})
      .format(m.passed/m.total),"ltr","percent");
    const tile=button(el("span","runDisplay",status,el("span","mainStat",n,pct),el("span","fine",t.exact)),
      "run"+i,()=>{S.run=i; S.offset=0; paint("run"+i,true);},"tile");
    tile.setAttribute("aria-pressed",String(S.run===i));
    if (i===S.run) tile.append(icon("check"));
    tiles.append(tile);
  }
  const metrics=runs[S.run].summary;
  const extras=el("dl","metrics panel",
    metric(t.decisions,stat(metrics.decision_correct,metrics.total)),
    metric(t.grounded,stat(metrics.grounded,metrics.citation_cases)),
    metric(t.unsafe,bdi(count(metrics.unsafe_answers))),
    metric(t.invalid,bdi(count(metrics.invalid))));
  apart.append(el("p","context",icon("tick"),controls?t.ruleNote:t.ownNote),tiles,extras);
  const downloads=group(button(t.download,"report",()=>download("report.json",C.canonical(S.result)+"\n"),
    "outline","down"));
  if (controls) downloads.append(button(t.practiceFile,"practiceFile",()=>{
    const mode=S.sources[S.run].rule;
    download(filename("practice",mode),C.jsonl(C.rules(S.project,mode)),"application/x-ndjson");
  },"ghost","down"));
  apart.append(downloads);
  return apart;
}

function casePanel(c,item) {
  const title=el("div","caseLabel",mark(bdi(catalog[c.lang].name),c.lang));
  const verdict=el("span","verdict "+(item.passed?"positive":"negative"),
    icon(item.passed?"check":"cross"),item.passed?t.correct:t.incorrect);
  title.append(verdict);
  const card=el("section","case stack",title,el("h3","",questionText(c.lang,c.query)));
  const values=el("dl","predictions",
    metric(t.expected,answer(c.gold)),
    metric(t.given,item.prediction?answer(item.prediction):t[item.failure]));
  card.append(values);
  if (!item.passed&&!item.failure) {
    const errors=el("ul","issues");
    for (const code of item.errors) errors.append(el("li","",t[code]));
    card.append(errors);
  }
  card.append(bdi(c.id,"ltr","schema"));
  return card;
}
function comparison(run,box) {
  const two=!!S.right;
  const compare=el("section","panel inside stack",el("h2","",two?t.compare:t.details));
  const selectRow=el("div",two?"twins":"",rangeSelector("left",S.left));
  if (two) selectRow.append(rangeSelector("right",S.right));
  compare.append(selectRow);
  if (two) {
    const pair=run.pairs.find(r=>[r.left,r.right].includes(S.left)&&[r.left,r.right].includes(S.right));
    const a=pair.left===S.left;
    compare.append(el("dl","metrics compact",
      metric(t.bothPass,stat(pair.both_passed,pair.total)),
      metric(t.leftOnly,bdi(count(a?pair.left_only:pair.right_only))),
      metric(t.rightOnly,bdi(count(a?pair.right_only:pair.left_only))),
      metric(t.bothFail,bdi(count(pair.both_failed))),
      metric(t.different,pair.comparable?stat(pair.different,pair.comparable):"—"),
      metric(t.comparable,stat(pair.comparable,pair.total))));
  }
  const scores=el("div",two?"twins":"");
  for (const code of [S.left,S.right].filter(Boolean)) {
    const m=run.languages[code];
    const head=el("div","caseLabel",mark(bdi(catalog[code].name),code),stat(m.passed,m.total));
    const types=el("dl","breakdown",
      metric(t.answer,stat(m.correct_answers,m.answer_total)),
      metric(t.conflict,stat(m.conflicts_grounded,m.conflict_total)),
      metric(t.unknown,stat(m.unknown_correct,m.unknown_total)));
    scores.append(el("div","languageSummary",head,types));
  }
  compare.append(scores);
  const options=["allResults","failed"];
  if (two) options.push("differentOnly");
  const filter=select("filter",options.map(k=>[k,t[k]]),S.filter,v=>{
    S.filter=v;S.offset=0;paint("filter",true);
  });
  const selected=activeCases().filter(entries=>{
    const predictions=entries.map(c=>run.items[c.id]);
    if (S.filter==="failed") return predictions.some(v=>!v.passed);
    if (S.filter==="differentOnly") return predictions.every(v=>v.prediction) &&
      C.compare(predictions[0].prediction,predictions[1].prediction).length>0;
    return true;
  });
  const area=el("section","panel inside stack");
  area.append(group(labelFor(t.details,"filter"),filter));
  if (!selected.length) area.append(el("p","help",t.noItems));
  else {
    S.offset=Math.min(S.offset,selected.length-1);
    const cases=selected[S.offset];
    const both=el("div",two?"twins":"");
    for (const item of cases) both.append(casePanel(item,run.items[item.id]));
    const move=n=>{
      S.offset=n;
      paint("currentCase",true);
    };
    const position=tag(pageControls(selected.length,S.offset,move,"case"),"currentCase");
    position.tabIndex=-1;
    area.append(position,both,details("evidence",t.viewTable,table(S.project.settings.rows,
      cases[0].gold.citations)));
  }
  box.append(compare,area);
}
async function saveProject() {
  let sources=S.sources;
  const changed=S.editors.some((text,i)=>text!==(S.sources[i]?.answers??""));
  if (changed) {
    if (!S.editors[0]) throw new C.Problem("count",0,1);
    sources=S.editors.filter(text=>text!=="").map(answers=>({answers}));
  }
  const data=await task(()=>C.save(S.project,sources));
  download("workspace.json",data);
  if (changed) {
    S.sources=sources; S.result=C.report(S.project,sources);
    S.run=0; S.offset=0; S.filter="allResults"; paint("overview");
  }
  S.dirty=false;
}
function results(main) {
  const p=S.project, s=p.settings;
  const title=heading(t.resultsTitle);
  const summary=el("div","meta",
    el("span","pill",t.questionCount," ",bdi(count(p.cases.length))),
    el("span","pill",t.languages," ",bdi(count(s.languages.length))),
    el("span","pill",t[s.track]),
    el("span","pill",t.prompts," · ",s.prompts==="match"?t.match:mark(bdi(catalog[s.prompts].name),s.prompts)));
  const actions=group(button(t.packet,"requests",
    ()=>download(filename("requests"),C.jsonl(p.requests),"application/x-ndjson"),"solid","down"),
    button(t.save,"save",saveProject,"outline","down"),loadWorkspace());
  const tools=el("div","twins tools",previewPanel(),importPanel());
  const top=el("div","stack",summary,actions,tools);
  const panel=el("div","stack presentation");
  if (S.result.runs.length) {
    panel.append(overview(S.result.runs));
    comparison(S.result.runs[S.run],panel);
  } else panel.append(el("p","help",t.rawHelp));
  const receipt=el("div","hash",bdi("SHA-256 · "+s.requests_sha256,"ltr"));
  main.append(title,top,panel,receipt);
}
function paint(focus="",keep=false) {
  const y=window.scrollY;
  const opened=keep?Array.from(app.querySelectorAll("details[open]"),d=>d.id):[];
  t={...UI[S.ui],...GuideWords[S.ui]};
  locale=catalog[S.ui];
  mark(root,S.ui);
  document.title="Veritas Table Bench · "+t[S.tab]+" · "+locale.name;
  const main=tag(el("main","wrap"),"main");
  main.tabIndex=-1;
  const error=tag(el("div","error"),"notice");
  error.setAttribute("role","alert"); error.tabIndex=-1; error.hidden=true;
  main.append(error);
  if (MapUI.active()) MapUI.screen(main);
  else if (SignalReplay.active()) SignalReplay.screen(main);
  else if (EvidenceLab.active()) EvidenceLab.screen(main);
  else /*@screen*/if (S.tab==="practice") practice(main);
  else if (S.tab==="guide") GuideUI.screen(main);
  else if (S.tab==="build") buildPanel(main);
  else results(main);
  const footer=el("footer","wrap",el("span","version",icon("lock"),bdi("Veritas "+WorldData.version,"ltr")),
                  el("span","",t.note));
  /*@extras*/app.replaceChildren(header(),main,footer);
  if (EvidenceLab.active()) EvidenceLab.refresh();
  for (const id of opened) if (get(id)) get(id).open=true;
  if (S.tab==="results"&&get("import")&&!S.result.runs.length) get("import").open=true;
  notice();
  const target=focus?get(focus):null;
  if (target) {
    target.focus({preventScroll:true});
    if (keep) {
      window.scrollTo(0,y);
      if (focus!=="language") target.scrollIntoView({block:"nearest"});
    }
    else if (focus==="heading") window.scrollTo(0,0);
    else target.scrollIntoView({block:"nearest"});
  }
}
paint();
get("fallback").remove();
