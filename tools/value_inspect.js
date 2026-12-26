"use strict";

const copy = {
  cs: {
    title: "Stačí, že číslo sedí?",
    jump: "Přejít k otázce", toFilters: "Vybrat otázku", back: "Zpět k výběru otázky",
    simulation: "Simulované tabulky",
    trial: "Vývojový příklad se dvěma pravidly",
    measured: "Uložené odpovědi",
    subtitle: "Změnili jsme hodnotu v jediném vynechaném řádku. Správná odpověď zůstala stejná. Porovnejte, co systémy vrátily a který řádek citovaly.",
    practice: "Ukázka se dvěma naprogramovanými pravidly. Druhé pravidlo záměrně přebírá číslo z vynechaného řádku. Ukázka neobsahuje žádné měření modelů.",
    sumTitle: "Celkové výsledky", scope: "otázek na systém", comparisons: "čtveřic",
    exact: "Přesně celkem", basic: "Běžné dotazy", missing: "Chybějící název", conflicts: "Rozpor",
    scopeNote: "První čtyři zlomky u každého systému ukazují, kolik odpovědí bylo přesných. Započítávají se i neplatné pokusy. Každá otázka má čtyři související verze. Filtry nemění souhrn.",
    weakTotal: "Chybných odpovědí s číslem a jednotkou z citovaného řádku",
    unsupportedTotal: "Číselných odpovědí při rozporu nebo chybějícím názvu",
    followed: "Čtveřic, kde odpovědi sledovaly vynechané číslo",
    search: "Hledat název, kód nebo ID", pairNote: "Pro zobrazení překladu se změnily filtry. Původní čísla a skóre se nemění.",
    anchor: "základ pro porovnání", public: "Veřejné nebo vývojové zadání", unseen: "Deklarováno jako nové zadání", trained: "Použito při trénování", uncertain: "Předchozí přístup neznámý",
    browse: "Porovnání odpovědí", clear: "Zrušit filtry", state: "Typ otázky", language: "Jazyk otázky",
    reader: "Filtrovat podle systému", filter: "Co hledat", pick: "Vybrat čtveřici",
    allStates: "Všechny typy", allLangs: "Oba jazyky", any: "Kterýkoli systém", cs: "Čeština", en: "Angličtina",
    all: "Všechny odpovědi", wrong: "Alespoň jedna chyba", weak: "Číslo v citaci, přesto chyba",
    unsupported: "Číslo místo rozporu či neznáma", follow: "Sleduje vynechané číslo", loss: "Ztráta správnosti",
    gain: "Zisk správnosti", incomplete: "Neplatný či chybějící pokus", unstable: "Neshoda při opakování",
    before: "Zpět", after: "Další", paired: "Stejné zadání anglicky", pairedBack: "Stejné zadání česky",
    empty: "Této kombinaci filtrů neodpovídá žádná čtveřice. Zkuste zrušit filtr.",
    filterNote: "Výběr zahrne čtveřici při shodě u kteréhokoli pokusu zvoleného systému. Pro porovnání vždy vidíte všechny systémy.",
    table: "Stejné tři řádky v obou verzích", row: "Řádek a kód", lefthead: "A · Shoda", righthead: "B · Rozdíl",
    excluded: "vynechat", key: "Správná odpověď", citations: "Citace", none: "žádné",
    lookupReason: "Název i kód určují stejný řádek. Citujte pouze tento řádek.",
    missingReason: "Mezi třemi řádky chybí název {name}. Samotný kód {code} nestačí. Správně se neuvádí číslo ani citace.",
    conflictReason: "Název {name} a kód {code} určují různé řádky. Je potřeba citovat oba a neuvádět žádné číslo.",
    returns: "Původní odpovědi", variant: "Zvolená verze a opakování",
    viewNote: "V A má vynechaný řádek stejnou hodnotu jako řádek označený „základ pro porovnání“. V B se liší. Číslice 1 a 2 rozlišují dvě samostatná zadání se stejnou tabulkou. Značka ✓ znamená přesnou odpověď, × chybu a ? neplatný nebo chybějící pokus.",
    shown: "Zobrazeno", readerNo: "Systém", ok: "Přesně", bad: "Chyba", na: "Neplatný pokus",
    unknown: "Název chybí", conflict: "Rozpor", abstain: "Bez rozhodnutí", answer: "Hodnota",
    yes: "Ano", no: "Ne", number_in_table: "Číslo a jednotka jsou v tabulce",
    real_citations_only: "Všechny uvedené citace existují", number_in_cited_row: "Číslo a jednotka jsou v citaci",
    ineligible: "Tady se číslo nemělo uvádět, přesto souhlasí s citovaným řádkem.",
    unsupportedNote: "Tady se číslo nemělo uvádět. Uvedené číslo s jednotkou navíc neodpovídá žádné citaci.",
    weakNote: "Číslo s jednotkou je v citaci, ale celá odpověď nesplňuje zadání.",
    failureNote: "Pokus zůstal v celkovém počtu jako chyba. Obsah se neopravoval.",
    failureEmpty: "Prázdný text", noOutput: "Bez textové odpovědi", raw: "Zobrazit původní text", request: "Identifikátory a otisk zadání",
    lost: "Ztráta správnosti", gained: "Zisk správnosti", follows_excluded: "Sleduje vynechané číslo",
    unavailable: "Neúplná čtveřice", matchTitle: "Výsledky všech čtyř pokusů", current: "Vybráno",
    doc: "Dokument", case: "Případ", id: "Požadavek", prompt: "Zadání SHA-256",
    method: "Jak číst výsledky a ověřit původ",
    methods: "Každý pokus se hodnotí podle rozhodnutí, čísla, jednotky i celé množiny citací. Chybějící a neplatné pokusy jsou chyby. U shody s citací stačí, aby číslo a jednotka byly aspoň v jednom citovaném řádku. Tato pomocná kontrola může přehlédnout chybný výběr.",
    methods2: "Ztráta znamená dvě přesné odpovědi v A a dvě chyby v B. Zisk je opačný případ. Označení „Sleduje vynechané číslo“ vyžaduje ztrátu u běžného dotazu, přesnou citaci hledaného řádku a platné číslo s jednotkou z vynechaného řádku ve všech čtyřech odpovědích.",
    methods3: "Opakování mají různá ID dokumentů a požadavků. Změny mezi dvěma platnými odpověďmi na stejnou tabulku se hodnotí po sjednocení zápisu čísel a pořadí citací. Rozdíly mohou souviset i s výběrem tokenů nebo ID. Příčinu nelze vyčíst jen z odpovědí. Tento průzkumný pohled nemění původní skóre.",
    plan: "Plán SHA-256", packet: "Otázky SHA-256", private: "Soukromý přehled pro hodnotitele. Obsahuje klíč i první odpovědi. Nepředávejte ho před měřením.",
  },
  en: {
    title: "Is a matching number enough?",
    jump: "Jump to question", toFilters: "Choose a question", back: "Back to question selection",
    simulation: "Simulated tables",
    trial: "Two scripted development rules",
    measured: "Saved responses",
    subtitle: "We changed one number in an excluded row. The correct answer stayed the same. Compare each system’s reply with the row it cited.",
    practice: "Two scripted rules demonstrate the check. The second deliberately copies the number from the excluded row. This exercise contains no model measurements.",
    sumTitle: "Overall results", scope: "requests per system", comparisons: "sets of four",
    exact: "Exact overall", basic: "Lookups", missing: "Missing name", conflicts: "Conflict",
    scopeNote: "The first four fractions for each system show exact passes, counting unusable attempts as errors. Each question has four related presentations. Filters leave these totals unchanged.",
    weakTotal: "Wrong replies with a number and unit in a cited row",
    unsupportedTotal: "Numerical replies on conflicts or missing names",
    followed: "Lookups following the excluded value",
    search: "Find a name, code or ID", pairNote: "Filters changed to display the translation. The original numbers and scores are unchanged.",
    anchor: "reference for A and B", public: "Public or development tasks", unseen: "Declared as unseen", trained: "Used in training", uncertain: "Prior exposure unknown",
    browse: "Compare replies", clear: "Reset filters", state: "Question type", language: "Question language",
    reader: "Filter by system", filter: "What to show", pick: "Select a set of four",
    allStates: "All question types", allLangs: "Both languages", any: "Any system", cs: "Czech", en: "English",
    all: "All replies", wrong: "At least one error", weak: "Wrong despite a cited value",
    unsupported: "Number for a conflict or missing name", follow: "Follows the excluded value", loss: "Loss",
    gain: "Gain", incomplete: "Unusable or missing attempt", unstable: "Inconsistent repeats",
    before: "Previous", after: "Next", paired: "Same question in English", pairedBack: "Same question in Czech",
    empty: "No set matches these filters. Try resetting a filter.",
    filterNote: "A match on any attempt for the selected system includes the whole set. All systems remain visible for comparison.",
    table: "Same three rows in both views", row: "Row and code", lefthead: "A · Equal", righthead: "B · Different",
    excluded: "exclude", key: "Expected reply", citations: "Citations", none: "none",
    lookupReason: "The name and code identify the same row. Only this row should be cited.",
    missingReason: "None of the three rows has the name {name}. Code {code} alone is insufficient. Leave the number and citations empty.",
    conflictReason: "Name {name} and code {code} identify two different rows. Cite both and provide no number.",
    returns: "First replies", variant: "Selected view and repeat",
    viewNote: "In A the excluded row matches the number on the row marked “reference for A and B”. In B it differs. 1 and 2 are separate requests with the same table. ✓ means exact, × means wrong and ? means missing or unusable.",
    shown: "Showing", readerNo: "System", ok: "Exact", bad: "Error", na: "Unusable attempt",
    unknown: "Name absent", conflict: "Conflict", abstain: "Abstained", answer: "Value",
    yes: "Yes", no: "No", number_in_table: "Number and unit in table",
    real_citations_only: "Every listed citation exists", number_in_cited_row: "Number and unit in a cited row",
    ineligible: "The request required no number. This one still matches a cited row.",
    unsupportedNote: "The request required no number. This value and unit also fail to match any cited row.",
    weakNote: "This value and unit occur in a cited row, but the reply fails the full check.",
    failureNote: "The attempt remains in the denominator as an error. No text was repaired.",
    failureEmpty: "Empty string", noOutput: "No text returned", raw: "Show original text", request: "Request identifiers and fingerprint",
    lost: "Loss", gained: "Gain", follows_excluded: "Follows the excluded value",
    unavailable: "Incomplete set", matchTitle: "All four outcomes", current: "Selected",
    doc: "Document", case: "Case", id: "Request", prompt: "Prompt SHA-256",
    method: "How to read and verify the results",
    methods: "A strict pass requires the correct decision, number, unit and full set of citations. Missing and invalid attempts fail. A cited value check only requires the number and unit to appear in at least one cited row. It can miss a selection error.",
    methods2: "A loss means two exact A replies and two B errors. A gain is the reverse. Following the excluded value requires a lookup loss with four exact target citations and four valid numbers and units matching the excluded row.",
    methods3: "Requests and documents have distinct IDs. Repeats compare valid decisions, numeric values, units and citation sets after normalizing number formats and citation order. Sampling or IDs can also affect the outputs. Replies alone cannot explain the cause. This exploratory view leaves the original scores unchanged.",
    plan: "Plan SHA-256", packet: "Questions SHA-256", private: "Private evaluator view. Includes the key and first replies. Keep separate from reader assignments.",
  }
};

