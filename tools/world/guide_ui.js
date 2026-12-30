"use strict";
// Only the public view travels in the URL. Confirmed replies live in a separate in-memory session.
const GuideUI=(()=>{
  const G=WorldGuided;
  const initialParams=new URLSearchParams(location.search);
  const preset=initialParams.get("guide");
  const places=recordedTrials(PlacesData,"places","Places-72",()=>["Aurora","Clayton","Ward"]);
  const direct=["1","matched","constrained","relay","trial","anchor","places"].includes(preset)&&!SignalReplay.active()&&
    initialParams.get("try")!=="1"&&initialParams.get("models")!=="1";
  let archive=direct&&!["1","trial"].includes(preset)?preset:"";
  const official=id=>typeof id==="string"&&Object.prototype.hasOwnProperty.call(RecordingData.cases,id);
  const target=initialParams.get("case");
  // Model and table choices belong to one public study. Never transfer them
  // to a different study or to an editable session.
  const recorded=new Map([["anchor",GuideAnchor],["places",places]].map(([id,api])=>
    [id,{api,source:api.read(id===archive?initialParams:new URLSearchParams())}]));
  const paired=recorded.get(archive);
  let linked=archive==="relay"&&GuideRelay.valid(target)||!!paired&&paired.api.valid(target,paired.source.table);
  let relayLang=initialParams.get("set");
  if (relayLang!=="cs"&&relayLang!=="en") relayLang="";
  const relayCode=()=>relayLang||(S.ui==="cs"?"cs":"en");
  if (paired) GuideReview.reset(linked?target:"");
  else if (archive==="relay") GuideReview.reset(GuideRelay.valid(target)?target:"r01","rightNumber");
  else if (archive) GuideReview.reset(official(target)?target:"s09");
  let state=null, result=null, adding=false;
  const blank=()=>({rows:null,count:1,language:"",mode:"quick",stress:false,names:Array(G.maxReaders).fill(""),
    ab:false,notes:["",null]});
  let setup=blank(), drafts=[];
  const pendingSetup=()=>!!setup.rows||setup.names.some(Boolean)||!!setup.notes[0]||setup.notes[1]!==null;
  if(direct&&preset==="trial") setup.ab=true;
  const words=()=>RecordingData.labels[S.ui];

  function navigate(tab,caseId="") {
    if (tab!=="guide") archive="";
    try {
      const url=new URL(location.href);
      url.searchParams.delete("guide");
      url.searchParams.delete("case");
      url.searchParams.delete("set");
      url.searchParams.delete("table");
      url.searchParams.delete("reader");
      if (tab==="guide") url.searchParams.set("guide",archive||(!state&&setup.ab?"trial":"1"));
      const study=recorded.get(archive);
      if (study) study.api.write(url.searchParams,study.source,caseId);
      else if (archive==="relay") {
        url.searchParams.set("set",relayCode());
        if (GuideRelay.valid(caseId)) url.searchParams.set("case",caseId);
      } else if (archive&&official(caseId)) url.searchParams.set("case",caseId);
      if (url.href!==location.href) history.replaceState(null,"",url);
    } catch { /* Local previews can still switch screens. */ }
  }
  function showArchive(key) {
    const target=archive&&key?GuideReview.selected():"";
    archive=key;
    if(recorded.has(key)) {
      const {source}=recorded.get(key);
      source.code=source.code||(S.ui==="cs"?"cs":"en");
      GuideReview.reset();
    } else if(key==="relay") {
      relayLang=relayCode();
      GuideReview.reset(GuideRelay.valid(target)?target:"r01","rightNumber");
    } else GuideReview.reset(key?target||"s09":"");
    navigate("guide",target);
    paint("heading");
  }
  function newTest() {
    return confirmReplace(!!state,()=>{
      state=null; result=null; drafts=[]; adding=false; setup=blank();
      GuideReview.reset();navigate("guide");paint("heading");
    });
  }
  function install(next) {
    const complete=next.runs.every(r=>r.replies.length===next.project.cases.length);
    const scored=complete?G.evaluate(next):null;
    state=next;
    result=scored;
    drafts=next.runs.map(()=>({text:"",outcome:"response"}));
    adding=false;
    GuideReview.reset();
    paint("heading");
  }
  function openTest() {
    return pick("guide-file",t.openTest,".json,application/json",limits.save,async text=>{
      const parsed=await task(()=>G.restore(text));
      return confirmReplace(!!state||pendingSetup(),()=>install(parsed));
    });
  }
  async function saveTest(filename="Veritas-test.json") {
    if (drafts.some(d=>d.text||d.outcome!=="response")) throw new C.Problem("draftNote");
    const data=await task(()=>G.save(state));
    download(filename,data);
  }
  function nameBox(i) {
    const id="guide-name-"+i, field=tag(el("input","guide-text"),id);
    field.dir="auto";field.type="text";field.value=setup.names[i];field.autocomplete="off";
    field.addEventListener("input",()=>{setup.names[i]=field.value;});
    return el("div","field",labelFor(setup.ab?t.readerName:t.readerName+" · "+"ABCDE"[i],id),field);
  }
  function optionsBox(id,label,options,value,apply) {
    const box=el("fieldset","guide-choice",el("legend","caption",label));
    for (const [k,name] of options) {
      const b=button(name,id+"-"+k,()=>{apply(k);paint(id+"-"+k,true);},"guide-choose");
      b.setAttribute("aria-pressed",String(k===value));
      box.append(b);
    }
    return box;
  }
  async function begin() {
    const {names,rows,language}=setup;
    const mode=setup.stress?({quick:"stress",six:"stress-six",all:"stress-all"}[setup.mode]):setup.mode;
    const runs=names.slice(0,setup.count).map(name=>({name:name.trim(),replies:[]}));
    const next=await task(async()=>{
      if(setup.ab) {
        const code=language||S.ui;
        return WorldTrial.design(rows||Tutorial.rows,code,mode,
          [setup.notes[0],setup.notes[1]??WorldData.reminders[code]],[],names[0].trim());
      }
      const project=await G.select(rows||Tutorial.rows,language||S.ui,mode);
      const next={mode,project,runs};
      G.validate(next);
      return next;
    });
    install(next);
  }
  function choose(main) {
    const kind=optionsBox("guide-kind",t.trialChoice,[["models",t.modelsChoice],["trial",t.trialTitle]],
      setup.ab?"trial":"models",v=>{setup.ab=v==="trial";navigate("guide");});
    const who=optionsBox("guide-count",t.readerCount,
      Array.from({length:G.maxReaders},(_,i)=>[i+1,bdi(count(i+1),"ltr")]),setup.count,v=>{setup.count=v;});
    who.classList.add("reader-pills");
    const names=el("div",setup.count>1?"names-grid":"",...Array.from({length:setup.count},(_,i)=>nameBox(i)));
    const lengths=[["quick",t.shortSet],["six",t.mediumSet],["all",t.allSet]];
    const rows=setup.rows||Tutorial.rows;
    if (rows.length===2) lengths.splice(1,1);
    const how=optionsBox("guide-mode",t.modeChoice,lengths,setup.mode,v=>{setup.mode=v;});
    const selected=setup.language||S.ui;
    const language=select("guide-language",langOptions(codes),selected,v=>{
      setup.language=v;mark(language,v);
      if(setup.ab) paint("guide-language",true);
    });
    const lang=el("div","field",labelFor(t.questionLocale,language.id),mark(language,selected));
    const start=button(t.beginTest,"guide-start",begin,"solid","arrow");
    const total=setup.mode==="quick"?3:setup.mode==="six"?6:rows.length*3;
    const countNow=total*(setup.stress?4:1);
    const toggle=check("guide-stress",t.stress,setup.stress,value=>{setup.stress=value;paint("guide-stress",true);});
    const robust=el("div","stress-choice",toggle,el("p","help",t.stressNote));
    const number=el("span","guide-number",bdi(count(countNow))," · ",t.questionCount);
    const form=el("section","panel inside stack guide-settings",kind);
    if(setup.ab) {
      number.append(bdi(" × 2","ltr"));
      form.append(el("div","trial-settings",nameBox(0),lang),
        TrialUI.instructions(setup.notes,selected,"trial-note"),how,robust);
    } else form.append(who,names,how,robust,lang);
    form.append(group(start,number));
    const change=button(t.userTable,"guide-custom",()=>MapUI.open("",false,value=>{
      setup.rows=value;
      if (value.length===2&&setup.mode==="six") setup.mode="all";
      paint("guide-custom");
    }),"outline","up");
    const switches=group(change);
    if (setup.rows) switches.append(button(t.example,"guide-sample",()=>{
      setup.rows=null;paint("guide-custom");
    },"link","redo"));
    const data=el("section","panel guide-table",el("div","guide-title",el("h2","",t.sourceChoice),switches),
       table(rows,[],!setup.rows),el("p","help",t.copyNote));
    const recorded=button(el("span","guide-archive-text",bdi("Signal-48","ltr"),
      el("strong","",t.openPair)),"guide-pair",()=>showArchive("constrained"),"guide-archive","arrow");
    const relay=button(el("span","guide-archive-text",bdi("Relay-48","ltr"),
      el("strong","",t.relayOpen)),"guide-relay",()=>showArchive("relay"),"guide-archive guide-relay","arrow");
    const example=button(el("span","guide-archive-text",bdi("Anchor-72 II","ltr"),
      el("strong","",t.anchorOpen)),"guide-anchor",()=>showArchive("anchor"),"guide-archive guide-anchor","arrow");
    const census=button(el("span","guide-archive-text",bdi("Places-72","ltr"),
      el("strong","",t.placesOpen)),"guide-places",()=>showArchive("places"),"guide-archive guide-places","arrow");
    const intro=heading(setup.ab?t.trialTitle:t.testTitle,setup.ab?t.trialIntro:t.testLead);
    main.append(intro,el("div","guide-layout",el("div","stack",form,openTest(),DecisionUI.gridPicker(),GuideHistory.panel()),
      el("div","stack",data,census,example,relay,recorded)));
  }
  function controls() {
    const items=el("section","guide-files",group(button(t.saveTest,"guide-save",saveTest,"outline","down"),
      openTest(),button(t.newTest,"guide-new",newTest,"link","redo")),el("p","fine",t.fileNote));
    if((state.runs.length===1||state.trial)&&state.runs.every(r=>!r.replies.length))
      items.append(TrialUI.local(state,()=>saveTest("test.json")));
    return items;
  }
  function editor(i) {
    const label=GuideReport.labels({state},i,true);
    const d=drafts[i], id="guide-reply-"+i;
    const field=replyField(id,d,words().paste,()=>{});
    const options=[["response",t.output],...["empty","timeout","refusal","context_limit","transport_error"]
      .map(k=>[k,t[k]])];
    const reason=select("guide-outcome-"+i,options,d.outcome,value=>{
      if (value!=="response"&&d.text!=="") {
        reason.value=d.outcome;
        throw new C.Problem("draftNote",0,i+1);
      }
      d.outcome=value;
      field.disabled=value!=="response";
    });
    reason.setAttribute("aria-label",t.status+" · "+"ABCDE"[i]);
    field.disabled=d.outcome!=="response";
    field.setAttribute("aria-label",words().paste+" · "+"ABCDE"[i]);
    const row=el("div","guide-editor-title",label,reason);
    return el("div","guide-editor stack",row,labelFor(words().paste,id),field);
  }
  function collect(main) {
    const p=state.project, index=Math.min(...state.runs.map(r=>r.replies.length));
    const request=p.requests[index], item=p.cases[index], total=p.cases.length;
    const active=state.runs.map((r,i)=>r.replies.length===index?i:-1).filter(i=>i>=0);
    const headingText=t.question+" "+count(index+1)+" / "+count(total);
    const meter=el("progress","guide-progress");
    meter.max=total;meter.value=index;meter.setAttribute("aria-label",t.questionCount);
    const h=heading(headingText);
    h.append(meter);
    const q=mark(el("h2","guide-question",questionText(item.lang,item.query,!!(item.variant&2))),item.lang);
    const full=mark(textArea("guide-prompt",request.prompt,t.preview,()=>{},8),item.lang);
    full.readOnly=true;
    const preview=details("guide-preview",t.preview,full);
    const copied=tag(el("span","help"),"guide-copied");
    copied.setAttribute("role","status");
    const copy=button(t.copy,"guide-copy",async()=>{
      try { await navigator.clipboard.writeText(request.prompt);copied.textContent=t.copied; }
      catch { preview.open=true;full.focus();full.select();copied.textContent=t.manual; }
    },"solid","copy");
    const paired=TrialUI.pair(state);
    const panel=el("section","panel inside stack guide-request",q,el("p","",paired?t.trialIntro:t.fresh));
    if(state.trial?.targets.length) panel.append(el("p","trial-meta",
      state.trial.targets.includes(item.id)?t.targetCases:t.controlCases));
    if(!paired) {
      if(state.trial?.notes[0]) panel.append(TrialUI.conditions(state,false));
      if(active.length>=2) panel.append(el("p","",t.multiPrompt));
      panel.append(group(copy,copied),preview);
    }
    panel.append(details("guide-data",t.viewTable,table(item.variant&1?[...p.settings.rows].reverse():p.settings.rows)),
      el("p","fine",t.copyNote));
    const editors=el("div",active.length>1?"guide-cards":"",...active.map(i=>{
      const e=editor(i);
      if(paired) e.prepend(TrialUI.copyCard(state,index,i));
      return e;
    }));
    const next=button(index+1===total?t.seeAnswers:t.next,"guide-next",()=>{
      // Ignore a second click on a detached control after advancing.
      if (next!==get("guide-next")) return;
      const entries=drafts.map((d,i)=>{
        if (!active.includes(i)) return null;
        if (d.outcome==="response") {
          if (d.text==="") throw new C.Problem("pasteWarning",0,i+1);
          return {outcome:"response",output:d.text};
        }
        if (d.outcome==="empty") return {outcome:"response",output:""};
        return {outcome:d.outcome,output:null};
      });
      install(G.record(state,entries));
    },"solid","arrow");
    main.append(h,panel,el("section","panel inside stack guide-answers",editors,group(next)),controls());
  }

  function addReader(main) {
    const index=state.runs.length;
    const begin=button(t.beginTest,"guide-start-b",()=>{
      const reader={name:setup.names[index].trim(),replies:[]};
      const next={...state,runs:[...state.runs,reader]};
      G.validate(next);
      install(next);
    },"solid","arrow");
    main.append(heading(t.addAI,t.fresh),el("section","panel inside stack",nameBox(index),
      group(begin,button(t.cancel,"guide-cancel",()=>{adding=false;paint("heading");},"link"))));
  }
  function comparisonActions() {
    const add=button(t.addAI,"guide-add",()=>{adding=true;setup.names[state.runs.length]="";paint("heading");},"outline","arrow");
    const fromFile=pick("guide-join",t.compareFile,".json,application/json",limits.save,async raw=>{
      const second=await task(()=>G.restore(raw));
      install(G.combine(state,second));
    });
    return el("div","",group(add,fromFile),el("p","help",t.joinHint));
  }
  function screen(main) {
    main.classList.add("guide-main");
    if (recorded.has(archive)) {
      const {source,api}=recorded.get(archive);
      source.code=source.code||(S.ui==="cs"?"cs":"en");
      const change=(key,value,id)=>{
        const selected=GuideReview.selected();
        source[key]=value;
        GuideReview.reset(api.valid(selected,source.table)?selected:"");
        paint(id,true);
      };
      const begin=blank=>confirmReplace(!!state||pendingSetup(),()=>{
        archive="";setup.ab=true;
        navigate("guide");install(blank);
      });
      const focus=id=>{
        if(!api.valid(id,source.table)) return;
        GuideReview.reset(id);
        linked=true;
        paint("",true);
      };
      api.show(main,{...source},linked,change,()=>showArchive(""),begin,focus);
      linked=false;
    } else if (archive==="relay") {
      relayLang=relayCode();
      const change=select("guide-relay-language",langOptions(["cs","en"]),relayLang,value=>{
        relayLang=value;showArchive("relay");
      });
      const toolbar=el("div","guide-line guide-relay-tools",
        button(t.back,"guide-return",()=>showArchive(""),"link","back"),
        group(labelFor(t.relaySwitch,change.id),change));
      main.append(toolbar);
      GuideRelay.show(main,relayLang,linked);
      linked=false;
    } else if (archive) {
      const matched=archive==="matched";
      const other=matched?"constrained":"matched";
      const switcher=group(button(t.back,"guide-return",()=>showArchive(""),"link","back"),
        button(matched?"Qwen3 + SmolLM3":"Qwen2.5","guide-switch",()=>showArchive(other),"outline","table"));
      main.append(switcher);
      GuideReview.screen(main,archivedPair(archive));
    } else if (!state) choose(main);
    else if (adding) addReader(main);
    else if (!result) collect(main);
    else {
      const view={state,result};
      GuideReview.screen(main,view,!state.trial&&state.runs.length<G.maxReaders?comparisonActions():null);
      main.append(TrialUI.actions(view,install));
      if(!state.trial?.targets.length) main.append(GuideHistory.panel(view));
      main.append(controls());
    }
  }
  return {initial:()=>direct?"guide":"practice",navigate,screen};
})();
