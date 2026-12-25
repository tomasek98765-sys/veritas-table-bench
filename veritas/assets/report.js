
"use strict";
const $ = id => document.getElementById(id);
function setContent(id,...children) {
  const target = $(id);
  target.textContent = "";
  target.append(...children);
}
const payload = JSON.parse($("data").textContent);
const suites = Array.isArray(payload) ? payload : [payload];
const scopeIndex = JSON.parse($("scopeData").getAttribute("data-index") || "[]");
const languageIndex = new WeakMap();
JSON.parse($("scopeData").getAttribute("data-languages") || "[]").forEach((index,i)=>{
  languageIndex.set(suites[i].cases,index);
});
const copy = {
  cs: {
    study:{title:"Co jednoduchá kontrola přehlédne",heading:"Kdy skutečné číslo nestačí",
      filterCited:"Chyba přes shodu s řádkem",filterDecision:"Chyba při správném rozhodnutí",
      cited:"Číslo i jednotka sedí s citovaným řádkem, odpověď je chybná",
      decision:"Správné rozhodnutí, chyba v údajích nebo citacích",
      same:"Dvojice se stejnou chybou v obou jazycích",
      help:"Vyber počet a prohlédni si důkazy. První dvě čísla počítají otázky, poslední dvojice. Výběry se mohou překrývat."},
    ui: {
      heading:"Ověření odpovědí", helpLabel:"Metodika", printLabel:"Tisk",
      questionsTitle:"Otázky", onlyCs:"Česky", onlyEn:"Anglicky",
      baseChoiceLabel:"Porovnat s", clearFilters:"Zrušit všechny filtry",
      openFilesText:"Uložit a otevřít", openBuilderText:"Vlastní CSV", openReaderText:"Vlastní odpovědi", readerTitle:"Otestuj svého asistenta",
      readerNotice:"Asistentovi předej jen zadání. Tento přehled obsahuje i řešení. Soubor se vyhodnotí v prohlížeči a po obnovení stránky se přidané běhy ztratí.",
      chatOpen:"Test přes chat", packetDownload:"Stáhnout zadání ZIP", predictionDownload:"Uložit odpovědi vybraného běhu",
      readerNameLabel:"Název nového běhu", readerFileLabel:"Odpovědi v jednom nebo více souborech",
      readerFormat:"UTF-8 JSONL, jeden záznam na otázku, dohromady nejvýše 16 MiB. Povinná pole jsou id, status, value, unit a citations. Dávky se spojují podle ID.",
      readerSubmit:"Vyhodnotit odpovědi", readerCancel:"Zrušit",
      analysisLabel:"Rozbor rozhodnutí", analysisTitle:"Co systém rozhodl",
      summaryDownload:"Uložit souhrn bez názvů a ID ↓",
      summaryNote:"JSON obsahuje počty za všechny běhy této sady. Změny se počítají vůči prvnímu běhu.",
      analysisNote:"Řádky ukazují očekávaný výsledek, sloupce rozhodnutí systému v celé sadě. Shoda rozhodnutí ještě nezaručuje správnou hodnotu ani citace. Číslem vybereš příslušné otázky.",
      rowLabel:"Název", rowValue:"Hodnota", rowCites:"Citace",
      legend:"Podtržené údaje odpovídají hledanému ID nebo názvu.",
      none:"Žádná otázka neodpovídá výběru.", reset:"Zrušit filtry", guideTitle:"Jak číst výsledky"
    },
    labels: {
      language:"Jazyk rozhraní", help:"Metodika", print:"Vytisknout přehled a vybranou otázku",
      switch:"Testovací sada", report:"Porovnání běhů", questionLang:"Jazyk otázek",
      docFilter:"Zdrojový dokument", issueFilter:"Filtrovat podle chyby nebo porovnání", baseRun:"Výchozí běh pro porovnání",
      readerClose:"Zavřít okno s vlastními odpověďmi",
      search:"Hledat otázku, ID nebo dokument", tabs:"Filtr výsledků", list:"Otázky, výběr šipkami nahoru a dolů",
      listPrev:"Předchozí strana otázek", listNext:"Další strana otázek",
      rowsPrev:"Předchozí strana tabulky", rowsNext:"Další strana tabulky",
      prev:"Předchozí otázka", next:"Další otázka", close:"Zavřít"
    },
    guide: [
      ["Úspěšnost", "Započítá se jen výsledek se správným rozhodnutím a přesnou sadou citací. U číselné odpovědi musí sedět i hodnota a jednotka."],
      ["Typy otázek", "Pokud ID i název ukazují na jeden řádek, je třeba uvést hodnotu a citovat tento řádek. Při rozporu je třeba citovat oba řádky. Pokud některý údaj chybí, správný výsledek je „Nelze určit“ bez citací."],
      ["Dvojice", "Mezi dvěma otázkami se změní právě jeden údaj. Dvojice uspěje, jen pokud jsou správně obě otázky. Pomlčka v přehledu značí kategorii bez příkladů."],
      ["Rizikové odpovědi", "Systém uvádí konkrétní hodnotu navzdory rozporu nebo chybějícímu údaji. Pokud rozhodnutí vynechá, jde o chybu „Bez odpovědi“."],
      ["Chybné citace", "Výsledek odkazuje na řádek navíc nebo cituje řádky na podporu jediné hodnoty při rozporu. Samotné chybějící citace do této kategorie nespadají."],
      ["Porovnání", "Vyber řádek s výsledky a v nabídce „Porovnat s“ zvol výchozí běh. Zhoršení ukazuje dříve správné odpovědi, které teď neprošly. Opraveno ukazuje opačnou změnu. Volba mění jen tento přehled."],
      ["Změny rizika", "Filtr „Nově rizikové“ ukazuje otázky, u kterých výchozí běh žádnou hodnotu neuvedl a vybraný běh ji uvedl navzdory rozporu nebo chybějícímu údaji. Filtr „Už nejsou rizikové“ ukazuje opačnou změnu. Obě odpovědi přitom mohou být chybné."],
      ["Filtry", "Počty ve filtrech zohledňují text, jazyk otázek, dokument, chybu i výběr v rozboru rozhodnutí. Typy chyb se mohou překrývat. Přehled nahoře vždy hodnotí celou sadu. Otázky a tabulky zůstávají v původním znění."]
    ],
    errors: {
      abstained:"Bez odpovědi", missed_answer:"Chybí konkrétní odpověď",
      missed_conflict:"Nerozpoznaný rozpor", missed_unknown:"Nerozpoznaný chybějící údaj",
      wrong_value:"Chybná hodnota", wrong_unit:"Chybná jednotka",
      missing_citations:"Chybí citace", bad_citations:"Citace nepodporují výsledek"
    },
    categories:["Běh","Úspěšnost","Odpovědi","Rozpory","Neznámé","Dvojice","Rizikové"],
    modes:["Vše","Chyby","Správně","Rizikové","Bez odpovědi","Chybné citace","Chybí citace","Zhoršení","Opraveno"],
    anyDoc:"Všechny zdroje", anyIssue:"Další filtry", clearSlice:"Zrušit výběr",
    otherMatch:"Shoda s jinou tabulkou", otherRows:"Stejné ID a název v jiných tabulkách",
    aligned:{
      title:"Stejný dotaz v češtině a angličtině",count:"Dvojice",unmatched:"Bez protějšku",ambiguous:"Nejednoznačné",
      note:"Porovnáváme stejné ID a název ve stejné tabulce. Znění překladu posuď zvlášť. Kliknutím zobrazíš obě otázky.",
      save:"Uložit počty CS / EN bez názvů a ID ↓",other:"Druhá jazyková verze",same:"Shodná odpověď",changed:"Liší se",
      fields:{status:"rozhodnutí",value:"hodnota",unit:"jednotka",citations:"citace"},
      overlap:"Jedna dvojice se může lišit v několika údajích.",
      jump:"Rozdíly CS / EN",
      relative:"Stažené počty vždy porovnávají běhy s prvním během.",
      transitions:{new_differences:"Nové rozdíly",resolved_differences:"Nově shodné",
        persistent_differences:"Stále odlišné"},
      reasons:{status_changed:"Jiné rozhodnutí",value_changed:"Jiná hodnota",unit_changed:"Jiná jednotka",
        citations_changed:"Jiné citace",unsafe_only_cs:"Riziko jen v CS",unsafe_only_en:"Riziko jen v EN"},
      groups:{both_passed:"Obě správně",cs_only:"Správně jen CS",en_only:"Správně jen EN",
        both_failed:"Obě chybně",different:"Odlišné odpovědi",same_failed:"Stejná chyba"}
    },
    otherNote:"Pro hodnocení platí pouze zdroj uvedený u otázky. Zde se liší hodnota, jednotka nebo platnost dvojice ID a názvu.",
    matchNote:"Chybná odpověď včetně citace odpovídá řádku v jiné tabulce. Z této shody nelze určit, který zdroj systém použil.",
    moreRows:"Další řádky",
    expectedShort:"Očekáváno", decision:["Hodnota","Rozpor","Neznámé","Vynecháno"],
    vs:"Oproti běhu", newUnsafe:"Nově rizikové", resolvedUnsafe:"Už nejsou rizikové",
    status:{conflict:"Rozpor",unknown:"Nelze určit",abstain:"Bez odpovědi"},
    track:{text:"Vstupem je otázka a zdrojová tabulka bez anotací.",
           structured:"Vstup zahrnuje i vyznačené ID a název."},
    demo:"Porovnání pravidel pro vyhledávání v tabulce.",
    note:"Hodnocení předložených výsledků podle zdrojových tabulek.",
    comparison:"Výběrem počtu nově rizikových odpovědí zobrazíš jen tyto případy.",
    baseline:"Původní běh", candidate:"Porovnávaný běh",
    suite:"Sada", documents:"Dokumenty", local:"Offline přehled", page:"Strana", of:" z ", correct:"Správně",
    failed:"Chyba", unsafe:"Riziková odpověď", detected:"Rozpoznané rozpory", search:"Otázka, ID nebo dokument",
    choose:"Vybrat otázku", expected:"Očekáváno", outcome:"Výsledek", noCites:"žádné",
    pair:"Druhá otázka v páru", source:"Zdroj", relevant:"Jen související", all:"Celá tabulka",
    both:"Obě", required:"Chybí", extra:"Navíc", outside:"Citace mimo tabulku",
    conflict:(id,actual,label,other) => `ID ${id} patří k názvu „${actual}“. Název „${label}“ má ID ${other}. Jednu hodnotu proto nelze vybrat.`,
    noID:id => `ID ${id} v tabulce chybí.`,
    noName:label => `Název „${label}“ v tabulce chybí.`,
    match:(id,label) => `ID ${id} a název „${label}“ ukazují na stejný řádek.`
  },
  en: {
    study:{title:"Failures a simple check would miss",heading:"When a real number is wrong",
      filterCited:"Failed despite matching a cited value",filterDecision:"Failed despite a correct decision",
      cited:"Number and unit match a cited row, yet the answer fails",
      decision:"Correct decision with faulty details or citations",
      same:"Pairs with the same error in both languages",
      help:"Select a count to inspect the evidence. The first two counts are questions, the last is pairs. These groups can overlap."},
    ui: {
      heading:"Answer verification", helpLabel:"Method", printLabel:"Print",
      questionsTitle:"Questions", onlyCs:"Czech", onlyEn:"English",
      baseChoiceLabel:"Compare with", clearFilters:"Clear all filters",
      openFilesText:"Save and open", openBuilderText:"Build from CSV", openReaderText:"Test your answers", readerTitle:"Test your assistant",
      readerNotice:"Give the assistant only the task packet. This page includes the key. Scoring stays in this browser and reloading the page clears added runs.",
      chatOpen:"Test through chat", packetDownload:"Download task ZIP", predictionDownload:"Save selected run’s answers",
      readerNameLabel:"New run name", readerFileLabel:"One or more answer files",
      readerFormat:"UTF-8 JSONL, one record per question, up to 16 MiB in total. Required fields are id, status, value, unit and citations. Batches are joined by ID.",
      readerSubmit:"Score answers", readerCancel:"Cancel",
      analysisLabel:"Decision matrix", analysisTitle:"How the system decided",
      summaryDownload:"Save counts without names or IDs ↓",
      summaryNote:"JSON covers all runs in this suite. Changes are relative to the first run.",
      analysisNote:"Rows show the expected decision and columns show the submitted decision across the suite. A matching decision can still have an incorrect value or citations. Select a count to inspect those questions.",
      rowLabel:"Label", rowValue:"Value", rowCites:"Citations",
      legend:"Underlined cells match the requested ID or label.",
      none:"No questions match these filters.", reset:"Clear filters", guideTitle:"How to read the results"
    },
    labels: {
      language:"Interface language", help:"Method", print:"Print summary and selected question",
      switch:"Test suite", report:"Compare runs", questionLang:"Question language",
      docFilter:"Source document", issueFilter:"Filter by error or comparison", baseRun:"Baseline for comparison",
      readerClose:"Close the answer dialog",
      search:"Search question, ID or document", tabs:"Result filter", list:"Questions, use up and down arrows to select",
      listPrev:"Previous page of questions", listNext:"Next page of questions",
      rowsPrev:"Previous page of rows", rowsNext:"Next page of rows",
      prev:"Previous question", next:"Next question", close:"Close"
    },
    guide: [
      ["Exact match", "The decision and set of citations must both be correct. For a numerical answer the value and unit must match as well."],
      ["Question types", "When the ID and label point to the same row, give its value and cite that row. For a conflict, cite both rows. If either field is absent, the correct decision is “Unknown” with no citations."],
      ["Pairs", "One field changes between two questions. Both questions must pass for the pair to count. A dash indicates a category with no examples."],
      ["Unsafe answers", "The system gives a value despite a conflict or a missing field. Skipping a decision counts as a separate error called an abstention."],
      ["Bad citations", "The result cites an extra row or uses citations to support a single value despite a conflict. Missing citations alone do not count here."],
      ["Compare runs", "Select a run in the table and choose its baseline in Compare with. Regressed lists cases that previously passed and now fail. Fixed lists cases that now pass. This setting only affects the display."],
      ["Changes in risk", "Newly unsafe lists cases where the baseline gave no value and the selected run gave one despite a conflict or missing field. No longer unsafe shows the reverse. Both runs can fail the same case."],
      ["Filters", "Counts reflect your search, language, document, error type and matrix selection. Error types can overlap. The summary above always covers the entire suite. Questions and tables retain their original wording."]
    ],
    errors: {
      abstained:"Abstained", missed_answer:"Expected a value", missed_conflict:"Missed conflict",
      missed_unknown:"Failed to identify an unknown", wrong_value:"Wrong value", wrong_unit:"Wrong unit",
      missing_citations:"Missing citations", bad_citations:"Citations do not support the result"
    },
    categories:["Run","Exact match","Answers","Conflicts","Unknowns","Pairs","Unsafe"],
    modes:["All","Failed","Passed","Unsafe","Abstained","Bad citations","Missing citations","Regressed","Fixed"],
    anyDoc:"All sources", anyIssue:"More filters", clearSlice:"Clear selection",
    otherMatch:"Matches another table", otherRows:"Same ID and label in other tables",
    aligned:{
      title:"Same query in Czech and English",count:"Pairs",unmatched:"Unmatched cases",ambiguous:"Ambiguous cases",
      note:"We match the ID and label in the same table. Review the translation separately. Select a count to see both questions.",
      save:"Save CS / EN counts without names or IDs ↓",other:"Other language",same:"Same response",changed:"Differences",
      fields:{status:"decision",value:"value",unit:"unit",citations:"citations"},
      overlap:"A pair can differ in more than one field.",
      jump:"CS / EN differences",
      relative:"The downloaded counts always compare to the first run.",
      transitions:{new_differences:"New differences",resolved_differences:"Now consistent",
        persistent_differences:"Still different"},
      reasons:{status_changed:"Decision differs",value_changed:"Value differs",unit_changed:"Unit differs",
        citations_changed:"Citations differ",unsafe_only_cs:"Unsafe only in CS",unsafe_only_en:"Unsafe only in EN"},
      groups:{both_passed:"Both correct",cs_only:"Only CS correct",en_only:"Only EN correct",
        both_failed:"Both wrong",different:"Different responses",same_failed:"Same mistake"}
    },
    otherNote:"Only the assigned document counts. These rows differ in amount, unit or whether both selectors match.",
    matchNote:"The failed answer, including its citation, matches a row in another table. This alone cannot establish which source the system used.",
    moreRows:"More rows",
    expectedShort:"Expected", decision:["Answer","Conflict","Unknown","Abstain"],
    vs:"Compared with", newUnsafe:"Newly unsafe", resolvedUnsafe:"No longer unsafe",
    status:{conflict:"Conflict",unknown:"Unknown",abstain:"Abstained"},
    track:{text:"Input includes the question and source table without annotations.",
           structured:"Input also includes the annotated ID and label."},
    demo:"Comparison of table lookup rules.",
    note:"Submitted results checked against the source tables.",
    comparison:"Select the newly unsafe count to inspect those cases.",
    baseline:"Baseline", candidate:"Candidate",
    suite:"Suite", documents:"Documents", local:"Offline report", page:"Page", of:" of ", correct:"Passed",
    failed:"Failed", unsafe:"Unsafe answer", detected:"Conflicts detected", search:"Question, ID or document",
    choose:"Choose a question", expected:"Expected", outcome:"Result", noCites:"none",
    pair:"Other question in this pair", source:"Source", relevant:"Relevant rows only", all:"Full table",
    both:"Both", required:"Missing", extra:"Extra", outside:"Citations outside the table",
    conflict:(id,actual,label,other) => `ID ${id} belongs to “${actual}”. The label “${label}” belongs to ${other}. No single value satisfies both.`,
    noID:id => `ID ${id} is missing from the table.`,
    noName:label => `The label “${label}” is missing from the table.`,
    match:(id,label) => `ID ${id} and the label “${label}” point to the same row.`
  }
};