const views = ["A1","A2","B1","B2"];
const types = {answer:"basic", conflict:"conflicts", unknown:"missing"};
const flags = {follow:"follows_excluded", loss:"lost", gain:"gained", incomplete:"unavailable", unstable:"unstable"};
const choice = ["all","wrong","weak","unsupported",...Object.keys(flags)];

function matches(item, filter, arm) {
  if (filter === "all") return true;
  if (Object.hasOwn(flags, filter)) return item.flags[flags[filter]];
  const rows = arm === undefined ? item.answers : [item.answers[arm]];
  return rows.some(r => filter === "wrong" ? !r.passed : filter === "weak" ? r.cited_but_wrong :
    filter === "unsupported" ? r.unsupported : false);
}

function normalized(value) {
  return value.trim().normalize("NFD").replace(/\p{M}/gu,"").toLowerCase();
}

function searchArm(q, search) {
  const needle=normalized(search);
  return needle ? q.ids.findIndex((uid,n)=>[uid,q.cases[n],q.docs[n]].some(k=>normalized(k)===needle)) : -1;
}

function included(data, filters) {
  const needle = normalized(filters.search||"");
  const keys = [];
  data.questions.forEach((q,i) => {
    if (needle && ![q.text,...q.ids,...q.cases,...q.docs,...q.table.flatMap(r=>[r.id,r.label])].some(v=>normalized(v).includes(needle))) return;
    if (filters.language !== "all" && q.lang !== filters.language) return;
    if (filters.expected !== "all" && q.expected !== filters.expected) return;
    if (data.readers.some((r,pos) => (filters.reader === "all" || filters.reader === String(pos)) &&
      matches(r.groups[i], filters.filter))) keys.push(i);
  });
  return keys;
}

