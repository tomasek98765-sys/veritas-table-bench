// An isolated editor for two replies to ONE checked question. All submitted data
// stays in this closure. Nothing here enters the history, a URL or a model prompt.
function EvidenceComparison({say,para,line,textItem,description,prompt,selected,help,explanation}) {
  let manual=null, raw=null, usingJSON=false;
  const changed=[false,false];
  const indices=[0,1];
  const name=i=>say("Reply ","Odpověď ")+(i+1);
  const number=i=>String(i+1);
  function reset() {
    manual=null;raw=null;usingJSON=false;changed.fill(false);
  }
  function changeMode(mode) {
    if (mode===usingJSON) return;
    if (mode&&raw===null) {
      raw=manual.map(r=>JSON.stringify(r));
      changed[1]=changed[0];
    }
    usingJSON=mode;
    paint(mode?"ev-input-json":"ev-input-pick",true);
  }
  function sourceRow(item,row) {
    const [main,sub,value]=description(row);
    const label=line("row-label",bdi(row.id,"ltr","ev-id"),el("span","ev-entry",
      el("strong","",main),el("small","",sub)),bdi(value,"ltr","ev-amount"));
    if (item.key.exclude.includes(row.id))
      label.lastChild.append(el("small","ev-excluded",say("Do not cite","Necitovat")));
    const cells=indices.map(i=>{
      const control=button("","ev-cite-"+i+"-"+row.id,()=>{
        const r=manual[i];
        r.citations=r.citations.includes(row.id)?r.citations.filter(id=>id!==row.id):[...r.citations,row.id];
        changed[+usingJSON]=true;
        refresh(item);
      },"ev-cite");
      const warning=item.key.exclude.includes(row.id)?say("Do not cite","Necitovat"):"";
      control.setAttribute("aria-label",[name(i),row.id,main,sub,value,warning].filter(Boolean).join(" · "));
      control.disabled=usingJSON;
      control.replaceChildren(el("span","",number(i)),icon("check"));
      return control;
    });
    return line("both-row",label,...cells);
  }
  function input(i,k,lbl,item) {
    const field=tag(el("input"),"ev-"+k+"-"+i);
    field.type="text";field.autocomplete="off";field.spellcheck=false;
    field.value=manual[i][k];
    field.setAttribute("aria-label",name(i)+" · "+lbl);
    field.setAttribute("aria-describedby","ev-note-"+i);
    if (k==="value"&&item.key.op!=="argmax") field.inputMode="decimal";
    field.addEventListener("input",()=>{
      manual[i][k]=field.value;
      changed[+usingJSON]=true;
      refresh(item);
    });
    return field;
  }
  function row(k,label,content) {
    const heading=el("th","",label);
    heading.scope="row";
    return tag(el("tr","",heading,...indices.map(i=>tag(el("td","",...content(i)),"ev-"+k+"-cell-"+i))),
      "ev-diff-"+k);
  }
  function fields(item) {
    const table=el("table","ev-pair-table");
    const captions=[say("Field","Pole"),name(0),name(1)].map(s=>el("th","",s));
    for (const cell of captions) cell.scope="col";
    table.setAttribute("aria-label",say("Side-by-side check","Srovnání odpovědí"));
    const body=el("tbody");
    body.append(row("status",say("Result","Výsledek"),()=>[]));
    const label=item.key.op==="argmax"?say("Name","Název"):say("Value","Hodnota");
    for (const [k,lbl] of [["value",label],["unit",say("Unit","Jednotka")]])
      body.append(row(k,lbl,i=>usingJSON?[]:[input(i,k,lbl,item)]));
    body.append(row("citations",say("Rows","Řádky"),()=>[]));
    table.append(el("thead","",el("tr","",...captions)),body);
    return table;
  }
  function jsonEditor(item,i) {
    const field=tag(el("textarea"),"ev-json-"+i);
    field.rows=3;field.autocomplete="off";field.spellcheck=false;
    field.setAttribute("aria-describedby","ev-note-"+i);
    field.value=raw[i];field.placeholder=JSON.stringify({id:item.task.id,status:"answer",value:"…",unit:"…",citations:["…"]});
    field.addEventListener("input",()=>{
      raw[i]=field.value;
      changed[+usingJSON]=true;
      refresh(item);
    });
    const clear=button(say("Clear","Smazat"),"ev-clear-"+i,()=>{
      field.value="";raw[i]="";changed[+usingJSON]=true;refresh(item);field.focus();
    },"link");
    clear.setAttribute("aria-label",say("Clear reply ","Smazat odpověď ")+number(i));
    return line("json-input",line("top",labelFor(name(i)+" · JSON",field.id),clear),field);
  }
  function screen(item) {
    if (manual===null) manual=item.pair.map(r=>({...r,citations:r.citations.slice()}));
    const sources=line("paper",el("h3","",say("Source rows","Zdrojové řádky")));
    const quick=button("","ev-go-result",()=>jump("ev-pair-summary"),"ev-jump-pair","up");
    quick.title=say("Go to comparison","Přejít na porovnání");
    sources.append(para(usingJSON?say("The marks follow the pasted replies.","Značky odpovídají vloženým citacím."):
      say("Choose 1 or 2 beside each row to cite it in that reply.",
          "U řádku vyber 1 nebo 2. Přidáš ho k citacím příslušné odpovědi.")));
    const rows=line("both-rows",...item.task.rows.map(r=>sourceRow(item,r)));
    rows.setAttribute("role","group");
    rows.setAttribute("aria-label",say("Citations for both replies","Citace obou odpovědí"));
    sources.append(quick,rows);
    const box=line("paper");
    const modes=line("modes");
    for (const mode of [false,true]) {
      modes.append(selected(button(mode?say("Paste JSON","Vložit JSON"):say("Edit replies","Upravit odpovědi"),
        mode?"ev-input-json":"ev-input-pick",()=>changeMode(mode),"ev-mode"),mode===usingJSON));
    }
    const summary=tag(line("pair-summary"),"ev-pair-summary");
    summary.tabIndex=-1;
    summary.setAttribute("role","status");summary.setAttribute("aria-atomic","true");
    box.append(modes);
    if (usingJSON) {
      box.append(prompt(item),para(say("Paste one JSON line per reply. These drafts are separate from the row editor.",
          "Vlož jeden řádek JSON pro každou odpověď. Tyto návrhy se upravují odděleně od výběru řádků.")),
        ...indices.map(i=>jsonEditor(item,i)));
    }
    box.append(summary,fields(item),tag(line("pair-notes"),"ev-pair-notes"));
    const clear=button(say("Reset pair","Obnovit dvojici"),"ev-reset-pair",()=>{
      reset();paint("ev-reset-pair",true);
    },"link","redo");
    box.append(line("top",tag(el("span","ev-pair-source"),"ev-pair-source"),clear),
      para(say("Local only. Changing exercises clears both replies.",
               "Vše zůstane v prohlížeči. Přepnutí úlohy smaže obě odpovědi."),"credit"));
    const why=el("details","ev-foot",el("summary","",say("How to decide","Jak rozhodnout")),para(explanation()));
    return line("compared",box,line("pair-left",sources,why));
  }
  function jump(id) {
    get(id).focus({preventScroll:true});
    get(id).scrollIntoView({block:"center"});
  }
  function error(reply) {
    if (!reply.result) {
      if (reply.error==="extra"||reply.error==="id")
        return say("Use the ID of this question.","Použij ID této úlohy.");
      if (reply.error==="citations") return say("Use unique row IDs.","Uveď jedinečná ID řádků.");
      if (reply.error==="size") return say("Reply too long.","Příliš dlouhá odpověď.");
      return usingJSON?say("Use one valid JSON reply.","Vlož jednu platnou odpověď JSON."):
        say("Check the value and unit.","Zkontroluj hodnotu a jednotku.");
    }
    return reply.result.errors.map(e=>say(...help[e])).join(" ");
  }
  function verdict(pair,item) {
    const {difference:d,outcome}=pair;
    const conclusions={
      both_pass:say("Both accepted","Obě jsou správně"),
      only_first:say("Only reply 1 passes","Správně je jen odpověď 1"),
      only_second:say("Only reply 2 passes","Správně je jen odpověď 2"),
      both_fail:say("Both need a correction","Obě potřebují opravu"),
      invalid:say("Check the input format","Zkontroluj formát vstupu")
    };
    const labels={value:item.key.op==="argmax"?say("name","název"):say("value","hodnota"),
      unit:say("unit","jednotka"),citations:say("citations","citace"),status:say("status","typ odpovědi")};
    let reason=say("Differences are unavailable until both replies are valid.",
                   "Rozdíly půjde určit po opravě formátu obou vstupů.");
    if (d) {
      reason=d.changed.length?
        say("Different fields · ","Liší se · ")+d.changed.map(k=>labels[k]).join(", ")+".":
        say("Same answer and rows. Order and decimal notation do not matter.",
            "Shodné odpovědi i řádky. Pořadí a zápis čísla nehrají roli.");
      if (d.changed.length===1&&d.changed[0]==="citations"&&pair.replies[0].reply.status==="answer")
        reason=say("Same answer, different citations.","Stejná odpověď, jiné citace.");
      if (d.changed.length&&outcome==="both_pass")
        reason+=" "+say("Each has its own valid proof.","Každá má svůj platný důkaz.");
    }
    const summary=get("ev-pair-summary");
    const quick=get("ev-go-result");
    quick.querySelector("span").textContent=conclusions[outcome];
    quick.classList.toggle("ev-pass",outcome==="both_pass");
    quick.classList.toggle("ev-fail",outcome!=="both_pass");
    quick.setAttribute("aria-label",quick.title+" · "+conclusions[outcome]);
    summary.dataset.outcome=outcome;
    summary.replaceChildren(el("strong","",conclusions[outcome]),el("p","",reason));
  }
  function refresh(item) {
    const pair=EvidenceScore.compare(item.key,usingJSON?raw:manual.map(r=>JSON.stringify(r)));
    const {difference:d,replies}=pair;
    const notes=get("ev-pair-notes");
    notes.replaceChildren();
    verdict(pair,item);
    const cell=(k,i)=>get("ev-"+k+"-cell-"+i);
    for (const k of ["status","value","unit","citations"]) {
      const row=get("ev-diff-"+k);
      row.classList.toggle("ev-changed",Boolean(d?.changed.includes(k)));
    }
    for (const i of indices) {
      const {reply,result}=replies[i];
      const outcome=!result?say("Invalid","Chyba zápisu"):result.passed?say("Pass","Ano"):say("Fail","Ne");
      cell("status",i).replaceChildren(el("strong",result?.passed?"ev-yes":"ev-no",outcome));
      if (usingJSON) {
        const words={conflict:say("Conflict","Rozpor"),unknown:say("Unknown","Neznámé"),
          abstain:say("Abstained","Bez odpovědi")};
        get("ev-json-"+i).setAttribute("aria-invalid",String(!result));
        cell("value",i).replaceChildren(bdi(reply?.value??words[reply?.status]??"—"));
        cell("unit",i).replaceChildren(bdi(reply?.unit??"—"));
      }
      const ids=reply?.citations??(usingJSON?[]:manual[i].citations);
      const picks=new Set(ids);
      for (const row of item.task.rows) selected(get("ev-cite-"+i+"-"+row.id),picks.has(row.id));
      const chips=cell("citations",i);
      chips.replaceChildren();
      if (!ids.length) chips.append("—");
      const shared=new Set(d?.shared);
      for (const id of ids.slice(0,12)) {
        const unique=d&&!shared.has(id);
        const chip=bdi(id,"ltr","ev-chip"+(unique?" ev-different":""));
        if (unique) chip.title=say("Only in reply ","Pouze v odpovědi ")+number(i);
        chips.append(chip);
      }
      if (ids.length>12) chips.append(bdi("+"+(ids.length-12)));
      const reason=error(replies[i]);
      const message=tag(el("p","ev-pair-note",el("b","",name(i)+" · "),reason),"ev-note-"+i);
      if (result&&!result.passed) {
        const {value,unit,add,remove}=result.repair;
        const excluded=new Set(remove);
        const proof=[...ids.filter(k=>!excluded.has(k)),...add];
        message.append(el("small","ev-pair-fix",say("One fix · ","Možná oprava · "),
          bdi(textItem(value,unit)+" · "+(proof.join(" + ")||"—"),"ltr")));
      }
      message.hidden=!reason;
      notes.append(message);
    }
    notes.hidden=![...notes.children].some(node=>!node.hidden);
    for (const row of item.task.rows) {
      const diff=d&&(d.first_only.includes(row.id)||d.second_only.includes(row.id));
      get("ev-cite-0-"+row.id).parentNode.classList.toggle("ev-different",Boolean(diff));
    }
    get("ev-pair-source").textContent=changed[+usingJSON]?say("Your edits","Tvoje úpravy"):
      say("Teaching examples","Výukové příklady");
  }
  return {screen,refresh,reset};
}
