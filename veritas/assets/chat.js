"use strict";
(() => {
  const copyText={
    cs:{
      ui:{
        chatTitle:"Test přes chat",chatLanguageLabel:"Jazyk pokynů",chatSizeLabel:"Otázek v dávce",chatLimitLabel:"Velikost zadání",
        chatHelp:"Každou dávku zadej do nového chatu. Zkopíruj pouze text zadání. Obsahuje celou vybranou tabulku. Před sdílením zkontroluj její obsah.",
        chatCopy:"Kopírovat zadání",chatDownload:"Uložit TXT",chatAnswerLabel:"Vlož odpovědi pro tuto dávku ve formátu JSONL",
        chatAccept:"Přijmout odpovědi",chatGrade:"Vyhodnotit běh",chatUndo:"Vrátit poslední krok",chatNameLabel:"Název dokončeného běhu",
        chatTransferLabel:"Uložit odpovědi nebo pokračovat ze souboru",
        chatTransferNote:"Před obnovením stránky ulož přijaté odpovědi zvlášť. Později otevři stejnou sadu a vyber uložený soubor. Do té doby zůstane práce v tomto okně i po jeho zavření.",
        chatSave:"Stáhnout přijaté odpovědi v JSONL",chatFileLabel:"Přidat uložené odpovědi v JSONL"
      },
      close:"Zavřít test přes chat",batch:"Dávka",received:"Přijato",questions:"Otázky",ready:"Všechny odpovědi jsou připravené. Zkontroluj název a spusť hodnocení.",
      copied:"Zadání bylo zkopírováno.",manual:"Text je označený. Zkopíruj ho ručně.",
      added:"Nově přijato",left:"Zbývá",reading:"Kontroluji odpovědi…",undone:"Poslední přidané odpovědi byly odebrány.",
      oversize:"Úplná tabulka s otázkou přesahuje limit. Zvyš velikost zadání nebo použij Python.",
      empty:"Vlož aspoň jednu odpověď z této dávky.",draft:"Nejprve přijmi nebo vymaž rozepsané odpovědi.",
      error:"Zadání se nepodařilo sestavit. Vyzkoušej příkaz veritas export --prompts cs."
    },
    en:{
      ui:{
        chatTitle:"Test through chat",chatLanguageLabel:"Instructions",chatSizeLabel:"Questions per batch",chatLimitLabel:"Prompt size",
        chatHelp:"Use a separate chat for each batch. Copy only the prompt. It includes the full assigned table. Review the data before sharing.",
        chatCopy:"Copy prompt",chatDownload:"Save TXT",chatAnswerLabel:"Paste the JSONL answers for this batch",
        chatAccept:"Accept answers",chatGrade:"Score run",chatUndo:"Undo last step",chatNameLabel:"Completed run name",
        chatTransferLabel:"Save answers or resume from files",
        chatTransferNote:"Save accepted replies separately before reloading. To resume, open the same suite and choose the saved file. Closing this dialog keeps your progress until the page reloads.",
        chatSave:"Download accepted answers as JSONL",chatFileLabel:"Add saved JSONL answers"
      },
      close:"Close chat test",batch:"Batch",received:"Received",questions:"Questions",ready:"All replies are ready. Check the name and score the run.",
      copied:"Prompt copied.",manual:"The text is selected. Copy it manually.",
      added:"Accepted",left:"Remaining",reading:"Checking responses…",undone:"Removed the most recent submission.",
      oversize:"The full table plus a question exceeds the limit. Increase the prompt size or use Python.",
      empty:"Paste at least one answer from the current batch.",draft:"Accept or clear the current draft first.",
      error:"Could not prepare this task. Try veritas export --prompts en."
    }
  };
  const sessions=new WeakMap(), prompts=VeritasPrompts;
  const dialog=$("chat"), answer=$("chatAnswer"), field=$("chatPrompt");
  const controls=["chatLanguage","chatSize","chatLimit"];
  let state,w,groups,active,ticket=0,reading=false;

  function message(value="") {
    $("chatMessage").textContent=value;
    $("chatError").textContent="";
    $("chatError").hidden=true;
  }
  function error(problem,file) {
    const words=readerCopy[lang];
    const label=(problem.line ? words.row+" "+problem.line : "");
    const text=words[problem.code] || w[problem.code] || w.error;
    message();
    $("chatError").textContent=[file && file.name,label,text,
      problem.detail && String(problem.detail).slice(0,120)].filter(Boolean).join(" · ");
    $("chatError").hidden=false;
  }
  function setDisabled() {
    const draft=Boolean(answer.value.trim());
    for (const id of controls) $(id).disabled=reading || draft;
    $("chatAccept").disabled=reading || !draft;
    $("chatUndo").disabled=reading || draft || !state.history.length;
    $("chatSave").disabled=!state.answers.size;
    $("chatFile").disabled=reading || draft || state.answers.size===cases.length;
    $("chatGrade").disabled=reading || state.answers.size!==cases.length;
    answer.disabled=reading;
  }
  function paint() {
    const completed=state.answers.size===cases.length;
    $("chatProgress").max=cases.length;
    $("chatProgress").value=state.answers.size;
    $("chatCount").textContent=(label(data,"title") || t.suite)+" · "+w.received+" "+state.answers.size+" / "+cases.length;
    active=groups && prompts.next(groups,state.answers);
    $("chatBatch").hidden=!active;
    $("chatSettings").hidden=completed;
    $("chatComplete").hidden=!completed;
    $("chatAccept").hidden=!active;
    $("chatGrade").hidden=!completed;
    if (completed) message(w.ready);
    if (active) {
      field.value=active.text;
      field.scrollTop=0;
      $("chatBatchLabel").textContent=[w.batch+" "+(active.index+1)+" / "+groups.length,
        active.doc,w.questions+" "+active.cases.length].join(" · ");
    } else field.value="";
    setDisabled();
  }
  function configure() {
    state.language=$("chatLanguage").value;
    state.size=Number($("chatSize").value);
    state.limit=Number($("chatLimit").value);
    message();
    $("chatPlanError").hidden=true;
    groups=null;
    try {
      const guides=JSON.parse($("chatInstructions").textContent);
      groups=prompts.plan(data,guides[state.language][data.track],state.size,state.limit);
    } catch (e) {
      $("chatPlanError").textContent=[w[e.code] || w.error,e.detail].filter(Boolean).join(" · ");
      $("chatPlanError").hidden=false;
    }
    paint();
  }
  $("chatOpen").onclick=()=>{
    $("reader").close();
    ticket++;
    w=copyText[lang];
    for (const [id,value] of Object.entries(w.ui)) $(id).textContent=value;
    $("chatClose").setAttribute("aria-label",w.close);
    if (!sessions.has(data)) {
      let i=1;
      while (nameExists("Chat "+i)) i++;
      sessions.set(data,{answers:new Map(),history:[],bytes:0,language:lang,size:8,limit:24576,draft:"",name:"Chat "+i});
    }
    state=sessions.get(data);
    reading=false;
    $("chatLanguage").value=state.language;
    $("chatSize").value=String(state.size);
    $("chatLimit").value=String(state.limit);
    $("chatName").value=state.name;
    answer.value=state.draft;
    $("chatFile").value="";
    $("chatTransfer").open=false;
    configure();
    dialog.showModal();
    dialog.scrollTop=0;
  };
  $("chatClose").onclick=()=>dialog.close();
  dialog.onclose=()=>{
    if (dialog.open) return;
    ticket++;
    field.value=answer.value=$("chatFile").value="";
    groups=active=null;
  };
  for (const id of controls) $(id).onchange=configure;
  answer.oninput=()=>{ state.draft=answer.value; message(); setDisabled(); };
  $("chatName").oninput=()=>{ state.name=$("chatName").value; message(); };
  $("chatCopy").onclick=async()=>{
    if (!active) return;
    const value=field.value,id=ticket;
    try {
      await navigator.clipboard.writeText(value);
      if (ticket===id && dialog.open && field.value===value) message(w.copied);
    } catch {
      if (ticket!==id || !dialog.open || field.value!==value) return;
      field.focus();
      field.select();
      message(w.manual);
    }
  };
  $("chatDownload").onclick=()=>{
    if (active) saveLocal("batch-"+String(active.index+1).padStart(5,"0")+".txt",field.value,"text/plain;charset=utf-8");
  };
  function accept(rows) {
    prompts.accept(state,rows);
    answer.value=state.draft="";
    message(w.added+" "+rows.size+" · "+w.left+" "+(cases.length-state.answers.size));
    paint();
    if (active) $("chatCopy").focus();
    else $("chatName").focus();
  }
  $("chatAccept").onclick=()=>{
    if (!active || reading) return;
    if (!answer.value.trim()) return error({code:"empty"});
    if (new TextEncoder().encode(answer.value).length>16*1024*1024) return error({code:"size"});
    try { accept(prompts.paste(answer.value,active.cases)); }
    catch (e) { error(e); }
  };
  $("chatUndo").onclick=()=>{
    if (!state.history.length || reading || answer.value.trim()) return;
    prompts.undo(state);
    message(w.undone);
    paint();
  };
  $("chatSave").onclick=()=>{
    if (state.answers.size) saveLocal("veritas-progress-"+data.suite_sha256.slice(0,12)+".jsonl",
      prompts.lines(cases,state.answers),"application/x-ndjson");
  };
  $("chatFile").onchange=async()=>{
    const files=Array.from($("chatFile").files);
    if (!files.length || reading) return;
    $("chatFile").value="";
    if (answer.value.trim()) return error({code:"draft"});
    if (files.reduce((total,file)=>total+file.size,0)>16*1024*1024) return error({code:"size"});
    const id=++ticket;
    reading=true;
    message(w.reading);
    setDisabled();
    const parts=[];
    try {
      const decoder=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true});
      for (const file of files) {
        parts.push(decoder.decode(await file.arrayBuffer()));
        if (ticket!==id || !dialog.open) return;
      }
    } catch {
      if (ticket!==id || !dialog.open) return;
      reading=false;
      setDisabled();
      return error({code:"read"},files[parts.length]);
    }
    reading=false;
    setDisabled();
    try { accept(VeritasScore.responses(cases,parts)); }
    catch (e) { error(e,files[e.part]); }
  };
  $("chatGrade").onclick=()=>{
    if (reading || state.answers.size!==cases.length) return;
    const name=$("chatName").value;
    if (!VeritasScore.printable(name)) return error({code:"name"});
    if (nameExists(name)) return error({code:"exists"});
    let fresh;
    try { fresh=VeritasScore.score(cases,prompts.lines(cases,state.answers),name); }
    catch (e) { return error(e); }
    sessions.delete(data);
    dialog.close();
    addRun(fresh);
  };
})();