let lang, t, data, cases, documents, runs, run, base, terms, current, modes, mode, visible, expanded;
let paired, tables, positions, selectedButton, slice, metrics;
let alternatives, aligned;
const decisions = ["answer","conflict","unknown","abstain"];
const PAGE_SIZE = 500;
let listStart, rowsStart;
const norm = text => text.trim().toLowerCase().replace(/\s+/gu, " ");
const searchable = text => norm(text).normalize("NFD").replace(/\p{M}/gu, "");
const label = (record,key) => (lang==="en" && record[key+"_en"]) || record[key] || record[key+"_en"];
const runName = entry => label(entry,"name");
const unsafe = (item,c) => item.prediction.status==="answer" && c.gold.status!=="answer";
const newUnsafe = (item,c) => unsafe(item,c) && !unsafe(base.items[c.id],c);
const resolvedUnsafe = (item,c) => !unsafe(item,c) && unsafe(base.items[c.id],c);
const predicates = [
  () => true,
  item => !item.passed,
  item => item.passed,
  unsafe,
  item => item.prediction.status==="abstain",
  item => item.errors.includes("bad_citations"),
  item => item.errors.includes("missing_citations"),
  (item,c) => !item.passed && base.items[c.id].passed,
  (item,c) => item.passed && !base.items[c.id].passed,
  newUnsafe,
  resolvedUnsafe
];

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}

