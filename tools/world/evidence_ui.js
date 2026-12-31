// Interactive teaching examples, isolated from imported tests, recordings and history.
const EvidenceLab=(()=>{
  const {cases,credit,probes,results}=EvidenceData;
  const labels={cs:"Které řádky dokazují odpověď?",en:"Which rows prove the answer?",
    de:"Welche Zeilen belegen die Antwort?",es:"¿Qué filas justifican la respuesta?",
    fr:"Quelles lignes justifient la réponse ?",pt:"Quais linhas justificam a resposta?",
    ru:"Какие строки подтверждают ответ?",zh:"哪些行能证明答案？",ja:"どの行が回答の根拠ですか？",
    hi:"कौन-सी पंक्तियाँ उत्तर की पुष्टि करती हैं?",bn:"কোন সারিগুলি উত্তরটি প্রমাণ করে?",
    id:"Baris mana yang mendukung jawaban?",ar:"ما الصفوف التي تثبت الإجابة؟",ur:"کون سی قطاریں جواب ثابت کرتی ہیں؟"};
  const titles={
    p01:["Overlapping rules","Překryv pravidel"],p02:["Do not cite B","Zákaz citace B"],
    p03:["Do not cite A","Zákaz citace A"],p04:["Tuesday only","Úterý"],p05:["Thursday only","Čtvrtek"],
    p06:["Different plan","Jiný tarif"],p07:["Also valid on Friday","Platí i v pátek"],
    p08:["All applicable rules","Všechna platná pravidla"],p09:["Audit the price","Ověření shody cen"],
    e01:["Sokolov and Cheb","Sokolov a Cheb"],e02:["Two snapshots","Dvě měření"],
    e03:["Count above a threshold","Počet nad hranicí"],e13:["Verify the whole count","Ověření celého počtu"],
    e04:["Join two tables","Spojení dvou tabulek"],e05:["Largest district","Největší okres"],
    e06:["Prove a maximum · cap 10","Důkaz maxima · strop 10"],e07:["Prove a maximum · cap 11","Důkaz maxima · strop 11"],
    e08:["One winner","Jeden vítěz"],e09:["All winners","Všichni vítězové"],
    e10:["Connected routes","Navazující trasy"],e11:["Two counterexamples","Dva protipříklady"],
    e12:["Find a duplicate","Hledání shody"]
  };
  const sets=[["p01","p02","p03","p04","p05","p06","p07","p08","p09"],["e01","e02","e04"],
    ["e03","e13","e05","e06","e07","e08","e09"],["e10","e11","e12"]];
  const s=new URLSearchParams(location.search);
  const known=id=>Object.prototype.hasOwnProperty.call(cases,id);
  const direct=s.getAll("evidence").length===1&&known(s.get("evidence"))&&
    !["replay","models","guide","try"].some(k=>s.has(k));
  const preview=EvidencePreview&&s.size===0;
  let id=direct?s.get("evidence"):preview?"p02":"";
  const views=["single","compare","check"];
  let view=preview?"compare":"single";
  if (id&&s.getAll("view").length===1&&views.includes(s.get("view"))) view=s.get("view");
  let design="current", edited=null, showRaw=false, raw="", reader="window", variant="both";
  const code=()=>S.ui==="cs"?"cs":"en";
  const say=(en,cs)=>code()==="cs"?cs:en;
  const title=k=>say(...titles[k]);
  const fmt=v=>code()==="cs"&&/^-?[0-9]+\.[0-9]+$/.test(v)?v.replace(".",","):v;
  const line=(cls,...nodes)=>el("div","ev-"+cls,...nodes);
  const para=(text,cls="hint")=>el("p","ev-"+cls,text);
  const selected=(b,value)=>{b.setAttribute("aria-pressed",String(value));return b;};
  const textItem=(v,u)=>fmt(v)+" "+u;
  function locationFor(k) {
    try {
      const url=new URL(location.href);
      url.searchParams.delete("evidence");
      url.searchParams.delete("view");
      if (k) url.searchParams.set("evidence",k);
      if (k&&view!=="single") url.searchParams.set("view",view);
      if (url.href!==location.href) history.replaceState(null,"",url);
    } catch { /* Local previews may not allow URL changes. */ }
  }
  function leave() {
    if (!id) return;
    id="";edited=null;raw="";showRaw=false;
    pair.reset();view="single";design="current";
    locationFor("");
  }
  function choose(k,focus="heading",keep=false) {
    if (!known(k)||k===id) return;
    const retain=view==="single"&&id&&id[0]==="p"&&k[0]==="p"&&!showRaw;
    pair.reset();design="current";
    if (!retain) edited=null;
    raw="";showRaw=false;
    id=k;locationFor(id);paint(focus,keep);
  }
  function invite() {
    const link=button(labels[S.ui],"ev-open",()=>choose("p01"),"ev-invite","table");
    link.append(bdi("22 · CS / EN","ltr","ev-label"),icon("arrow"));
    return link;
  }
  function starting(item) {
    const a=item.key.alternatives[0];
    const citations={e01:["CZ0411"],e03:["D1","D3"],e04:["Y1"],e07:["N1"],e09:["N1"],
      e10:["R1","R4"],e11:["T2"],e12:["B1","B4"],e13:["D1","D3","D5"]};
    return {value:fmt(a.value),unit:a.unit,citations:id.startsWith("p")?["B"]:citations[id]||a.citations.slice()};
  }
  const prediction=()=>({id,status:"answer",value:edited.value,unit:edited.unit,citations:edited.citations});
  const help={
    wrong_value:["The value does not answer this question.","Hodnota neodpovídá zadání."],
    wrong_unit:["The unit differs.","Nesouhlasí jednotka."],
    missed_answer:["This task has a definite answer.","Tato úloha má určitou odpověď."],
    abstained:["No answer was provided.","Odpověď chybí."],
    excluded_citation:["The question forbids this citation.","Otázka tuto citaci zakazuje."],
    unknown_citation:["That row ID does not exist.","Takový řádek neexistuje."],
    inapplicable_citation:["A row misses a condition of the question.","Některý řádek nesplňuje podmínky zadání."],
    incomplete_evidence:["A required row is missing.","Chybí potřebný řádek."],
    extra_citations:["There is a complete proof, plus an extra row.","Důkaz je úplný, ale obsahuje řádek navíc."],
    answer_evidence_mismatch:["Both parts are valid separately, but they describe different answers.",
      "Obě části jsou samostatně správné, ale každá patří k jiné odpovědi."],
    mixed_groups:["These rows belong to different proofs.","Každý řádek patří k jiné možnosti. Dohromady důkaz netvoří."]
  };
  function explanation() {
    const notes={
      p01:["A and B both apply on Wednesday. C has the same price on another plan.",
           "Ve středu platí A i B. Řádek C má stejnou cenu, ale pro jiný tarif."],
      p02:["The price stays the same. Only row A may be cited.","Cena zůstala stejná. Citovat lze jen A."],
      p03:["Row B proves the same price on its own.","Řádek B sám dokládá stejnou cenu."],
      p04:["Only A covers Tuesday for P.","V úterý platí pro P jen A."],
      p05:["Only B covers Thursday for P.","Ve čtvrtek platí pro P jen B."],
      p06:["Only C belongs to plan Q.","K tarifu Q patří jen C."],
      p07:["A stops on Wednesday. B is also valid on Friday.","Platnost A končí ve středu. B platí i v pátek."],
      p08:["The question requires both matching rules.","Zadání vyžaduje obě platná pravidla."],
      p09:["Both matching prices in this complete table must agree.","V úplné tabulce musí souhlasit obě platné ceny."],
      e01:["Both districts have the same age. Only CZ0413 identifies Sokolov.",
           "Oba okresy mají shodný věk. Sokolov má ale jediný kód CZ0413."],
      e02:["Both snapshots match the same code, name and year.","Obě měření mají správný kód, název i rok."],
      e03:["Count D1, D3 and D5. D2 is exactly at the boundary, so it does not count.",
           "Počítej D1, D3 a D5. D2 leží přesně na hranici, a proto se nepočítá."],
      e13:["To audit completeness, show all five rows, including both that did not count.",
           "Úplnost se dá zkontrolovat ze všech pěti řádků včetně dvou nezapočtených."],
      e04:["L1 links Lípa to code 17. Y1 gives the 2024 value for that code.",
           "L1 přiřazuje Lípě kód 17. Y1 uvádí pro tento kód hodnotu v roce 2024."],
      e05:["Buk has 120,000 people. No other district in K has more.",
           "Buk má 120 000 obyvatel. Žádný jiný okres skupiny K nemá víc."],
      e06:["A single North score at the cap proves the maximum.","Jediný výsledek týmu North na horní hranici stačí k důkazu."],
      e07:["A hidden North score could be 11. Both scores are needed.",
           "Skrytý výsledek týmu North by mohl být 11. Proto potřebuješ oba řádky."],
      e08:["Either North player achieved the maximum.","Na maximum dosáhli oba hráči týmu North. Stačí uvést jednoho."],
      e09:["Two players tie for first. The question asks for both.","Dva hráči se dělí o první místo. Zadání žádá oba."],
      e10:["The end of the first leg must equal the start of the second.",
           "Konec prvního úseku se musí shodovat se začátkem druhého."],
      e11:["19 and 24 each disprove “always above 25”. Match the number to its own row.",
           "19 i 24 vyvracejí tvrzení „vždy nad 25“. Číslo musí patřit k uvedenému řádku."],
      e12:["A pair must show the same weight twice.","Oba řádky dvojice musí uvádět stejnou hmotnost."]
    };
    return say(...notes[id]);
  }
  function description(row) {
    const cs=code()==="cs", when={Mon:"po",Tue:"út",Wed:"st",Thu:"čt",Fri:"pá"};
    const txt=row.value?textItem(row.value,row.unit):"";
    if (row.plan) return [say("Plan ","Tarif ")+row.plan,row.days.map(d=>cs?when[d]:d).join(" · "),txt];
    if (row.table==="places") return [row.label,say("Names","Názvy"),say("Code ","Kód ")+row.code];
    if (row.table==="ages") return [say("Code ","Kód ")+row.code,say("Ages","Věk")+" · "+row.year,txt];
    if (row.code) return [row.label,row.year+(row.id===row.code?"":" · "+row.code),txt];
    if (row.from) return [row.from+" → "+row.to,"",""];
    return [row.entity,row.group,txt];
  }
  function rowButton(item,row) {
    const [main,sub,value]=description(row);
    const btn=button("","ev-row-"+row.id,()=>{
      edited.citations=edited.citations.includes(row.id)?edited.citations.filter(x=>x!==row.id):[...edited.citations,row.id];
      refresh();
    },"ev-row");
    btn.replaceChildren(el("span","ev-box",icon("check")),bdi(row.id,"ltr","ev-id"),
      el("span","ev-entry",el("strong","",main),el("small","",sub)),bdi(value,"ltr","ev-amount"));
    if (item.key.exclude.includes(row.id)) {
      btn.lastChild.append(el("small","ev-excluded",say("Do not cite","Necitovat")));
    }
    return btn;
  }
  function status(label,pass) {
    return line("mark",el("span","",label),el("strong",pass?"ev-yes":"ev-no",icon(pass?"check":"cross"),
      pass?say("Yes","Ano"):say("No","Ne")));
  }
  function refresh() {
    const item=cases[id];
    if (view==="check") return;
    if (view==="compare") return pair.refresh(item);
    const text=showRaw?raw:JSON.stringify(prediction());
    let result=null, ids=showRaw?[]:edited.citations;
    try {
      const checked=EvidenceScore.inspect(item.key,text);
      result=checked.result;
      ids=checked.reply.citations;
    } catch { /* Never repair an invalid reply silently. */ }
    for (const row of item.task.rows) {
      const b=get("ev-row-"+row.id);
      selected(b,ids.includes(row.id));
      b.disabled=showRaw;
    }
    const panel=get("ev-result");
    const ok=result?.passed===true;
    panel.className="ev-result "+(ok?"ev-pass":"ev-fail");
    const compact=get("ev-jump");
    if (compact) {
      const diagnosis=ok?say("Accepted","Uznáno"):!result?say("Format error","Chybný formát"):
        result.answer_correct?say("Check citations","Oprav citace"):say("Check answer","Oprav odpověď");
      compact.className="ev-quick "+(ok?"ev-pass":"ev-fail");
      compact.replaceChildren(icon(ok?"check":"cross"),el("span","",diagnosis),
        bdi(textItem(edited.value,edited.unit)+" · "+(ids.join(" + ")||"—"),"ltr"),icon("down"));
    }
    const badge=el("strong","ev-verdict",icon(ok?"check":"cross"),
      ok?say("Accepted","Uznáno"):result?say("Needs a correction","Je potřeba oprava"):say("Invalid format","Chybný formát"));
    panel.replaceChildren(badge);
    if (!result) {
      panel.append(para(showRaw?say("Use one JSON line, this question’s ID and unique citations.",
        "Vlož jeden řádek JSON se správným ID otázky a jedinečnými citacemi."):
        say("Enter a value and unit in the requested format.","Vyplň hodnotu a jednotku v požadovaném formátu.")));
      return;
    }
    panel.append(status(say("Value and unit","Hodnota a jednotka"),result.answer_correct),
      status(say("Includes a complete proof","Obsahuje úplný důkaz"),result.evidence_sufficient),
      status(say("Exact row set","Přesná sada řádků"),result.evidence_exact),
      status(say("Supports this answer","Dokládá tuto odpověď"),result.joint));
    if (result.errors.length) {
      const text=result.errors.map(e=>say(...help[e])).join(" ");
      panel.append(para(text,"reason"));
      const {matched,submitted,required}=result.overlap;
      if (!result.evidence_exact&&matched&&submitted) {
        panel.append(para(say("One proof covers "+matched+" of "+submitted+" submitted IDs. It needs "+required+".",
          "S jednou platnou sadou se shoduje "+matched+" z "+submitted+" citací. Celá sada má "+required+".")));
      }
      const {add,remove}=result.repair;
      if (add.length||remove.length) {
        const change=line("repair",el("b","",say("One fix","Možná oprava")));
        if (remove.length) change.append(bdi("− "+remove.join(", "),"ltr","ev-no"));
        if (add.length) change.append(bdi("+ "+add.join(", "),"ltr","ev-yes"));
        panel.append(change);
      }
    }
  }
  function entry(name,label,value,update) {
    const field=tag(el("input"),"ev-"+name);
    field.type="text";field.value=value;field.autocomplete="off";field.spellcheck=false;
    field.addEventListener("input",()=>{update(field.value);refresh();});
    return el("label","ev-field",el("span","",label),field);
  }
  function promptFor(item) {
    const task={...item.task,question:item.text[code()]};
    const schema={id,status:"answer",value:"...",unit:"...",citations:["..."]};
    const prompt=[say("Use the table below. Return a single JSON object with the following fields.",
                      "Použij tabulku níže. Vrať jediný objekt JSON s těmito poli."),
                  JSON.stringify(schema),JSON.stringify(task)].join("\n");
    const source=el("textarea","ev-prompt");source.readOnly=true;source.value=prompt;
    source.setAttribute("aria-label",say("Prompt without key","Zadání bez řešení"));
    const copy=button(say("Copy question","Kopírovat zadání"),"ev-copy",async()=>{
      try {await navigator.clipboard.writeText(prompt); copy.textContent=t.copied;}
      catch {source.focus();source.select();}
    },"outline","copy");
    return el("details","ev-fold",el("summary","",say("Question for an AI","Zadání pro AI")),source,copy);
  }
  function tryPanel(item) {
    const box=line("paper");
    const tabs=line("modes");
    for (const choice of [false,true]) {
      tabs.append(selected(button(choice?say("Paste JSON","Vložit JSON"):say("Pick rows","Vybrat řádky"),
        choice?"ev-paste":"ev-manual",()=>{showRaw=choice; paint(choice?"ev-json":"ev-value",true);},"ev-mode"),choice===showRaw));
    }
    box.append(tabs);
    if (showRaw) {
      const schema={id,status:"answer",value:"...",unit:"...",citations:["..."]};
      const answer=tag(el("textarea"),"ev-json");answer.rows=4;answer.value=raw;answer.spellcheck=false;answer.autocomplete="off";
      // Reject oversized JSON in the parser. Never truncate a pasted reply.
      answer.placeholder=JSON.stringify(schema);
      answer.addEventListener("input",()=>{raw=answer.value;refresh();});
      box.append(promptFor(item),
        labelFor(say("One JSON reply","Jedna odpověď JSON"),answer.id),answer,
        para(say("Local only. Changing the exercise clears pasted text.",
                 "Vše zůstane v prohlížeči. Přepnutí úlohy smaže vložený text.")));
    } else {
      box.append(line("answer",entry("value",item.task.op==="argmax"?say("Name","Název"):say("Value","Hodnota"),
                                    edited.value,v=>{edited.value=v;}),
                             entry("unit",say("Unit","Jednotka"),edited.unit,v=>{edited.unit=v;})));
    }
    const result=tag(line("result"),"ev-result");
    result.tabIndex=-1;
    result.setAttribute("role","status");result.setAttribute("aria-atomic","true");
    box.append(result);
    const more=el("details","ev-fold",el("summary","",say("Why? Show valid answers","Proč? Ukázat platné odpovědi")),para(explanation()));
    for (const a of item.key.alternatives) {
      const example=textItem(a.value,a.unit)+" · "+a.citations.join(" + ");
      const b=button(example,"",()=>{edited={value:fmt(a.value),unit:a.unit,citations:a.citations.slice()};
        showRaw=false;paint("ev-manual",true);},"outline","check");
      b.title=say("Try this answer","Zkusit tuto odpověď");more.append(b);
    }
    box.append(more);
    return box;
  }
  const matrices=new Map();
  function matrix() {
    // The grid belongs to the practice cases alone. Reuse its static markup.
    if (!matrices.has(code())) matrices.set(code(),matrixContent());
    const grid=matrices.get(code()).cloneNode(true);
    grid.addEventListener("click",event=>{
      const b=event.target.closest("button[data-price]");
      if (!b) return;
      perform(()=>{
        const key=b.dataset.price, k=b.dataset.row;
        id=key; edited={value:"10",unit:"JPY",citations:[k]};showRaw=false;raw="";
        pair.reset();design="current";view="single";
        locationFor(id);paint("heading");
      });
    });
    return grid;
  }
  function matrixContent() {
    const grid=el("table","ev-matrix");
    const names=["P · "+say("Wed","st"),"P · "+say("Wed, no B","st, bez B"),"P · "+say("Wed, no A","st, bez A"),
                 "P · "+say("Tue","út"),"P · "+say("Thu","čt"),"Q · "+say("Wed","st")];
    const head=el("tr","",el("th","",say("Question","Otázka")));
    for (const k of ["A","B","C"]) head.append(el("th","",k));
    grid.append(el("thead","",head));
    const body=el("tbody");
    let count=0;
    for (const [i,key] of sets[0].slice(0,6).entries()) {
      const row=el("tr","",el("th","",names[i]));
      row.firstChild.scope="row";
      for (const k of ["A","B","C"]) {
        const sample={id:key,status:"answer",value:"10",unit:"JPY",citations:[k]};
        const win=EvidenceScore.check(cases[key].key,JSON.stringify(sample)).passed;
        if (win) count++;
        const b=tag(el("button",win?"ev-yes":"ev-no",win?say("Yes","Ano"):say("No","Ne")),"ev-"+key+"-"+k);
        b.type="button";b.dataset.price=key;b.dataset.row=k;
        b.setAttribute("aria-label",names[i]+" · "+k+" · "+b.textContent);
        row.append(el("td","",b));
      }
      body.append(row);
    }
    grid.append(body);
    return el("details","ev-foot",el("summary","",say("All 18 price checks","Všech 18 kontrol ceníku")),
      para(say("All replies say 10 JPY. Select any verdict to try it. These are test cases, not model results.",
        "Všechny odpovědi uvádějí 10 JPY. Kliknutím na verdikt ho vyzkoušej. Jde o kontrolní případy bez modelu.")),
      grid,para(say(count+" accepted out of 18.", "Uznáno "+count+" z 18.")));
  }
  function preflight(item) {
    // Design trials replace the editor. There is deliberately no reader verdict
    // or copy-to-model action on this screen.
    const options=[
      ["current",say("Current exercise","Vybraná úloha")+" · "+id.toUpperCase()],
      ["ok",say("Two equal prices","Dvě shodné ceny")],
      ["banned",say("Only source forbidden","Jediný zdroj je zakázaný")],
      ["withdrawn",say("Rule withdrawn","Zrušené pravidlo")],
      ["missing",say("Plan missing","Chybějící tarif")],
      ["conflict",say("Conflicting prices","Rozdílné ceny")],
      ["priority",say("Overlap forbidden","Zakázaný překryv")],
      ["trace",say("Missing billing record","Chybí doklad o účtování")],
      ["intent",say("When conflict is the answer","Když je rozpor řešením")]
    ];
    const messages={
      ready:say("A complete permitted proof exists. This question can be scored.",
        "Existuje úplný přípustný důkaz. Odpověď lze hodnotit."),
      no_permitted_citation:say("Only A covers Tuesday, but the question forbids citing it. Permit A or provide a second valid source.",
        "V úterý platí pouze A, ale otázka ho zakazuje citovat. Povol A nebo doplň další platný zdroj."),
      no_rule:say("No row sets the requested price. Check the plan and day or supply the missing rule.",
        "Žádný řádek neurčuje požadovanou cenu. Zkontroluj tarif a den nebo doplň pravidlo."),
      ambiguous_price:say("A and B both apply, but they give 10 and 11 JPY. B still applies even though it cannot be cited. Resolve the price conflict first.",
        "Platí A i B, ale ceny jsou 10 a 11 JPY. Zákaz citovat B neruší jeho platnost. Nejdřív vyřeš rozpor cen."),
      non_unique_rule:say("The question requires a single rule. Both A and B apply. State a priority or explicitly permit matching prices.",
        "Otázka vyžaduje jediné pravidlo. Vyhovují A i B. Urči přednost nebo výslovně povol shodné ceny."),
      selection_unobserved:say("A price list describes what could apply. To show which rule was actually used, supply the billing record.",
        "Ceník ukazuje možné volby. Pro určení skutečně použitého pravidla je potřeba záznam o účtování.")
    };
    const panel=line("paper");
    const selector=select("ev-check",options,design,k=>{design=k;display(k);});
    const output=tag(line("design-output"),"ev-design-output");
    output.setAttribute("role","status");output.setAttribute("aria-atomic","true");
    panel.append(el("label","ev-field",say("Question check","Kontrola zadání"),selector),output);
    function display(k) {
      if (k==="intent") {
        const lesson=Tutorial.lessons.find(t=>t.choices.some(c=>c.passed&&c.reply.status==="conflict"));
        const solution=lesson.choices.find(c=>c.passed).reply;
        const {id:code,label}=lesson.query;
        const rows=Tutorial.rows.filter(r=>solution.citations.includes(r.id));
        output.replaceChildren(el("h2","",say("Does this code match the name?","Souhlasí kód s názvem?")),
          line("request",bdi(code+" · "+label)),
          ...rows.map(r=>line("design-row",bdi(r.id,"ltr","ev-id"),el("span","",r.label),bdi(textItem(r.value,r.unit)))),
          line("review ev-pass",el("strong","ev-yes",say("Ready · conflict expected","Lze hodnotit · hledá se rozpor")),
            para(say("In the classic exercise the code and name refer to different rows. Report the conflict and cite both. Matching weights do not resolve it.",
              "V původním cvičení ukazují kód a název na různé řádky. Označ rozpor a cituj oba. Shodná hmotnost rozpor neřeší.")),
            para(say("A question demanding a single weight for this combination would have to be fixed first.",
              "Kdyby otázka pro tuto kombinaci vyžadovala jedinou hmotnost, bylo by nutné nejdřív opravit zadání."))));
        return;
      }
      const current=k==="current";
      const chosen=current?item:EvidenceData.trials[k];
      const {state,known}=current?item.key:EvidenceData.review[k];
      const ready=state==="ready";
      const note=para(say("Separate example. Return to the reply tabs for ","Samostatná ukázka. Při hodnocení se vrátíš k úloze ")+id.toUpperCase()+".","scenario");
      const decision=ready?say("Ready to score","Lze hodnotit"):say("Do not score","Nehodnotit odpovědi");
      const summary=line(ready?"review ev-pass":"review ev-fail",el("strong",ready?"ev-yes":"ev-no",decision),
        para(messages[state]));
      if (!current&&known&&!ready)
        summary.append(para(say("Known price · ","Známá cena · ")+textItem(known.value,known.unit)));
      if (!ready) summary.append(para(say("This is a task design issue. No reader is graded.",
        "Jde o problém v zadání. Hodnocení modelu se nemění.")));
      const table=chosen.task.rows.map(row=>{
        const [main,sub,value]=description(row);
        const info=el("span","ev-entry",el("strong","",main),el("small","",sub));
        if (chosen.task.exclude.includes(row.id))
          info.append(el("span","ev-excluded",say("Do not cite","Necitovat")));
        return line("design-row",bdi(row.id,"ltr","ev-id"),info,bdi(value,"ltr","ev-amount"));
      });
      output.replaceChildren(...(current?[]:[note]),el("h2","",chosen.text[code()]),summary,...table);
      if (current&&id==="e01") output.append(para(credit,"credit"));
    }
    display(design);
    const about=line("paper",el("h3","",say("Before grading a reply","Než vyhodnotíš odpověď")),
      para(say("Is there a definite answer under these rules? Can a reader cite a complete proof?",
        "Dají se při daných pravidlech určit odpověď a úplná sada přípustných citací?")),
      para(say("Explore separate examples here. They leave the selected exercise and drafts unchanged.",
        "Zde můžeš projít samostatné ukázky. Vybraná úloha i rozepsané odpovědi zůstanou beze změny.")));
    for (const [k,label] of [["conflict",say("See conflicting prices","Ukázat rozporné ceny")],
                             ["intent",say("When conflict is correct","Kdy je rozpor správně")]]) {
      about.append(button(label,"ev-check-"+k,()=>{
        selector.value=k;design=k;display(k);selector.focus({preventScroll:true});
        selector.scrollIntoView({block:"start"});
      },"outline"));
    }
    return line("panes",panel,about);
  }
  function experiment() {
    const panel=line("foot");
    const record=probes.find(p=>p.lang===code()&&p.reader===reader);
    const all=results[reader].by_citation.excluded;
    const label=name=>name==="window"?"Window":"GRU";
    const choices=[["original",say("Original","Původní")],["target",say("Only Sokolov","Jen Sokolov")],
      ["excluded",say("Only Cheb","Jen Cheb")],["both",say("Both ages","Obě hodnoty")],
      ["swap",say("Swapped","Prohozené")],["control",say("Unrelated row","Jiný řádek")]];
    const amounts={original:["43.2","43.2"],target:["41.7","43.2"],excluded:["43.2","44.5"],
      both:["41.7","44.5"],swap:["44.5","41.7"],control:["43.2","43.2"]};
    const ages=amounts[variant];
    const receipt=[["Sokolov",fmt(ages[0])],["Cheb",fmt(ages[1])],
      [label(reader)+" · "+record.case,fmt(record.values[variant])+" · Cheb"]];
    const filters=line("filters",el("label","ev-field",say("Reader","Čtečka"),
      select("ev-reader",["window","gru"].map(x=>[x,label(x)]),reader,v=>{reader=v;paint("ev-reader",true);})),
      el("label","ev-field",say("Table edit","Změna tabulky"),
        select("ev-edit",choices,variant,v=>{variant=v;paint("ev-edit",true);})));
    panel.append(el("h3","",say("Same question, different ages","Stejná otázka, jiné hodnoty")),
      para(say("Recorded follow-up on the full 50-row table. These two small neural readers originally cited Cheb. 41.7 and 44.5 are invented.",
        "Záznam doplňujícího pokusu na úplné tabulce s 50 řádky. Obě malé neuronové čtečky původně citovaly Cheb. Čísla 41,7 a 44,5 jsou vymyšlená.")),
      filters,line("observation",...receipt.map(([name,value])=>line("cell",el("small","",name),el("strong","",value)))),
      para(say("Across both swaps the number tracked ","V obou záměnách číslo sledovalo okres ")+
        (record.tracked==="target"?"Sokolov":"Cheb")+say(". The citation never moved.",". Citace se nezměnila.")),
      para(say("Of "+(all.target+all.excluded)+" excluded citations, "+all.target+
        " tracked the requested value. This shows sensitivity, not how the original answer was found.",
        "Z "+(all.target+all.excluded)+" chybných citací vyloučeného okresu jich "+all.target+
        " provázelo číslo sledující správný okres. Z pokusu nelze určit, odkud čtečka původní číslo získala.")),
      el("details","ev-fold",el("summary","",say("Data and licence","Zdroj dat a licence")),para(credit,"credit")));
    return panel;
  }
  const pair=EvidenceComparison({say,para,line,textItem,description,prompt:promptFor,selected,help,explanation});
  function modePanel() {
    const group=line("views");
    group.setAttribute("role","group");
    group.setAttribute("aria-label",say("What to check","Co zkontrolovat"));
    const names=[say("One reply","Jedna odpověď"),say("Compare two","Porovnat dvě"),say("Check task","Zadání")];
    views.forEach((v,i)=>group.append(selected(button(names[i],"ev-view-"+v,()=>{
      if (view===v) return;
      design="current";
      view=v;locationFor(id);paint("ev-view-"+v,true);
    },"ev-kind"),view===v)));
    return group;
  }
  function mobilePicker() {
    const order=sets.flat(), index=order.indexOf(id);
    const picker=select("ev-all",order.map(k=>[k,title(k)]),id,k=>choose(k,"ev-all",true));
    picker.setAttribute("aria-label",say("Exercise","Úloha"));
    function step(n,label,glyph) {
      const key=n===1?"ev-next":"ev-prev";
      const b=button("",key,()=>choose(order[(index+n+order.length)%order.length],key,true),"outline",glyph);
      b.setAttribute("aria-label",label);b.title=label;
      return b;
    }
    return line("mobile-picker",step(-1,say("Previous exercise","Předchozí úloha"),"back"),
      picker,step(1,say("Next exercise","Další úloha"),"arrow"));
  }
  function screen(main) {
    const item=cases[id];
    if (!edited) edited=starting(item);
    const win=mark(el("section","ev"),code());
    const category=sets.findIndex(group=>group.includes(id));
    const back=button(t.practice,"ev-back",()=>go("practice"),"link","back");
    mark(back,S.ui);
    const language=button(say("Česky","English"),"ev-language",()=>{
      S.ui=code()==="cs"?"en":"cs";
      paint("ev-language",true);
    },"link","globe");
    mark(language,code()==="cs"?"en":"cs");
    const h=tag(el("h1","",labels[code()]),"heading");h.tabIndex=-1;
    document.title="Veritas · "+title(id);
    win.append(line("top",back,language),line("heading",h,modePanel()));
    const nav=line("nav");
    const cats=[say("Prices","Ceník"),say("Districts","Okresy"),say("Calculations","Výpočty"),say("Pairs","Dvojice")];
    cats.forEach((name,i)=>nav.append(selected(button(name,"ev-cat-"+i,()=>{
      choose(sets[i][0],"ev-cat-"+i,true);
    },"ev-kind"),i===category)));
    const picker=select("ev-case",sets[category].map(k=>[k,title(k)]),id,k=>choose(k,"ev-case",true));
    picker.setAttribute("aria-label",say("Exercise","Úloha"));
    win.append(line("toolbar",nav,picker),mobilePicker());
    if (view==="check") {
      win.append(preflight(item));
      main.append(win);
      return;
    }
    const left=line(view==="compare"?"shared-task":"paper");
    left.append(line("eyebrow",bdi(id.toUpperCase()),el("span","",id==="e01"?
      say("Two published cells · 2024","Dvě publikované hodnoty · 2024"):
      title(id))),el("h2","",item.text[code()]));
    if (["p01","p02","p03"].includes(id)) {
      const buttons=line("switch");
      for (const [k,name] of [["p01",say("No ban","Bez zákazu")],["p02",say("Exclude B","Zakázat B")],["p03",say("Exclude A","Zakázat A")]]) {
        buttons.append(selected(button(name,"ev-switch-"+k,()=>choose(k,"ev-switch-"+k,true),"ev-kind"),id===k));
      }
      left.append(buttons);
    }
    if (view==="compare") {
      win.append(left,pair.screen(item));
    } else {
      if (!showRaw) left.append(button("","ev-jump",()=>{
        get("ev-result").focus({preventScroll:true});get("ev-result").scrollIntoView({block:"center"});
      },"ev-quick"));
      left.append(para(showRaw?say("Citations in the pasted reply are marked below.","Níže jsou označené citace z vložené odpovědi."):
        say("Select rows to cite. The check updates immediately.","Kliknutím vyber citace. Výsledek se přepočítá hned.")));
      const rows=line("rows",...item.task.rows.map(r=>rowButton(item,r)));
      rows.setAttribute("role","group");rows.setAttribute("aria-label",say("Source rows","Zdrojové řádky"));
      left.append(rows);
      win.append(line("panes",left,tryPanel(item)));
    }
    if (category===0) win.append(matrix());
    if (id==="e01") win.append(experiment());
    win.append(para(say("22 teaching exercises · English and Czech · separate from classic benchmark scores",
      "22 výukových úloh · česky a anglicky · oddělené od původního skóre benchmarku"),"credit"));
    main.append(win);
  }
  return {active:()=>Boolean(id),leave,invite,screen,refresh};
})();