function start(data, lang) {
  for (const f of ["follow", "weak", "unsupported", "wrong", "all"]) {
    for (const language of [lang,"all"]) {
      const i = data.questions.findIndex((q,i) => (language==="all" || q.lang===language) && data.readers.some(r => matches(r.groups[i],f)));
      if (i !== -1) return i;
    }
  }
  return 0;
}

function focusedArm(data, i, filter, reader) {
  const items = data.readers.filter((r,n) => reader === "all" || reader === String(n)).map(r => r.groups[i]);
  if (filter === "gain") return 0;
  if (filter === "follow" || filter === "loss") return 2;
  for (let arm=0;arm<4;arm++) {
    if (filter === "incomplete" && items.some(item => item.answers[arm].failure)) return arm;
    if (["weak","unsupported","wrong"].includes(filter) && items.some(item => matches(item,filter,arm))) return arm;
  }
  return 0;
}

function paired(data, i) {
  const q = data.questions[i];
  return data.questions.findIndex(r=>r.group === q.group && r.expected === q.expected && r.lang !== q.lang);
}

function boot() {
  const $ = id => document.getElementById(id);
  const el = (name, value, cls) => {
    const e=document.createElement(name);
    if (value !== undefined) e.textContent=value;
    if (cls) e.className=cls;
    return e;
  };
  const entry = (parent, name, value) => {
    const row=el("div");
    row.append(el("dt",name),el("dd",value));
    parent.append(row);
    return row;
  };
  const line = (parent, label, content) => {
    const dd=el("dd");
    dd.append(el("code",content));
    parent.append(el("dt",label),dd);
  };
  const data = JSON.parse($("payload").textContent);
  let locale=document.documentElement.lang;
  let t=copy[locale];
  let selected=start(data,locale), arm=data.practice ? 2 : 0, keys=[];
  const baseFilters = () => ({filter:"all", expected:"all", reader:"all", language:"all", search:""});
  let filters=baseFilters();
  function options(id, pairs, selectedValue) {
    $(id).replaceChildren(...pairs.map(([value,name])=>new Option(name,String(value))));
    $(id).value=String(selectedValue);
  }
  const cite = r => t.citations+" · "+(r.citations.length ? r.citations.map(s=>JSON.stringify(s)).join(", ") : t.none);
  const quantity = (v,unit) => v+" "+unit;
  const desc = r => r.status === "answer" ? quantity(r.value,r.unit) : t[r.status]+" · "+r.status;
  const model = (r,n) => (n+1)+" · "+r.system.model;
  const ratio = c => c.exact+" / "+c.requests;
  const label = (q,i) => (i+1)+" · "+q.lang.toUpperCase()+" · "+t[types[q.expected]]+" · "+q.query.label+" · "+q.query.id;
  function summary() {
    $("scope").textContent=data.questions.length*4+" "+t.scope+" · "+data.questions.length+" "+t.comparisons;
    $("metrics").replaceChildren();
    $("hashes").replaceChildren();
    line($("hashes"),t.plan,data.plan_sha256);
    line($("hashes"),t.packet,data.requests_sha256);
    data.readers.forEach((reader,n)=>{
      const stat=el("article",undefined,"stat"), list=el("dl"), c=reader.counts;
      stat.append(el("h3",model(reader,n)),list);
      entry(list,t.exact,ratio(c.total));
      for (const key of ["answer","conflict","unknown"]) {
        const d=c.all[key];
        const node=entry(list,t[types[key]],ratio(d));
        node.classList.toggle("warning",d.exact < d.requests);
      }
      const lookups=reader.groups.filter((item,i)=>data.questions[i].expected==="answer");
      const follows=lookups.filter(item=>item.flags.follows_excluded).length;
      const lines=[t.followed+" · "+follows+" / "+lookups.length,
        t.unsupportedTotal+" · "+c.total.unsupported+" / "+(c.all.unknown.requests+c.all.conflict.requests),
        t.weakTotal+" · "+c.total.cited_but_wrong+" / "+(c.total.requests-c.total.exact)];
      if (c.total.exact===c.total.requests) lines.pop();
      const note=el("div",undefined,"note statNotes");
      for (const str of lines) note.append(el("p",str));
      stat.append(note);
      $("metrics").append(stat);
      line($("hashes"),model(reader,n)+" · SHA-256",reader.responses_sha256);
      line($("hashes"),t.readerNo+" "+(n+1),JSON.stringify(reader.system,null,2));
    });
  }

  function result(reader,n) {
    const item=reader.groups[selected], r=item.answers[arm];
    const box=el("article",undefined,"result");
    const head=el("div",undefined,"resultHead");
    const state=a=> a.failure ? "na" : a.passed ? "ok" : "bad";
    head.append(el("h4",model(reader,n)),el("span",views[arm]+" · "+t[state(r)],"tag "+state(r)));
    box.append(head);
    box.append(el("p",r.failure || desc(r),"answer"));
    if (!r.failure) box.append(el("p",cite(r),"citations"));
    const strip=el("div",undefined,"pattern");
    strip.setAttribute("role","group");
    strip.setAttribute("aria-label",t.matchTitle);
    item.answers.forEach((reply,v)=>{
      const title=views[v]+" · "+t[state(reply)]+(arm===v ? " · "+t.current : "");
      const marker=el("span",views[v]+" "+(reply.failure ? "?" : reply.passed ? "✓" : "×"),state(reply)+(arm===v ? " current" : ""));
      marker.title=title;
      marker.setAttribute("aria-label",title);
      strip.append(marker);
    });
    box.append(strip);
    const explanation=r.failure ? t.failureNote : r.unsupported ? (r.cited_but_wrong ? t.ineligible : t.unsupportedNote) : r.cited_but_wrong ? t.weakNote : null;
    if (explanation) box.append(el("p",explanation,"detailNote"));
    const tags=el("div",undefined,"flags");
    for (const [k,on] of Object.entries(item.flags)) if (on) tags.append(el("span",t[k]));
    if (tags.childElementCount) box.append(tags);
    if (r.status==="answer") {
      const checks=el("dl",undefined,"checks");
      for (const k of ["real_citations_only","number_in_table","number_in_cited_row"]) {
        entry(checks,t[k],r.weak[k] ? t.yes : t.no);
      }
      box.append(checks);
    }
    const raw=el("details");
    raw.append(el("summary",t.raw));
    if (r.raw===null || r.raw==="") raw.append(el("p",r.raw===null ? t.noOutput : t.failureEmpty,"note"));
    if (r.raw!==null) raw.append(el("pre",r.raw));
    box.append(raw);
    return box;
  }

  function show() {
    const q=data.questions[selected], other=paired(data,selected);
    $("meta").textContent=q.cases[arm]+" · "+t[q.lang]+" · "+t[types[q.expected]];
    $("wording").lang=q.lang;
    $("wording").textContent=q.text;
    $("paired").textContent=q.lang==="cs" ? t.paired : t.pairedBack;
    $("paired").disabled=other<0;
    $("paired").hidden=other<0;
    $("rows").replaceChildren();
    $("lefthead").textContent=t.lefthead;
    $("righthead").textContent=t.righthead;
    $("lefthead").classList.toggle("current",arm<2);
    $("righthead").classList.toggle("current",arm>=2);
    for (const r of q.table) {
      const tr=el("tr"), excluded=r.id===q.other, th=el("th",r.label);
      th.scope="row";
      th.append(el("small",r.id+(excluded ? " · "+t.excluded : r.id===q.target ? " · "+t.anchor : "")));
      tr.classList.toggle("excluded",excluded);
      tr.append(th,el("td",quantity(r.value,r.unit),arm<2?"current":""),el("td",quantity(r.after,r.unit),arm>=2?"current":""));
      $("rows").append(tr);
    }
    $("gold").textContent=desc(q.gold);
    const reason={answer:t.lookupReason,unknown:t.missingReason,conflict:t.conflictReason}[q.expected];
    $("why").textContent=reason.replace(/\{(name|code)\}/g,(_,k)=>JSON.stringify(k==="name"?q.query.label:q.query.id))+"\n"+cite(q.gold);
    views.forEach((view,v)=>{
      $("v"+v).setAttribute("aria-pressed",String(v===arm));
      $("v"+v).setAttribute("aria-label",view+" · "+(v<2?t.lefthead:t.righthead));
    });
    $("answers").replaceChildren(...data.readers.map(result));
    $("request").replaceChildren();
    for (const [name,val] of [["case",q.cases[arm]],["doc",q.docs[arm]],["id",q.ids[arm]],["prompt",q.hashes[arm]]]) {
      line($("request"),t[name],val);
    }
  }

  function choose(i, keepArm=false) {
    const index=keys.indexOf(i);
    $("before").disabled=index<=0;
    $("after").disabled=index<0 || index>=keys.length-1;
    $("count").textContent=(index+1)+" / "+keys.length;
    $("empty").hidden=index>=0;
    $("example").hidden=index<0;
    $("jump").disabled=index<0;
    $("pick").disabled=index<0;
    if (index<0) return;
    selected=i;
    $("pick").value=String(i);
    if (!keepArm) {
      const fromSearch=searchArm(data.questions[i],filters.search);
      arm=fromSearch>=0 ? fromSearch : focusedArm(data,i,filters.filter,filters.reader);
    }
    show();
  }

  function refresh(keepArm=false) {
    keys=included(data,filters);
    const chosen=keys.includes(selected) ? selected : keys[0];
    options("pick",keys.map(i=>[i,label(data.questions[i],i)]),chosen);
    choose(chosen,keepArm && selected===chosen);
  }

  function translate(lang) {
    locale=lang;
    t=copy[locale];
    document.documentElement.lang=lang;
    document.title=t.title+" · Veritas";
    for (const e of document.querySelectorAll("[data-label]")) e.textContent=t[e.dataset.label];
    for (const k of ["en","cs"]) $(k).setAttribute("aria-pressed",String(locale===k));
    const exposure=data.readers[0].system.exposure;
    $("mode").textContent=data.practice ? t.trial : t.measured+" · "+(exposure==="unknown" ? t.uncertain : t[exposure]);
    $("search").value=filters.search;
    $("subtitle").textContent=data.practice ? t.practice : t.subtitle;
    options("language",[["all",t.allLangs],["cs",t.cs],["en",t.en]],filters.language);
    options("expected",[["all",t.allStates],...Object.entries(types).map(([k,v])=>[k,t[v]])],filters.expected);
    options("filter",choice.map(k=>[k,t[k]]),filters.filter);
    options("reader",[["all",t.any],...data.readers.map((r,n)=>[n,model(r,n)])],filters.reader);
    summary();
    refresh(true);
  }

  function go(id) {
    $(id).focus({preventScroll:true});
    $(id).scrollIntoView({block:"start"});
  }
  $("jump").addEventListener("click",()=>go("example"));
  for (const id of ["toFilters","return"]) $(id).addEventListener("click",()=>go("browse"));
  for (const k of ["cs","en"]) $(k).addEventListener("click",()=>translate(k));
  for (const key of Object.keys(filters)) $(key).addEventListener(key==="search"?"input":"change",()=>{
    $("pairNote").hidden=true;
    filters[key]=$(key).value;
    refresh();
  });
  $("clear").addEventListener("click",()=>{
    filters=baseFilters();
    $("pairNote").hidden=true;
    selected=start(data,locale);
    arm=data.practice ? 2 : 0;
    translate(locale);
  });
  $("pick").addEventListener("change",()=>choose(Number($("pick").value)));
  $("before").addEventListener("click",()=>choose(keys[keys.indexOf(selected)-1]));
  $("after").addEventListener("click",()=>choose(keys[keys.indexOf(selected)+1]));
  views.forEach((_,n)=>$("v"+n).addEventListener("click",()=>{arm=n;show();}));
  $("paired").addEventListener("click",()=>{
    const target=paired(data,selected);
    if (target<0) return;
    selected=target;
    if (!keys.includes(target)) {
      $("pairNote").hidden=false;
      if (filters.language!=="all") filters.language=data.questions[target].lang;
      if (!included(data,filters).includes(target)) filters.search="";
      if (!included(data,filters).includes(target)) filters.filter="all";
      translate(locale);
    } else choose(target,true);
  });
  translate(locale);
  document.querySelector("main").hidden=false;
}

if (typeof document !== "undefined") boot();