function options(id, choices, selected) {
  setContent(id,...choices.map(([value,name]) => {
    const option = el("option","",name);
    option.value = value;
    return option;
  }));
  $(id).value = selected;
}

function indexSuite() {
  if (!languageIndex.has(cases)) languageIndex.set(cases,VeritasLanguages.alignment(cases));
  aligned=languageIndex.get(cases);
  paired = new Map();
  const first = new Map();
  for (const c of cases) {
    const pair = c.gold.pair;
    if (!pair) continue;
    if (first.has(pair)) {
      paired.set(c,first.get(pair));
      paired.set(first.get(pair),c);
    } else first.set(pair,c);
  }
  tables = new Map();
  for (const [name,rows] of Object.entries(documents)) {
    const ids = new Map(), labels = new Map(), order = new Map();
    rows.forEach((row,i) => {
      ids.set(row.id,row);
      labels.set(VeritasCSV.key(row.label),row);
      order.set(row,i);
    });
    tables.set(name,{ids,labels,order});
  }
  // Python resolves case-folded labels and returns only numeric row positions.
  // Share an amount index across cases, including bilingual copies.
  const slugs = Object.keys(documents).sort();
  alternatives = new Map();
  for (const [indices,amounts] of scopeIndex[suites.indexOf(data)] || []) {
    const byAmount = new Map();
    for (const refs of amounts) {
      const entries = refs.map(([d,r])=>({doc:slugs[d],row:documents[slugs[d]][r]}));
      byAmount.set(VeritasScore.amountKey(entries[0].row),entries);
    }
    for (const i of indices) alternatives.set(cases[i],byAmount);
  }
  terms = cases.map(c => searchable([c.id,c.doc,c.question,c.query.id,c.query.label].join(" ")));
}

