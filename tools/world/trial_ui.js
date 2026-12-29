"use strict";
// Prompts, labels, diagnostics and server examples remain plain text in the DOM.
const TrialUI=(()=>{
  const pair=state=>state.trial?.arms.length===2;
  const label=i=>"AB"[i]+" · "+t.extraInstruction;
  // Keep unfinished edits through a redraw. They never enter reports, saved
  // tests, history or the next session, even on reimport of the same file.
  const edits=new WeakMap();
  function temporary(state) {
    if(!edits.has(state)) edits.set(state,{format:"0",engine:"ollama",schema:false,notes:[]});
    return edits.get(state);
  }
  function instructions(notes,code,prefix) {
    const wrap=el("div","trial-edit stack",el("p","help",t.trialHint));
    for(let i=0;i<2;i++) {
      const id=prefix+"-"+i, meter=el("span","fine");
      const field=mark(textArea(id,notes[i]??WorldData.reminders[code],label(i),value=>{
        notes[i]=value;update();
      },i?5:2),code);
      field.placeholder=t.originalOnly;
      field.setAttribute("aria-describedby",prefix+"-budget-"+i);
      meter.id=prefix+"-budget-"+i;
      function update() {
        const used=Array.from(field.value).length;
        meter.replaceChildren(bdi(count(used)+" / "+count(800),"ltr"));
        meter.classList.toggle("guide-sensitive",used>800);
      }
      update();
      wrap.append(el("div","field",el("div","guide-line",labelFor(label(i),id),meter),field));
      if(i) wrap.append(button(t.useExample,prefix+"-example",()=>{
        field.value=WorldData.reminders[code];notes[i]=field.value;update();field.focus();
      },"link","redo"));
    }
    return wrap;
  }
  function preview(state,index,i,code,id) {
    const req=state.trial.arms[i].requests[index];
    const full=mark(textArea(id,req.prompt,t.preview+" · "+"AB"[i],()=>{},9),code);
    full.readOnly=true;
    return full;
  }
  function copyCard(state,index,i) {
    const arm=state.trial.arms[i], req=arm.requests[index], code=arm.cases[index].lang;
    const full=preview(state,index,i,code,"trial-prompt-"+i);
    const disclosure=details("trial-preview-"+i,t.preview+" · "+"AB"[i],full);
    const note=state.trial.notes[i], status=tag(el("span","help"),"trial-copied-"+i);
    status.setAttribute("role","status");
    const copy=button(t.copy+" "+"AB"[i],"trial-copy-"+i,async()=>{
      try { await navigator.clipboard.writeText(req.prompt);status.textContent=t.copied; }
      catch { disclosure.open=true;full.focus();full.select();status.textContent=t.manual; }
    },"solid","copy");
    return el("div","trial-copy stack",el("div","guide-line",copy,status),
      note?mark(el("p","trial-note",note.replace("{qid}",()=>arm.cases[index].echo||req.id)),code):
        el("p","help",t.originalOnly),disclosure);
  }
  function command(id,title,text) {
    const code=el("code","",text), status=el("span","help");
    code.dir="ltr";
    status.setAttribute("role","status");
    const copy=button(t.commandCopy,"trial-command-"+id,async()=>{
      try { await navigator.clipboard.writeText(text);status.textContent=t.copied; }
      catch {
        if(!code.isConnected) return;
        const range=document.createRange(), selected=window.getSelection();
        range.selectNodeContents(code);
        selected.removeAllRanges();
        selected.addRange(range);
        status.textContent=t.manual;
      }
    },"link","copy");
    copy.setAttribute("aria-label",t.commandCopy+" · "+title);
    return el("div","trial-command",el("div","guide-line",el("strong","",title),copy),
      el("pre","guide-raw",code),status);
  }
  function local(state,saveBlank) {
    const prefs=temporary(state), pin=state.project.settings.requests_sha256;
    if(typeof pin!=="string"||pin.length!==64||!/^[a-f0-9]+$/.test(pin)) throw new C.Problem("testDamaged");
    const checkPin=" --requests-sha256 "+pin;
    const box=el("div","stack",el("p","",t.localHelp));
    box.append(button(t.saveTest+" · test.json","trial-local-save",saveBlank,"outline","down"));
    const examples=el("div","stack");
    const formats=[["Veritas-"+WorldData.version+".zip → languages/","python -IBS Veritas-Languages.pyz"],
      ["Wheel · "+WorldData.version,"python -m veritas.world"]];
    const engines=[["ollama","Ollama"],["lm-studio","LM Studio"]];
    const render=()=>{
      // Only fixed templates and a locally rebuilt hex digest. Never put a
      // table, model name, editable path or instruction into shell text.
      const prefix=formats[format.selectedIndex][1], server=engines[engine.selectedIndex][0];
      prefs.format=String(format.selectedIndex);
      prefs.engine=server;
      const start=prefix+" run-local test.json --engine "+server+" --model MODEL"+checkPin+
        (prefs.schema?" --json-schema":"");
      examples.replaceChildren(command("check",t.localCheck,start+" --check-only"),
        command("run",t.beginTest,start+" --out run-"+server),
        bdi("run-"+server+"/result/test.json","ltr","hash"),
        command("verify",t.localVerify,prefix+" verify-local test.json run-"+server+checkPin));
    };
    const format=select("trial-local-format",formats.map(([name],i)=>[String(i),name]),prefs.format,render);
    const engine=select("trial-local-engine",engines,prefs.engine,render);
    format.setAttribute("aria-label","ZIP / Wheel");
    engine.setAttribute("aria-label","Ollama / LM Studio");
    examples.setAttribute("aria-live","polite");
    render();
    const toggle=check("trial-local-schema",t.schemaHint,prefs.schema,value=>{prefs.schema=value;render();});
    format.dir="ltr";
    box.append(bdi("Python 3.10+","ltr","fine"),el("div","trial-settings",engine,format),toggle,examples);
    return details("trial-local",t.localGuide,box);
  }
  function counts(state) {
    const n=state.trial.targets.length;
    return el("p","trial-meta",t.targetCases," ",bdi(count(n))," · ",t.controlCases," ",
      bdi(count(state.project.cases.length-n)));
  }
  function comparison(view,choose=null) {
    const {state,result}=view;
    const section=el("section","trial-diff stack");
    if(state.trial?.targets.length) section.append(counts(state));
    if(!pair(state)) return section;
    const grid=el("div","trial-deltas");
    for(const [key,title,n] of [
      ["rightOnly",t.gains,result.changes.rightOnly],
      ["leftOnly",t.losses,result.changes.leftOnly],
      ["newUnsafe",t.newUnsafe,result.cases.filter(row=>row.newUnsafe).length],
      ["resolvedUnsafe",t.resolvedUnsafe,result.cases.filter(row=>row.resolvedUnsafe).length]
    ]) {
      const tile=el("span","trial-delta",el("strong","",count(n)),el("span","",title));
      if(key==="newUnsafe"||key==="resolvedUnsafe") {
        const prior=key==="newUnsafe";
        const missing=result.cases.filter(row=>row[key]&&row.items[prior?0:1].failure).length;
        if(missing) {
          tile.classList.add("trial-incomplete");
          tile.append(el("small","",prior?t.invalidBefore:t.invalidAfter," ",bdi(count(missing))));
        }
      }
      if(choose) {
        const b=button(tile,"trial-"+key,()=>choose(key,-1),"trial-change");
        b.disabled=!n;
        grid.append(b);
      } else grid.append(tile);
    }
    section.append(el("div","guide-line",el("h2","",t.trialTitle),bdi("A → B","ltr")),grid,el("p","fine",t.unsupportedNote));
    return section;
  }
  function conditions(state,showPin) {
    const box=el("div","stack");
    state.trial.arms.forEach((arm,i)=>{
      const s=state.trial.notes[i];
      const block=el("section","trial-condition",el("strong","",label(i)),
        s?mark(el("p","trial-note",s),arm.settings.languages[0]):el("p","help",t.originalOnly));
      if(showPin) block.append(el("p","hash",bdi("SHA-256 · "+arm.settings.requests_sha256,"ltr")));
      box.append(block);
    });
    return box;
  }
  function actions(view,start) {
    const {state,result}=view, {mode,project}=state, code=project.settings.languages[0];
    const n=result.runs.length;
    const failed=result.runs.map((r,i)=>WorldTrial.failures(view,i));
    const first=failed.findIndex(ids=>ids.length);
    const prefs=temporary(state);
    let pick=prefs.pick??(n===2&&failed[1].length?1:Math.max(0,first));
    const body=el("div","stack");
    function refresh() {
      const targets=failed[pick], keep=WorldTrial.selected(project,targets);
      const note=state.trial?.notes[pick]||"";
      const notes=prefs.notes[pick]??=[note,note===WorldData.reminders[code]?"":null];
      body.replaceChildren();
      if(targets.length) {
        const sizes=el("p","fine",t.targetCases," ",bdi(count(targets.length))," · ",
          t.controlCases," ",bdi(count(keep.length-targets.length)));
        const save=button(t.saveFailures,"trial-retest",async()=>{
          const raw=await task(async()=>WorldGuided.save(await WorldTrial.retest(view,pick)));
          download("Veritas-regression.json",raw);
        },"outline","down");
        body.append(el("div","guide-line",save,sizes),el("p","help",t.retestNote));
      } else body.append(el("p","fine",t.targetCases," ",bdi(count(0))));
      if(start) {
        const edit=details("trial-edit",t.newTrial,el("div","stack",
          el("p","help",t.trialIntro),instructions(notes,code,"trial-new"),
          button(t.beginTest,"trial-again",async()=>{
            const model=state.runs[pick].name;
            const next=await task(()=>WorldTrial.design(project.settings.rows,code,mode,
              [notes[0],notes[1]??WorldData.reminders[code]],state.trial?.targets||[],model));
            confirmReplace(true,()=>start(next));
          },"solid","arrow")));
        body.append(edit);
      }
    }
    const header=el("div","guide-line",tag(el("h2","",t.retestTitle),"trial-actions-title"));
    if(n>1) {
      const choice=select("trial-reader",state.runs.map((r,i)=>[String(i),"ABCDE"[i]+
        (r.name?" · "+r.name:"")]),String(pick),s=>{
          pick=Number(s);
          prefs.pick=pick;
          refresh();
        });
      choice.setAttribute("aria-label",t.focusModel);
      choice.setAttribute("aria-describedby","trial-actions-title");
      header.append(choice);
    }
    refresh();
    return tag(el("section","panel inside stack trial-actions",header,body),"trial-actions");
  }
  return {pair,instructions,copyCard,preview,local,counts,comparison,conditions,actions};
})();
