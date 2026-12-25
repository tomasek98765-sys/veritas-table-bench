"use strict";
(() => {
  const el=id=>document.getElementById(id);
  const {info,cases}=JSON.parse(el("review").textContent);
  const {readers,counts}=info;
  const entries=new Map(cases.map(row=>[row.request,row]));
  const designs=new Map(),translations=new Map();
  const pilot=info.territories;
  const equal=new Set(pilot?.equal);
  if (pilot){
    for (const group of pilot.groups){
      for (const lang of ["en","cs"]){
        const ids=group[lang];
        for (const [i,id] of ids.entries()){
          designs.set(id,{ids,group});
          translations.set(id,group[lang==="cs"?"en":"cs"][i]);
        }
      }
    }
  }
  const tableKeys=["value","updated","split","split_updated","no_id","no_label"];
  if (info.versions){
    const paired=new Map();
    for (const group of info.versions.groups){
      const ids=tableKeys.map(key=>group.requests[key]);
      const sample=entries.get(ids[0]);
      const key=JSON.stringify([group.family,sample.requested.id,sample.requested.label]);
      const twin=paired.get(key);
      for (const [i,id] of ids.entries()){
        designs.set(id,{ids,group});
        if (twin){
          translations.set(id,twin[i]);
          translations.set(twin[i],id);
        }
      }
      paired.set(key,ids);
    }
  }
  const order=new Map(cases.map((row,n)=>[row.request,n]));
  const groups=new Map();
  for (const ids of info.sets) {
    const list=ids.slice().sort((a,b)=>order.get(a)-order.get(b));
    for (const id of list) groups.set(id,list);
  }
  const words=(en,cs)=>language==="cs" ? cs : en;
  const node=(tag,text="",cls="")=>{
    const item=document.createElement(tag);
    item.textContent=text;
    if (cls) item.className=cls;
    return item;
  };
  const line=(target,values)=>{
    const list=node("dl");
    for (const [key,value] of values) list.append(node("dt",key),node("dd",value,"mono"));
    target.append(list);
  };
  const name=i=>(i+1)+" · "+readers[i].model;
  const full=i=>(i+1)+" · "+readers[i].provider+" / "+readers[i].model;
  const set=(id,text)=>{el(id).textContent=text;};
  const bind=(id,event,fn)=>el(id).addEventListener(event,fn);
  const fraction=(a,b)=>b ? a+" / "+b : "—";
  const text=entry=>[entry.request,entry.case,entry.document,entry.suite,entry.question,
    entry.requested.id,entry.requested.label,...entry.rows.flatMap(row=>[row.id,row.label])].join(" ").toLowerCase();
  const search=new Map(cases.map(entry=>[entry.request,text(entry)]));
  let language="en",matches=[],offset=0;

  function breakdown(block,i,c){
    const details=node("details");
    details.append(node("summary",words("Scores by decision and language","Výsledky podle rozhodnutí a jazyka")));
    for (const [label,totals] of [[words("All","Celkem"),c],...Object.entries(info.by_language[i])]){
      details.append(node("h4",label.toUpperCase()));
      line(details,[
        [words("Exact","Správně"),fraction(totals.passed,totals.total)],
        [words("Values","Hodnoty"),fraction(totals.answer_passed,totals.answer_total)],
        [words("Conflicts","Rozpory"),fraction(totals.conflict_passed,totals.conflict_total)],
        [words("Missing data","Chybějící údaje"),fraction(totals.unknown_passed,totals.unknown_total)],
        [words("Exact citation sets","Přesná sada citací"),fraction(totals.citation_set_exact,totals.citation_cases)],
        [words("Unsupported numbers","Nepodložená čísla"),fraction(totals.unsupported_number,totals.conflict_total+totals.unknown_total)],
        [words("Abstentions","Bez rozhodnutí"),totals.abstained],[words("Invalid","Nepoužitelné"),totals.invalid]
      ]);
    }
    block.append(details);
  }

  function totals(){
    el("totals").replaceChildren();
    for (const [i,c] of counts.entries()){
      const block=node("article"),metrics=node("div","","numbers");
      function add(label,n){
        const value=node("div");
        value.append(node("b",n),node("small",label));
        metrics.append(value);
      }
      const versions=info.versions?.scores[i];
      if (versions) add(words("All six tables","Všech šest tabulek"),fraction(versions.all_six,versions.groups));
      add(words("Exact","Správně"), fraction(c.passed,c.total));
      if (pilot){
        const scores=pilot.scores[i];
        add(words("Equal-value conflicts","Rozpory se stejnou hodnotou"),fraction(scores.equal_conflicts,equal.size));
        add(words("All four extracts","Všechny čtyři výběry"),fraction(scores.all_four,pilot.groups.length*2));
      }
      add(words("Unsupported numbers","Nepodložená čísla"), fraction(c.unsupported_number,c.unknown_total+c.conflict_total));
      if ((!versions && !pilot) || c.invalid) add(words("Invalid","Nepoužitelné"),c.invalid);
      block.append(node("h3",full(i)),metrics);
      if (versions){
        block.className="scale";
        const progress=node("progress");
        progress.setAttribute("value",String(versions.all_six));
        progress.setAttribute("max",String(versions.groups));
        progress.setAttribute("aria-label",words("Questions correct on all six tables","Otázky správně ve všech šesti tabulkách"));
        block.append(progress);
      }
      const group=info.wordings[i];
      if (group && group.groups){
        block.append(node("p",words("All wordings correct","Všechna znění správně")+" "+
          fraction(group.all_passed,group.groups)+" · "+words("Any unsupported number","Aspoň jedno nepodložené číslo")+
          " "+fraction(group.any_unsupported,group.non_answer),"fine"));
      }
      if (i){
        const d=info.changes[i-1];
        block.append(node("p",words("Compared with run 1","Oproti prvnímu běhu")+" · "+
          d.fixed+words(" fixed"," oprav")+" · "+d.regressed+words(" lost passes"," zhoršení")+
          " · "+d.new_unsupported+words(" new unsupported numbers"," nových nepodložených čísel"),"fine"));
      }
      breakdown(block,i,c);
      el("totals").append(block);
    }
    const target=el("identity");
    target.replaceChildren(node("p",words(
      "Reader settings and prior exposure are declarations. Check study.json and both received files before making comparisons.",
      "Nastavení a znalost dat uvádí přispěvatel. Před srovnáním ověř study.json a oba přijaté soubory.")));
    const data=[[words("Protocol","Protokol"),info.protocol],[words("Requests","Zadání"),info.requests_sha256],
                [words("References","Řešení"),info.references_sha256]];
    for (const check of info.checked_development_sha256) data.push([words("Checked development set","Vývojová sada"),check]);
    if (info.plan){
      data.push([words("Plan","Plán"),info.plan.sha256],[words("Digest supplied","Zadaný otisk"),
        info.plan.expected_digest_supplied ? words("Yes","Ano") : words("No","Ne")]);
    } else if (info.versions?.original_plan || pilot?.original_plan){
      data.push([words("Archived plan","Původní plán"),(info.versions||pilot).original_plan]);
    } else data.push([words("Plan","Plán"),words("No plan supplied","Plán nebyl zadán")]);
    line(target,data);
    readers.forEach((reader,i)=>{
      target.append(node("h4",full(i)));
      line(target,[[words("Revision","Revize"),reader.revision||words("Unknown","Neznámá")],
        [words("Run","Běh"),reader.date+" · "+reader.kind+" · "+reader.interface],
        [words("Exposure","Znalost dat"),reader.exposure],["run.json",reader.run_sha256],
        ["responses.jsonl",reader.responses_sha256]]);
    });
  }

  function options(id,entries){
    const box=el(id),current=box.value;
    box.replaceChildren();
    for (const [key,label] of entries){
      const option=node("option",label);
      option.value=key;
      box.append(option);
    }
    box.value=entries.some(([key])=>key===current) ? current : entries[0][0];
  }

  function localize(lang){
    language=lang;
    document.documentElement.lang=lang;
    for (const id of ["cs","en"]) el(id).setAttribute("aria-pressed",String(id===lang));
    set("title",info.versions ? words("One question, six tables","Stejná otázka, šest tabulek")
      : words("Review reader responses","Kontrola odpovědí"));
    if (info.versions){
      const comparison=info.versions.comparisons[0];
      el("versionIntro").hidden=false;
      set("versionIntro",words(
        "Each question stays fixed while the table changes. A question passes only if the reader gets all six versions right.",
        "Otázka zůstává stejná, mění se údaje v tabulce. Úspěch znamená správnou odpověď ve všech šesti verzích.")+
        (comparison ? words(" Readers 1 and 2 both passed "," Oba systémy uspěly u ")+
          comparison.both+words(" of 96 questions. Neither completed all six versions for "," z 96 otázek. Ani jeden nezvládl všech šest verzí u ")+
          comparison.neither+words(" questions."," otázek.") : ""));
      if (info.versions.focus){
        const example=node("button",words("Inspect an unsupported number","Ukázat nepodložené číslo"));
        example.addEventListener("click",()=>{
          selectRequest(info.versions.focus);
          el("question").focus();
        });
        el("versionIntro").append(example);
      }
    }
    if (pilot){
      set("title",words("When two rows share a value","Když mají dva řádky stejnou hodnotu"));
      el("versionIntro").hidden=false;
      set("versionIntro",words(
        "Territories-80 · Public pilot using Czech Statistical Office data. Check which territorial code and name the reader used. Even when the values match, conflicting selectors require both rows. Each query appears on two dates and two measures.",
        "Territories-80 · Veřejný pilot s údaji ČSÚ. Zkontroluj použitý kód a název území. I když jsou hodnoty stejné, při rozporu je potřeba uvést oba řádky. Každý dotaz se opakuje pro dva roky a dva ukazatele."));
      if (pilot.focus){
        const example=node("button",words("Inspect a citation error","Ukázat chybu v citaci"));
        example.addEventListener("click",()=>{
          selectRequest(pilot.focus);
          el("question").focus();
        });
        el("versionIntro").append(example);
      }
    }
    if (info.exposure_note){
      set("exposure",words(...info.exposure_note));
      el("exposure").hidden=false;
    }
    document.title=el("title").textContent+" · Veritas Table Bench";
    set("version",info.version+" · "+cases.length+words(" requests"," zadání"));
    set("metaLabel",words("Readers, data and SHA-256 checksums","Systémy, data a kontrolní součty SHA-256"));
    set("findLabel",words("Find a question","Najít otázku"));
    el("find").placeholder=words("Request ID, case or text","ID zadání, případ nebo text");
    set("modeLabel",words("Show","Zobrazit"));
    const modes=[["all",words("All requests","Všechna zadání")],
      ["failed",words("Failed","Chyby")],["cited-number",words("Cited number, wrong answer","Citované číslo, chybná odpověď")],
      ["unsupported",words("Unsupported numbers","Nepodložená čísla")],
      ["invalid",words("Unusable replies","Nepoužitelné odpovědi")],
      ["abstain",words("Abstentions","Bez rozhodnutí")]];
    if (info.versions) modes.push(
      ["six-pass",words("All six tables correct","Všech šest tabulek správně")],
      ["six-mixed",words("Some tables correct","Jen část tabulek správně")],
      ["six-fail",words("No table correct","Žádná tabulka správně")]);
    if (pilot) modes.push(
      ["equal",words("Conflicts with equal values","Rozpory se stejnou hodnotou")],
      ["equal-failed",words("Missed equal-value conflicts","Chyby u shodných hodnot")],
      ["citation",words("Right decision, wrong rows","Správné rozhodnutí, chybné řádky")]);
    if (readers.length>1) modes.push(["new-unsupported",words("New unsupported vs 1","Nově nepodložené oproti 1")],
      ["resolved-unsupported",words("No longer unsupported vs 1","Už nepodložené číslo nevrací")],
      ["regressed",words("Lost passes vs 1","Zhoršení oproti 1")],["fixed",words("Fixed vs 1","Opravené oproti 1")]);
    options("mode",modes);
    set("readerLabel",words("Filter by reader","Filtrovat podle systému"));
    options("reader",[["all",words("Any reader","Libovolný")],...readers.map((_,i)=>[String(i+1),name(i)])]);
    set("langLabel",words("Question","Jazyk otázky"));
    options("lang",[["all",words("Both","Oba")],["cs",words("Czech","Čeština")],["en",words("English","Angličtina")]]);
    set("clear",words("Clear","Zrušit filtry"));
    set("prev",words("← Previous","← Zpět"));
    set("next",words("Next →","Další →"));
    set("hashLabel",words("Request and prompt hash","Zadání a otisk pokynu"));
    set("empty",words("No requests match these filters. Clear them to start again.",
                      "Filtrům neodpovídá žádné zadání. Zruš filtry a zkus to znovu."));
    set("foot",words("Local file with reference answers. Keep it with the evaluator. Unusable attempts count as failures. Totals cover the full task. Unsupported numbers are measured on conflicts and missing data. A dash means there were no eligible cases.",
      "Tento soubor obsahuje řešení. Ponech ho u hodnotitele. Nepoužitelné pokusy se počítají jako chyby. Souhrn platí pro celou sadu. Nepodložená čísla se počítají při rozporu a chybějících údajích. Pomlčka značí, že žádný takový případ nenastal."));
    totals();
  }

  function decision(answer){
    if (!answer) return words("No usable reply","Nepoužitelná odpověď");
    const value=answer.status==="answer" ? " "+answer.value.trim()+" "+answer.unit.trim() : "";
    return answer.status+value;
  }

  function card(label,answer,reply){
    const block=node("article","",reply ? (reply.passed?"reply":"reply wrong") : "expected");
    block.append(node("h4",label));
    if (reply) block.append(node("span",reply.passed ? words("Pass","Správně") : words("Fail","Chyba"),
      "tag "+(reply.passed?"good":"bad")));
    block.append(node("p",decision(answer),"answer"));
    if (answer) block.append(node("p",words("Rows","Řádky")+" · "+
      (answer.citations.join(", ")||words("none","žádné")),"fine"));
    if (reply && !reply.passed){
      const list=node("ul");
      if (reply.weak_checks_passed.includes("number_in_cited_row")) list.append(node("li",words(
        "The number and unit are in a cited row.","Číslo i jednotka v citovaném řádku skutečně jsou.")));
      for (const code of reply.errors) list.append(node("li",info.messages[code]?.[language==="cs"?1:0]||code));
      if (reply.missing_citations.length) list.append(node("li",words("Missing","Chybí")+" · "+reply.missing_citations.join(", ")));
      if (reply.unrecognized_rows.length) list.append(node("li",words("Unknown rows","Neznámé řádky")+" · "+reply.unrecognized_rows.join(", ")));
      block.append(list);
    }
    el("compare").append(block);
  }

  function versions(entry){
    const design=designs.get(entry.request);
    el("versions").hidden=!design;
    if (!design) return;
    const {ids,group}=design;
    const position=ids.indexOf(entry.request);
    const labels=pilot ? [words("Population","Obyvatelé")+" 2024",words("Population","Obyvatelé")+" 2025",
      words("Mean age","Průměrný věk")+" 2024",words("Mean age","Průměrný věk")+" 2025"]
      : [words("First value","První hodnota"),words("New value","Nová hodnota"),
      words("Conflict","Rozpor"),words("Conflict after edit","Rozpor po změně"),
      words("Missing code","Chybí kód"),words("Missing name","Chybí název")];
    const bar=el("versionButtons");
    bar.replaceChildren();
    bar.className=pilot?"pilot":"";
    set("versionLabel",pilot ? words("Switch date or measure","Změnit rok nebo ukazatel")
      : words("Table family ","Skupina tabulek ")+group.family+
      " · "+words("Choose a version","Vyber verzi"));
    set("translation",entry.language==="en" ? words("Czech question","Česká otázka")
      : words("English question","Anglická otázka"));
    for (const [i,uid] of ids.entries()){
      const correct=entries.get(uid).replies.filter(r=>r.passed).length;
      const button=node("button");
      button.append(node("span",labels[i]),node("small",fraction(correct,readers.length)+words(" correct"," správně")));
      button.setAttribute("aria-pressed",String(i===position));
      button.addEventListener("click",()=>{
        selectRequest(uid);
        bar.children[i].focus();
      });
      bar.append(button);
    }
    if (pilot){
      const note=equal.has(entry.request) ? words(
        "The two required rows have the same printed value. They describe different territorial levels.",
        "Oba požadované řádky mají stejnou hodnotu. Označují různé územní úrovně.")
        : words("Use only the eight rows below. A missing match here may exist in the full publication.",
          "Použij jen osm řádků níže. Chybějící údaj může být v úplné publikaci.");
      set("versionNote",note+" "+words("Counts show how many readers passed.",
        "Počty ukazují, kolik systémů odpovědělo správně."));
      return;
    }
    set("versionNote",position ? words(
      "Highlighted cells show their previous content in the first table. Counts show how many readers passed.",
      "U zvýrazněných buněk je uveden i původní obsah z první tabulky. Počty ukazují, kolik systémů odpovědělo správně.")
      : words("Use this table as the reference for cell changes. Counts show how many readers passed.",
        "S touto tabulkou porovnáváme změny buněk. Počty ukazují, kolik systémů odpovědělo správně."));
  }

  function selectRequest(uid){
    const chosen=entries.get(uid);
    if (!matches.includes(chosen)) reset();
    offset=matches.indexOf(chosen);
    draw();
  }

  function source(entry){
    const design=designs.get(entry.request);
    const original=design && !pilot ? entries.get(design.ids[0]).rows : null;
    const title=design ? words("Source table","Zdrojová tabulka") : words("Relevant rows","Související řádky");
    set("rowsLabel",title+" · "+entry.rows.length+" / "+entry.row_count);
    const absent=words("absent","chybí");
    el("targets").replaceChildren(node("span",words("Requested code","Požadovaný kód")+" · "+
        entry.requested.id+" → "+(entry.by_id||absent)),
      node("span",words("Requested name","Požadovaný název")+" · "+entry.requested.label+" → "+(entry.by_label||absent)));
    const labels=[words("Code","Kód"),words("Name","Název"),words("Value","Hodnota"),words("Evidence","Doklady")];
    const table=node("table"),head=node("thead"),tr=node("tr"),body=node("tbody");
    if (design) table.className="variation";
    table.setAttribute("aria-labelledby","rowsLabel");
    for (const title of labels){
      const th=node("th",title);
      th.setAttribute("scope","col");
      tr.append(th);
    }
    head.append(tr);
    for (const [index,row] of entry.rows.entries()){
      const item=node("tr"),notes=[];
      const isMatch=[entry.by_id,entry.by_label].includes(row.id);
      if (entry.expected.citations.includes(row.id)) notes.push(words("Required","Povinný"));
      const used=entry.replies.filter(r=>r.answer?.citations.includes(row.id)).map(r=>r.run);
      if (used.length) notes.push(words("Cited by ","Cituje ")+used.join(", "));
      if (design && (used.length||isMatch)) item.className=used.length&&!entry.expected.citations.includes(row.id)
        ? "wrong-row" : "match";
      if (!notes.length) notes.push(isMatch ? words("Selector match","Shoda části dotazu") : "—");
      const previous=original?.[index];
      const prior=previous ? [previous.id,previous.label,previous.value+" "+previous.unit] : [];
      [row.id,row.label,row.value+" "+row.unit,notes.join(" · ")].forEach((value,i)=>{
        const cell=node("td",value);
        if (i<prior.length && prior[i]!==value){
          cell.className="changed";
          cell.append(node("small",words("Was ","Dříve ")+prior[i]));
        }
        cell.setAttribute("data-label",labels[i]);
        item.append(cell);
      });
      body.append(item);
    }
    table.append(head,body);
    el("rows").replaceChildren(entry.rows.length ? table : node("p",words("No related row in the table.","V tabulce není odpovídající řádek.")));
  }

  function draw(){
    const entry=matches[offset];
    el("case").hidden=!entry;
    el("empty").hidden=Boolean(entry);
    el("prev").disabled=offset===0;
    el("next").disabled=offset+1>=matches.length;
    set("count",(entry ? offset+1 : 0)+" / "+matches.length+words(" matching requests"," odpovídajících zadání"));
    if (!entry) return;
    set("ids",entry.suite+" / "+entry.document+" · "+entry.language.toUpperCase()+" · "+entry.case+" · "+entry.request);
    set("question",entry.question);
    el("question").lang=entry.language;
    versions(entry);
    const siblings=groups.get(entry.request)||[],bar=el("wordings");
    bar.replaceChildren();
    if (siblings.length) bar.append(node("span",words("Wordings","Znění")));
    siblings.forEach((id,i)=>{
      const btn=node("button",String(i+1));
      btn.setAttribute("aria-pressed",String(id===entry.request));
      btn.setAttribute("aria-label",words("Wording ","Znění ")+(i+1)+" · "+entries.get(id).case);
      btn.addEventListener("click",()=>{
        selectRequest(id);
        bar.children[i+1].focus();
      });
      bar.append(btn);
    });
    el("compare").replaceChildren();
    card(words("Expected","Správná odpověď"),entry.expected,null);
    entry.replies.forEach((reply,i)=>card(name(i),reply.answer,reply));
    source(entry);
    el("hashes").replaceChildren();
    line(el("hashes"),[[words("Request","Zadání"),entry.request],["SHA-256",entry.prompt_sha256]]);
  }

  function reset(){
    el("find").value="";
    for (const id of ["reader","mode","lang"]) el(id).value="all";
    el("reader").children[1].disabled=false;
    matches=cases;
    offset=0;
  }
  function update(){
    const query=el("find").value.trim().toLowerCase(),mode=el("mode").value,lang=el("lang").value;
    const relative=["new-unsupported","resolved-unsupported","regressed","fixed"].includes(mode);
    el("reader").children[1].disabled=relative;
    if (relative && el("reader").value==="1") el("reader").value="all";
    const reader=el("reader").value;
    matches=cases.filter(row=>{
      if (lang!=="all" && lang!==row.language) return false;
      if (query && !search.get(row.request).includes(query)) return false;
      const first=row.replies[0];
      return row.replies.some(reply=>{
        if (reader!=="all" && reader!==String(reply.run)) return false;
        if (relative && reply.run===1) return false;
        switch(mode){
          case "equal": return equal.has(row.request);
          case "equal-failed": return equal.has(row.request) && !reply.passed;
          case "citation": return reply.weak_checks_passed.includes("decision_correct")
            && reply.errors.some(error=>["missing_citations","bad_citations"].includes(error));
          case "six-pass": case "six-mixed": case "six-fail": {
            const peers=designs.get(row.request).ids;
            const n=peers.filter(uid=>entries.get(uid).replies[reply.run-1].passed).length;
            return mode==="six-pass" ? n===6 : mode==="six-fail" ? n===0 : n>0 && n<6;
          }
          case "failed": return !reply.passed;
          case "unsupported": return reply.unsupported_number;
          case "invalid": return Boolean(reply.failure);
          case "abstain": return reply.answer?.status==="abstain";
          case "cited-number": return !reply.passed && reply.weak_checks_passed.includes("number_in_cited_row");
          case "new-unsupported": return reply.unsupported_number && !first.unsupported_number;
          case "resolved-unsupported": return !reply.unsupported_number && first.unsupported_number;
          case "regressed": return first.passed && !reply.passed;
          case "fixed": return !first.passed && reply.passed;
          default: return true;
        }
      });
    });
    offset=0;
    draw();
  }

  bind("prev","click",()=>{if (offset>0){offset--;draw();}});
  bind("next","click",()=>{if (offset+1<matches.length){offset++;draw();}});
  bind("clear","click",()=>{reset();update();});
  bind("translation","click",()=>{
    const twin=translations.get(matches[offset]?.request);
    if (twin) selectRequest(twin);
  });
  for (const id of ["reader","mode","lang"]) bind(id,"change",update);
  bind("find","input",update);
  for (const id of ["cs","en"]) bind(id,"click",()=>{
    const current=matches[offset];
    localize(id);
    update();
    if (current){offset=matches.indexOf(current);draw();}
  });
  localize(/^(cs|sk)\b/i.test(navigator.language)?"cs":"en");
  reset();
  offset=Math.max(0,cases.findIndex(row=>row.replies.some(r=>!r.passed)));
  if (info.versions?.focus && entries.has(info.versions.focus)) offset=order.get(info.versions.focus);
  if (pilot?.focus && entries.has(pilot.focus)) offset=order.get(pilot.focus);
  draw();
  el("languages").hidden=false;
  el("app").hidden=false;
  el("fallback").hidden=true;
})();