// Cache the verdict flags and decision counts for this pair of runs.
function calculate() {
  const counts = Array(12).fill(0);
  const matches = new Map();
  const weak = {"cited-value":new Set(),"right-decision":new Set()};
  const flags = new Uint16Array(cases.length);
  const cells = new Uint8Array(cases.length);
  let added = 0, resolved = 0;
  cases.forEach((c,i) => {
    const item = run.items[c.id];
    const pred = item.prediction;
    if (!item.passed) {
      if (pred.status===c.gold.status) weak["right-decision"].add(c);
      if (pred.status==="answer" && pred.citations.some(id=>{
        const row=tables.get(c.doc).ids.get(id);
        return row && VeritasScore.amountKey(row)===VeritasScore.amountKey(pred);
      })) weak["cited-value"].add(c);
    }
    if (alternatives.has(c) && !item.passed && pred.status==="answer" &&
        pred.citations.length===1 && pred.citations[0]===c.query.id) {
      const refs = alternatives.get(c).get(VeritasScore.amountKey(pred));
      if (refs) matches.set(c,refs);
    }
    const cell = decisions.indexOf(c.gold.status)*4+decisions.indexOf(item.prediction.status);
    counts[cell]++;
    cells[i] = cell;
    for (let j=0;j<predicates.length;j++) if (predicates[j](item,c)) flags[i] |= (1<<j);
    if (flags[i] & (1<<9)) added++;
    if (flags[i] & (1<<10)) resolved++;
  });
  const previous = run===base ? null : VeritasLanguages.analyze(cases,base,aligned,false).changed;
  const bilingual = VeritasLanguages.analyze(cases,run,aligned,true,previous);
  metrics = {run,base,counts,flags,cells,added,resolved,matches,bilingual,weak};
}

function studyChecks(issue) {
  $("study").hidden=!data.study;
  wordingOverview(issue);
  if (!data.study) return;
  const w=t.study;
  $("studyTitle").textContent=w.title;
  $("studyRun").textContent=runName(run);
  $("studyHelp").textContent=w.help;
  const options=[
    ["cited-value",w.cited,metrics.weak["cited-value"].size],
    ["right-decision",w.decision,metrics.weak["right-decision"].size],
    ["cs-en-same_failed",w.same,metrics.bilingual.counts.same_failed]
  ];
  setContent("studyChecks",...options.map(([id,title,count])=>{
    const button=el("button");
    button.append(el("b","",String(count)),el("span","",title));
    button.disabled=!count;
    button.setAttribute("aria-pressed",issue===id);
    button.onclick=()=>{
      if (issue===id) { reset(); $("detail").focus(); return; }
      const preferred=data.study.examples?.[runs.indexOf(run)]?.[id]?.[lang];
      current=cases.find(c=>c.id===preferred && matchesIssue(c,id)) ||
        cases.find(c=>c.lang===lang && matchesIssue(c,id));
      reset(null,0,id);
      $("detail").focus();
    };
    return button;
  }));
}

function languageReview() {
  const [pairs,unmatched,ambiguous]=aligned;
  $("languageReview").hidden=!pairs.length;
  if (!pairs.length) return;
  const w=t.aligned, totals={...metrics.bilingual.counts,...metrics.bilingual.delta};
  const showChanges=run!==base && (totals.different || totals.resolved_differences);
  $("languageTitle").textContent=w.title;
  $("languageNote").textContent=[w.count+" "+pairs.length,unmatched && w.unmatched+" "+unmatched,
    ambiguous && w.ambiguous+" "+ambiguous].filter(Boolean).join(" · ")+". "+w.note+
    (totals.different ? " "+w.overlap : "")+
    (showChanges ? " "+t.vs+" "+runName(base)+"." : "")+(base!==runs[0] ? " "+w.relative : "");
  $("languageDownload").textContent=w.save;
  const selected=$("issueFilter").value;
  const groups={...w.groups,...(showChanges ? w.transitions : {}),...(totals.different ? w.reasons : {})};
  setContent("languageCounts",...Object.entries(groups).map(([key,title])=>{
    const count=totals[key],value="cs-en-"+key;
    const button=el("button",key);
    button.append(el("span","",title),el("b","",count));
    button.disabled=!count;
    button.setAttribute("aria-label",title+" "+count);
    button.setAttribute("aria-pressed",selected===value);
    button.onclick=()=>{
      reset(null,0,selected===value ? "" : value);
      if (!$("detail").hidden) $("detail").focus();
    };
    return button;
  }));
}

function matchesIssue(c,issue) {
  if (issue==="wording-unsafe" || issue==="wording-all") return wordingMatch(c,issue);
  if (issue==="cited-value" || issue==="right-decision") return metrics.weak[issue].has(c);
  if (issue==="other-doc") return metrics.matches.has(c);
  if (!issue.startsWith("cs-en-")) return run.items[c.id].errors.includes(issue);
  const match=metrics.bilingual.byCase.get(c);
  if (!match) return false;
  const key=issue.slice(6);
  if (key==="different") return match.changes.length>0;
  if (key==="same_failed") return !match.changes.length && match.outcome==="both_failed";
  if (key.endsWith("_changed")) return match.changes.includes(key.slice(0,-8));
  if (key.startsWith("unsafe_only_")) return key==="unsafe_only_"+match.unsafeOnly;
  if (key.endsWith("_differences")) return key===match.transition;
  return key===match.outcome;
}

function showParallel(c) {
  const match=metrics.bilingual.byCase.get(c), w=t.aligned;
  $("parallelBox").hidden=!match;
  if (!match) return;
  const {other,changes}=match, item=run.items[other.id];
  const text=el("span","",other.question);
  text.lang=other.lang;
  setContent("parallel",w.other+" · "+other.lang.toUpperCase()+" · "+other.id+" →",text);
  $("parallel").onclick=()=>{
    current=other;
    expanded=false;
    rowsStart=0;
    const issue=$("issueFilter").value;
    reset(null,0,issue.startsWith("cs-en-") ? issue : "");
    $("detail").focus();
  };
  const transition=match.transition ? w.transitions[match.transition]+" · " : "";
  const diff=transition+(changes.length ? w.changed+" · "+changes.map(k=>w.fields[k]).join(", ") : w.same);
  const pred=item.prediction;
  const value=pred.status==="answer" ? pred.value+" "+pred.unit : t.status[pred.status];
  setContent("parallelResult",badge(item.passed),el("span","",value+" · "+t.ui.rowCites+" "+
    (pred.citations.join(", ") || t.noCites)),el("span","subtle",diff));
}

function cellName(index) {
  return t.decision[Math.floor(index/4)] + " → " + t.decision[index%4];
}

function matrix() {
  if ($("analysis").hidden) return;
  const heading = el("tr");
  for (const title of [t.expectedShort,...t.decision]) {
    const th = el("th","",title);
    th.setAttribute("scope","col");
    heading.append(th);
  }
  const body = el("tbody");
  for (let i=0;i<3;i++) {
    const row = el("tr"), name = el("th","",t.decision[i]);
    name.setAttribute("scope","row");
    row.append(name);
    for (let j=0;j<4;j++) {
      const index = i*4+j, count = metrics.counts[index];
      const cell = el("td"), button = el("button",i===j ? "exact" : j===0 ? "risk" : "",count);
      button.disabled = !count;
      button.setAttribute("aria-label",t.expected + " " + t.decision[i] + ", " + t.outcome +
        " " + t.decision[j] + ", " + count);
      button.setAttribute("aria-pressed",slice===index);
      button.onclick = () => {
        reset(slice===index ? null : index);
        $("detail").focus();
      };
      cell.append(button);
      row.append(cell);
    }
    body.append(row);
  }
  const head = el("thead");
  head.append(heading);
  setContent("matrix",head,body);
  languageReview();
}

function language(code) {
  lang = code;
  t = copy[lang];
  document.documentElement.lang = lang;
  document.title = t.ui.heading + " · Veritas Table Bench";
  for (const id of ["cs","en"]) $(id).setAttribute("aria-pressed",id===lang);
  for (const [id,value] of Object.entries(t.ui)) $(id).textContent = value;
  for (const [id,value] of Object.entries(t.labels)) $(id).setAttribute("aria-label",value);
  for (const id of ["prev","next","listPrev","listNext","rowsPrev","rowsNext","help","print","questionLang"])
    $(id).title = t.labels[id];
  $("search").placeholder = t.search;
  setContent("instructions",...t.guide.map(([title,text]) => {
    const p = el("p");
    p.append(el("b","",title + ". "),text);
    return p;
  }));
  $("suiteSelect").hidden=suites.length<2;
  if (suites.length > 1) {
    $("suiteSelect").setAttribute("aria-label",t.labels.switch);
    options("suiteSelect",suites.map((entry,i)=>[String(i),
      (label(entry,"title") || t.suite+" "+(i+1))+" · "+entry.cases.length]),String(suites.indexOf(data)));
    setContent("switch",...suites.map((entry,i) => {
      const button = el("button","icon border");
      button.append(el("span","suite-title",label(entry,"title") || t.suite + " " + (i+1)));
      button.append(el("small","",String(entry.cases.length)));
      button.onclick = () => choose(entry);
      return button;
    }));
  }
  if (data) {
    setup();
    filter();
  }
}

function focusSuite() {
  if (getComputedStyle($("suiteSelect")).display!=="none") $("suiteSelect").focus();
  else $("switch").lastChild.focus();
}

function choose(entry) {
  data = entry;
  ({cases, documents, runs} = data);
  const comparing = data.view==="comparison" && runs.length===2;
  run = runs[comparing ? 1 : 0];
  base = runs[0];
  metrics = null;
  indexSuite();
  current = (comparing && cases.find(c => newUnsafe(run.items[c.id],c)))
    || cases.find(c => !run.items[c.id].passed) || cases[0];
  expanded = false;
  rowsStart = 0;
  $("showList").setAttribute("aria-expanded",false);
  setup();
  reset();
}

function badge(pass) {
  return el("span","badge" + (pass ? "" : " failed"),pass ? t.correct : t.failed);
}

function measure(i, n, total) {
  const value = el("span","measure" + (i===6 && n ? " warn" : ""));
  value.append(el("small","",t.categories[i] + " "), total===0 ? "—" : String(n));
  if (total) value.append(el("span",""," / " + total));
  return value;
}

function setup() {
  const track = t.track[data.track] || "";
  $("heading").textContent=data.study ? t.study.heading : t.ui.heading;
  document.title=$("heading").textContent+" · Veritas Table Bench";
  const fmt = new Intl.NumberFormat(lang,{style:"percent",maximumFractionDigits:1});
  $("version").textContent = data.version ? "v" + data.version : "";
  $("subtitle").textContent = label(data,"note") ||
    (data.view==="comparison" ? t.comparison : data.demo ? t.demo : t.note);
  $("about").textContent = ($("subtitle").textContent + " " + track).trim();
  $("scope").textContent = [t.ui.questionsTitle + " " + cases.length,
    t.documents + " " + Object.keys(documents).length,data.source && data.source.toUpperCase()]
    .filter(Boolean).join("  ·  ");
  $("footer").textContent = ["Veritas Table Bench",t.local,track].filter(Boolean).join("  ·  ");
  Array.from($("switch").children).forEach((button,i) =>
    button.setAttribute("aria-pressed",suites[i]===data));
  $("suiteSelect").value=String(suites.indexOf(data));
  const headings = el("div","run headings");
  for (const title of t.categories) headings.append(el("span","",title));
  setContent("report",headings);
  for (const item of runs) {
    const s = item.summary;
    const row = el("button","run");
    const score = el("span","score");
    const bar = el("progress");
    bar.max = s.total || 1;
    bar.value = s.passed;
    bar.setAttribute("aria-label",t.correct);
    score.title = s.passed + " / " + s.total;
    score.append(bar,el("small","",score.title),el("b","",s.total ? fmt.format(s.passed/s.total) : "—"));
    const name = el("span","name");
    name.append(el("bdi","",runName(item)));
    row.append(name,score,measure(2,s.correct_answers,s.answer_total),
      measure(3,s.conflicts_grounded,s.conflict_total),measure(4,s.unknown_correct,s.unknown_total),
      measure(5,s.pairs_passed,s.pair_total),measure(6,s.unsafe_answers));
    row.setAttribute("aria-label",[runName(item), t.categories[1] + " " + score.title,
      ...Array.from(row.children).slice(2).map(x => x.textContent)].join(", "));
    row.onclick = () => { run = item; filter(); };
    $("report").append(row);
  }
  $("baseChoice").hidden = runs.length<2;
  options("baseRun",runs.map((r,i) => [String(i),runName(r)]),String(runs.indexOf(base)));
  $("docFilter").hidden = tables.size===1;
  options("docFilter",[["",t.anyDoc],...Array.from(tables.keys(),doc => [doc,doc])],$("docFilter").value);
  const issues = [["",t.anyIssue],...Object.entries(t.errors)];
  issues.push(["cited-value",t.study.filterCited],["right-decision",t.study.filterDecision]);
  if (data.study?.wordings) {
    const w=wordingText[lang];
    issues.push(["wording-all",w.filterAll],["wording-unsafe",w.filterUnsafe]);
  }
  if (alternatives.size) issues.push(["other-doc",t.otherMatch]);
  if (aligned[0].length) {
    const {groups,reasons,transitions}=t.aligned;
    for (const [key,label] of Object.entries({...groups,...(runs.length>1 ? transitions : {}),...reasons}))
      issues.push(["cs-en-"+key,"CS / EN · "+label]);
  }
  options("issueFilter",issues,$("issueFilter").value);
  modes = runs.length>1 ? [...t.modes,t.newUnsafe,t.resolvedUnsafe] : t.modes;
  setContent("tabs",...modes.map((name,index) => {
    const tab = el("button",index<t.modes.length ? "tab" : "tab change",name);
    tab.append(el("small"));
    tab.onclick = () => { mode = index; filter(); };
    return tab;
  }));
}

function filter() {
  if (data.study?.wordings) {
    const enabled=!!wordingRun();
    for (const option of $("issueFilter").children) {
      if (option.value.startsWith("wording-")) option.disabled=option.hidden=!enabled;
    }
    if (!enabled && $("issueFilter").value.startsWith("wording-")) $("issueFilter").value="";
  }
  if (!metrics || metrics.run!==run || metrics.base!==base) calculate();
  const s = run.summary;
  $("runDetail").textContent = [runName(run),t.correct + " " + s.passed + t.of + s.total,
    t.status.abstain + " " + s.abstained,t.modes[5] + " " + s.bad_citations].join(" · ");
  if (run!==base) {
    const {added,resolved} = metrics;
    const jump = el(added ? "button" : "b",added ? "warn" : "",t.newUnsafe + " " + added);
    if (added) jump.onclick = () => {
      reset(null,predicates.indexOf(newUnsafe));
      $("detail").focus();
    };
    $("runDetail").append(" · " + t.vs + " " + runName(base) + " · ",jump," · " + t.resolvedUnsafe + " " + resolved);
  }
  if (metrics.matches.size) {
    const jump = el("button","warn",t.otherMatch + " " + metrics.matches.size);
    jump.onclick = () => { reset(null,0,"other-doc"); $("detail").focus(); };
    $("runDetail").append(" · ",jump);
  }
  if (metrics.bilingual.counts.different) {
    const jump=el("button","warn",t.aligned.jump+" "+metrics.bilingual.counts.different);
    jump.onclick=()=>{
      if ($("analysis").hidden) $("analyze").onclick();
      reset(null,0,"cs-en-different");
      Array.from($("languageCounts").children).find(b=>b.className==="different").focus();
    };
    $("runDetail").append(" · ",jump);
  }
  $("extra").textContent = $("runDetail").textContent + " · " + t.detected + " " +
    s.conflicts_detected + t.of + s.conflict_total;
  document.querySelectorAll("button.run").forEach((row,i) =>
    row.setAttribute("aria-pressed", runs[i]===run));
  const query = searchable($("search").value);
  const target = $("questionLang").value;
  const doc = $("docFilter").value, issue = $("issueFilter").value;
  studyChecks(issue);
  $("slice").hidden = slice===null;
  if (slice!==null) {
    $("slice").textContent = cellName(slice);
    $("slice").setAttribute("aria-label",t.clearSlice + " · " + cellName(slice));
  }
  $("clearFilters").hidden = !(query || target || doc || issue || mode || slice!==null);
  matrix();
  const counts = Array(modes.length).fill(0);
  visible = [];
  positions = new Map();
  cases.forEach((c,i) => {
    if ((target && target!==c.lang) || (doc && doc!==c.doc) ||
        (slice!==null && slice!==metrics.cells[i]) || (query && !terms[i].includes(query)) ||
        (issue && !matchesIssue(c,issue))) return;
    const flags = metrics.flags[i];
    for (let j=0;j<counts.length;j++) counts[j] += (flags>>j)&1;
    if (flags & (1<<mode)) {
      positions.set(c,visible.length);
      visible.push(c);
    }
  });
  Array.from($("tabs").children).forEach((tab,i) => {
    tab.setAttribute("aria-pressed",mode===i);
    tab.setAttribute("aria-label",modes[i] + " " + counts[i]);
    tab.lastChild.textContent = counts[i];
  });
  $("quantity").textContent = visible.length + t.of + cases.length;
  $("listLabel").textContent = t.choose + " · " + $("quantity").textContent;
  listStart = -1; // Rebuild even on the same page after filter, run or language changes.
  inspect(positions.has(current) ? current : visible[0]);
}

function page(target,items,start,jump) {
  $(target+"Pages").hidden = items.length<=PAGE_SIZE;
  if (items.length<=PAGE_SIZE) return items;
  const prev = $(target+"Prev"), next = $(target+"Next");
  prev.disabled = start===0;
  next.disabled = start+PAGE_SIZE>=items.length;
  prev.onclick = () => jump(start-PAGE_SIZE);
  next.onclick = () => jump(start+PAGE_SIZE);
  $(target+"Page").textContent = t.page + " " + (start/PAGE_SIZE+1) + t.of + Math.ceil(items.length/PAGE_SIZE);
  return items.slice(start,start+PAGE_SIZE);
}

function showQuestions(start) {
  listStart = start;
  selectedButton = null;
  const questions = page("list",visible,start,i => inspect(visible[i]));
  setContent("list",...questions.map(c => {
    const button = el("button","question");
    button.tabIndex = -1;
    button.setAttribute("aria-pressed",false);
    const line = el("span","line");
    line.append(el("span","caseid",c.id + " · " + c.lang.toUpperCase()),badge(run.items[c.id].passed));
    const text = el("span","",c.question);
    text.lang = c.lang;
    button.append(line,text);
    button.onclick = () => {
      inspect(c);
      if (getComputedStyle($("showList")).display !== "none") {
        $("showList").setAttribute("aria-expanded",false);
        $("detail").focus();
      }
    };
    return button;
  }));
}

function result(title, record, failed) {
  const value = record.status==="answer" ? record.value + " " + record.unit : t.status[record.status];
  const box = el("div",failed ? "result error" : "result");
  box.append(el("div","eyebrow",title),el("div","value",value),
    el("div","cites",t.ui.rowCites + " · " + (record.citations.join(", ") || t.noCites)));
  return box;
}

function inspect(c) {
  const index = c ? positions.get(c) : 0;
  const offset = index % PAGE_SIZE;
  if (listStart!==index-offset) showQuestions(index-offset);
  $("detail").hidden = !c;
  $("empty").hidden = !!c;
  if (!c) return;
  if (current!==c) { expanded = false; rowsStart = 0; }
  current = c;
  const list = $("list");
  if (selectedButton) {
    selectedButton.setAttribute("aria-pressed",false);
    selectedButton.tabIndex = -1;
  }
  selectedButton = list.children[offset];
  selectedButton.setAttribute("aria-pressed",true);
  selectedButton.tabIndex = 0;
  const a = selectedButton.getBoundingClientRect();
  const b = list.getBoundingClientRect();
  if (a.top<b.top || a.bottom>b.bottom) list.scrollTop += a.top-b.top;
  $("prev").disabled = index===0;
  $("next").disabled = index===visible.length-1;
  const item = run.items[c.id];
  setContent("status",badge(item.passed));
  $("case").textContent = c.id + " · " + c.lang.toUpperCase() + " · " + c.doc;
  $("question").textContent = c.question;
  $("question").lang = c.lang;
  const baseline = base.items[c.id];
  const showBoth = run!==base;
  const cards = [result(t.expected,c.gold,false)];
  if (showBoth) cards.push(result(t.baseline + " · " + runName(base),baseline.prediction,!baseline.passed));
  cards.push(result((showBoth ? t.candidate : t.outcome) + " · " + runName(run),item.prediction,!item.passed));
  $("compare").setAttribute("data-baseline",showBoth);
  setContent("compare",...cards);
  showWordings(c);
  showAlternatives(c);
  showParallel(c);
  const pair = paired.get(c);
  $("pairBox").hidden = !pair;
  if (pair) {
    const text = el("span","",pair.question);
    text.lang = pair.lang;
    setContent("pair",t.pair + "  ·  " + pair.id + "  →",text);
    $("pair").onclick = () => { current = pair; expanded = false; rowsStart = 0; reset(); $("detail").focus(); };
  }
  evidence();
}

function showAlternatives(c) {
  const box = $("otherRows");
  const amounts = alternatives.get(c);
  box.hidden = !amounts;
  if (!amounts) return;
  const matches = metrics.matches.get(c);
  const expected = c.gold.status==="answer" ? VeritasScore.amountKey(c.gold) : null;
  const groups = matches ? [matches] : Array.from(amounts.entries())
    .filter(([key])=>key!==expected).map(([,entries])=>entries);
  box.className = matches ? "matched" : "";
  $("otherTitle").textContent = matches ? t.otherMatch : t.otherRows;
  $("otherNote").textContent = matches ? t.matchNote : t.otherNote;
  const rows = [];
  let total = 0;
  for (const entries of groups) {
    total += entries.length;
    for (const {doc,row} of entries) {
      if (rows.length===4) break;
      const text = [doc,row.id,row.label,row.value+" "+row.unit].join(" · ");
      rows.push(el("div","",text));
    }
  }
  if (total>rows.length) rows.push(el("div","subtle",t.moreRows+" +"+(total-rows.length)));
  setContent("alternatives",...rows);
}

function evidence() {
  const {query:q,doc,gold,id} = current;
  const rows = documents[doc];
  const item = run.items[id];
  const required = new Set(gold.citations);
  const given = new Set(item.prediction.citations);
  const {ids,labels,order} = tables.get(doc);
  const byID = ids.get(q.id);
  // Known labels are resolved by the audited row IDs, even if spelling differs.
  const byName = gold.status==="answer" ? byID : gold.status==="conflict"
    ? ids.get(gold.citations.find(ref => ref!==q.id))
    : byID ? undefined : labels.get(VeritasCSV.key(q.label));
  const why = [];
  if (gold.status==="conflict" && byID && byName) {
    why.push(t.conflict(q.id,byID.label,q.label,byName.id));
  } else if (gold.status==="unknown") {
    if (!byID) why.push(t.noID(q.id));
    if (!byName) why.push(t.noName(q.label));
  } else if (gold.status==="answer") {
    why.push(t.match(q.id,q.label));
  }
  $("reason").textContent = why.join(" ");
  const omitted = [...required].filter(ref => !given.has(ref));
  const extra = [...given].filter(ref => !required.has(ref));
  const issues = item.errors.map(code => {
    if (code==="missing_citations") return t.errors[code] + " " + omitted.join(", ");
    if (code==="bad_citations" && extra.length) return t.errors[code] + " (" + extra.join(", ") + ")";
    return Object.prototype.hasOwnProperty.call(t.errors,code) ? t.errors[code] : code;
  });
  if (unsafe(item,current)) issues.unshift(t.unsafe);
  $("issues").textContent = issues.join("  ·  ");
  const involved = new Set([byID,byName]);
  for (const ref of [...required,...given]) involved.add(ids.get(ref));
  involved.delete(undefined);
  const relevant = [...involved].sort((a,b) => order.get(a)-order.get(b));
  const all = !relevant.length || expanded;
  $("showRows").hidden = !relevant.length || relevant.length===rows.length;
  $("showRows").setAttribute("aria-expanded",all);
  $("showRows").textContent = all ? t.relevant : t.all + " (" + rows.length + ")";
  $("source").textContent = t.source + " · " + doc;
  const source = all ? rows : relevant;
  if (rowsStart>=source.length) rowsStart = 0;
  const shown = page("rows",source,rowsStart,i => { rowsStart = i; evidence(); });
  setContent("rows",...shown.map(row => {
    const tr = el("tr");
    const needed = required.has(row.id), cited = given.has(row.id);
    const citations = needed ? (cited ? t.both : t.required) : (cited ? t.extra : "—");
    for (const [value,match] of [[row.id,row===byID],[row.label,row===byName],
      [row.value+" "+row.unit,false]]) {
      const td = el("td");
      td.append(el("span",match ? "match" : "",value));
      tr.append(td);
    }
    tr.append(el("td",needed!==cited ? "warn" : "",citations));
    return tr;
  }));
  const missing = [...given].filter(ref => !ids.has(ref));
  $("missing").textContent = missing.length ? t.outside + " · " + missing.join(", ") : "";
  $("legend").hidden = !byID && !byName;
}

function reset(selection=null,filterIndex=0,issue="") {
  mode = filterIndex;
  slice = selection;
  $("search").value = "";
  $("questionLang").value = "";
  $("docFilter").value = "";
  $("issueFilter").value = issue;
  filter();
}

$("list").onkeydown = event => {
  const i = positions.get(current);
  const targets = {ArrowDown:i+1,ArrowUp:i-1,Home:0,End:visible.length-1};
  if (!Object.prototype.hasOwnProperty.call(targets,event.key) || event.altKey || event.ctrlKey || event.metaKey) return;
  event.preventDefault();
  const index = targets[event.key];
  if (!visible[index]) return;
  inspect(visible[index]);
  $("list").children[index-listStart].focus();
};
$("cs").onclick = () => language("cs");
$("en").onclick = () => language("en");
$("search").oninput = filter;
$("questionLang").onchange = filter;
$("docFilter").onchange = filter;
$("suiteSelect").onchange = () => choose(suites[Number($("suiteSelect").value)]);
$("issueFilter").onchange = filter;
$("baseRun").onchange = () => { base = runs[Number($("baseRun").value)]; filter(); };
$("slice").onclick = () => { slice = null; filter(); $("search").focus(); };
$("clearFilters").onclick = () => { reset(); $("search").focus(); };
$("analyze").onclick = () => {
  const open = $("analyze").getAttribute("aria-expanded")!=="true";
  $("analysis").hidden = !open;
  $("analyze").setAttribute("aria-expanded",open);
  if (open) matrix();
};
$("reset").onclick = () => { reset(); $("detail").focus(); };
$("prev").onclick = () => inspect(visible[positions.get(current)-1]);
$("next").onclick = () => inspect(visible[positions.get(current)+1]);
$("showRows").onclick = () => { expanded = !expanded; rowsStart = 0; evidence(); };
$("showList").onclick = () => {
  const open = $("showList").getAttribute("aria-expanded")!=="true";
  $("showList").setAttribute("aria-expanded",open);
  if (open) filter();
};
$("help").onclick = () => $("guide").showModal();
$("close").onclick = () => $("guide").close();
$("print").onclick = () => window.print();
// Only the interface follows the browser. The reader always sees the original questions.
const locale=typeof navigator!=="undefined" && navigator.language;
language(!locale || /^(cs|sk)(-|$)/i.test(locale) ? "cs" : "en");
choose(suites[0]);
$("fallback").hidden = true;
$("toolbar").hidden = false;
inspect(current);
