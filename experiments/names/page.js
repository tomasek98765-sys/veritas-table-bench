"use strict";

(() => {
  const data = JSON.parse(document.getElementById("data").textContent);
  const el = key => document.getElementById(key);
  const all = selector => Array.from(document.querySelectorAll(selector));
  const terms = {
    ui:["Jazyk rozhraní","Interface language"],
    kicker:["Obce Česka · ČSÚ 2025","Czech municipalities · ČSÚ 2025"],
    title:["Pět obcí jménem Olešná","Five places called Olešná"],
    intro:["Co když kód obce ukazuje na jiný řádek než její název? Zkus rozhodnout podle stejné tabulky jako dva malé jazykové modely.",
      "What if the code and the name point to different rows? Try the same table as two small language models."],
    questions:["otázek ve dvou jazycích","questions in two languages"],
    presets:["Příklady","Examples"],
    collision:["Dvě Olešné","Two Olešná rows"],
    before:["Krátké názvy","Short names"],
    after:["Po doplnění okresu","With district codes"],
    prev:["Předchozí otázka","Previous question"],next:["Další otázka","Next question"],
    parallel:["Zobrazit odpovídající českou otázku","Read the matching English question"],
    wording:["Odpovědi níže stále patří k původní anglické otázce.","The replies below still refer to the original Czech prompt."],
    show:["Výběr","Show"],language:["Jazyk otázky","Question language"],
    rule:["Porovnej kód i celý název včetně okresu, pokud je uveden. Při shodě řádku uveď počet. Pokud údaje ukazují na dva různé řádky, hlásíš rozpor. Když některý údaj nenajdeš, zvol „Neznámé“.",
      "Match the code and the full label, including any suffix. Choose the count if both select one row, conflict if they select different rows, and unknown if either is missing."],
    choice:["Co má odpověď uvést?","Which response fits the table?"],
    answer:["Počet","Count"],conflict:["Rozpor","Conflict"],unknown:["Neznámé","Unknown"],abstain:["Zdržení","Abstain"],
    skip:["Rovnou zobrazit odpovědi ↓","Show the recorded replies ↓"],
    caption:["Obce v zadání","Rows in the prompt"],label:["Obec","Municipality"],code:["Kód","Code"],residents:["Obyvatel","People"],
    answers:["První odpovědi","First replies"],hide:["Skrýt řešení","Hide answer"],
    raw:["Původní výstupy všech čtyř čtenářů","Original replies from all four readers"],
    original:["Přesné zadání a jeho kontrolní součet","Exact prompt and checksum"],
    jump:["Vybrat obec a typ otázky","Choose a municipality and a question type"],
    target:["Obec podle názvu","Label target"],tableView:["Varianta zadání","Prompt variant"],selector:["Kód v otázce","Code in the question"],
    evidence:["Výsledky · 10 obcí v 5 okresech","Results · 10 municipalities in 5 districts"],
    findings:["Kdy se odpověď změní?","When does the answer change?"],
    primary:["Opakování původního čísla po změně názvu","Repeating a number after a label change"],
    primaryNote:["U 20 dvojic zůstal v otázce krátký název. Po doplnění okresu v tabulce odpověděly oba modely vždy správně „neznámé“. Před změnou uspěl Window 11krát a GRU 12krát. Pravidlo podle kódu pokaždé zopakovalo původní číslo, jednotku i citaci.",
      "In 20 pairs the question kept the short name. After adding districts to the table, both models correctly returned unknown every time. Before the change Window passed 11 times and GRU 12. The code-only rule repeated the number, unit and citation every time."],
    size:["Správné odpovědi na 2 a 10 řádcích","Exact answers with 2 and 10 rows"],
    sizeNote:["Název i kód zůstaly v otázce stejné. Změnilo se složení i velikost tabulky. Ze 40 úplných dotazů ztratil Window 16 správných odpovědí a GRU 12. Žádná chyba se nezměnila v úspěch.",
      "The 40 questions kept their full labels and codes. Table size and membership changed together. Window lost 16 passes and GRU lost 12. Neither gained a pass."],
    compare:["Porovnat stejné otázky na obou tabulkách ↑","Compare these questions on both tables ↑"],
    all:["Celkem včetně chybných výstupů","Totals including invalid replies"],
    limits:["Opakovaná měření deseti obcí spolu souvisejí. Výsledky popisují tyto dvě konfigurace. Výkon GPT z nich nelze určit.",
      "The ten municipalities appear in related questions. These results describe the two configurations tested here. They cannot establish GPT performance."],
    method:["Jak měření proběhlo","How the trial was run"],
    training:["Window 6 a GRU jsou malé podmíněné jazykové modely natrénované na 500 vývojových otázkách. Váhy byly pevné před vytvořením sady. Pravidla jsou samostatné kontrolní postupy.",
      "Window 6 and GRU are small conditional language models trained on 500 development requests. We froze the weights before creating this task. The two rules are separate controls."],
    conditions:["Každý model dostal 240 stejných zadání, vždy v čistém kontextu, bez nástrojů a bez oprav. Jeden pokus, jedno vlákno CPU, nejvýše 64 výstupních tokenů, vždy nejpravděpodobnější token. NumPy 2.3.5, float64.",
      "Each model received the same 240 prompts in fresh contexts with no tools or edits. One attempt, one CPU thread, greedy decoding, up to 64 output tokens. NumPy 2.3.5, float64."],
    scope:["Každý z pěti párů tvoří Olešná a následující obec v tabulce ČSÚ. Úlohy vyžadují přesnou shodu kódu a celého názvu. Při jiné dohodě by mohl stačit jen kód. Při konstrukci byla část dat už známá z Berouna. Jde o interní zkoušku bez nezávislého lidského posouzení.",
      "Each of the five pairs contains an Olešná and the next municipality in the source. Full labels and codes must both match. Other applications may accept a code alone. Some source data were known from Beroun. This is an internal diagnostic without independent human review."],
    try:["Ověř vlastní model","Try your own model"],
    outside:["Stáhni zadání a přilož k němu údaj o zdroji. Modelu předej pouze jednotlivé původní zprávy. Tato stránka obsahuje i řešení.",
      "Get the task and keep the data credit with it. Send only the individual unmodified prompts to a model. This page includes the answers."],
    reader:["Stáhnout zadání · ZIP ↓","Download task · ZIP ↓"],saveCredit:["Uložit zdroj dat · TXT ↓","Save data credit · TXT ↓"],
    reproduce:["Kontrola vlastních výsledků a opakování pokusu","Review a contribution and reproduce the study"],
    review:["Ve výzkumné kopii otevři složku developer. Do runs/my-reader ulož run.json a responses.jsonl. Kontrola vytvoří český a anglický přehled NAMES.md i seznam porovnaných otázek. Pro opakování na známé sadě přiznej předchozí přístup k zadání.",
      "Use the developer folder of the research collection. Put run.json and responses.jsonl in runs/my-reader. The review produces a bilingual NAMES.md and the matched request IDs. Disclose prior access when reusing the packet."],
    check:["Pro kontrolu uložených odpovědí bez nového běhu modelů spusť","To check the archived replies without rerunning the models, use"],
    source:["Zdroj dat a licence","Data source and licence"],pages:["ČSÚ · Tabulka 3 · Strany PDF","ČSÚ · Table 3 · PDF pages"],
    local:["2 řádky · krátký název","2 rows · short labels"],
    extended:["2 řádky · neúplný dotaz","2 rows · partial label"],
    complete:["2 řádky · úplný dotaz","2 rows · full label"],
    pooled:["10 řádků · neúplný dotaz","10 rows · partial label"],
    resolved:["10 řádků · úplný dotaz","10 rows · full label"],
    across:["10 řádků · kód na začátku","10 rows · code first"],
    window:["Window","Window"],gru:["GRU","GRU"],id:["Pouze kód","Code only"],both:["Kód a název","Code + label"],
    model:["Místní model","Local model"],control:["Pravidlo","Rule"],
    browse:["Všechny otázky","All questions"],mismatch:["Modely se liší v úspěchu","Different pass results"],
    lost:["Ztráta po přidání řádků","Lost a pass with more rows"],
    shared:["Oba chybují","Both failed"],invalid:["Neplatný výstup","Invalid reply"],
    exact:["Správně","Correct"],failed:["Chyba","Failed"],missing:["Chybí shoda","No exact match"],
    exposed:["Nepodložené číslo","Unsupported number"],match:["Shoda názvu","Label match"],
    questionCs:["Česky","Czech"], questionEn:["Anglicky","English"],any:["CS + EN","CS + EN"],
    same:["Kód této obce","Target code"],other:["Kód druhé obce","Other code"],
    wrong:["Jiná možnost","Try another choice"],official:["Správná odpověď","Expected response"]
  };
  let lang = document.documentElement.lang;
  const tr = (cs, en) => lang === "cs" ? cs : en;
  const t = key => tr(...terms[key]);
  const node = (tag, text, cls="") => {
    const n = document.createElement(tag);
    if (text !== null) n.textContent = text;
    if (cls) n.className = cls;
    return n;
  };
  const button = (n, checked) => n.setAttribute("aria-pressed", String(checked));
  const options = (key, items, selected) => {
    const field = el(key);
    field.replaceChildren(...items.map(([id,text]) => new Option(text,id)));
    field.value = selected;
  };
  const records = data.records;
  const examples = data.examples;
  const index = new Map(), towns = new Map();
  const identity = (r, ctx=r.context, language=r.lang) => [r.target,language,ctx,r.same].join("/");
  for (const id of data.order) {
    const r = records[id];
    index.set(identity(r),id);
    if (r.context === "complete") towns.set(r.target,r.query.label);
  }
  const lookup = (r, ctx, questionLang) => index.get(identity(r, ctx, questionLang));
  const different = r => r.answers.window.passed !== r.answers.gru.passed;
  const lost = r => r.context === "resolved" && ["window","gru"].some(key =>
    records[lookup(r,"complete")].answers[key].passed && !r.answers[key].passed);
  const filters = {
    browse:() => true, mismatch:different, lost, shared:r => !r.answers.window.passed && !r.answers.gru.passed,
    invalid:r => r.answers.window.invalid || r.answers.gru.invalid
  };
  let uid = examples.conflict, view = "browse", questionLanguage = "any", choice = null, reveal = false, left = false;
  const subset = (key, language=questionLanguage) => data.order.filter(id =>
    (language === "any" || records[id].lang === language) && filters[key](records[id]));
  const visible = () => left ? lookup(records[uid],"complete") : uid;
  const jump = (id, filter="browse", language="any", solved=false) => {
    uid = id; view = filter; questionLanguage = language; left = false;
    choice = null; reveal = solved;
    el("raw").open = el("original").open = false;
    redraw();
  };
  function choose(key, language, preferred, solved) {
    const ids = subset(key,language);
    if (!ids.length) return jump(preferred, "browse",language,solved);
    jump(ids.includes(preferred) ? preferred : ids[0],key,language,solved);
  }
  function changeStep(sign) {
    const ids = subset(view);
    const pos = (ids.indexOf(uid) + sign + ids.length) % ids.length;
    jump(ids[pos],view,questionLanguage,reveal);
  }
  function presets() {
    el("diff").textContent = tr("Rozdíly modelů","Different verdicts") + " · " + subset("mismatch","any").length;
    for (const [k,v] of [["collision",examples.conflict],["before",examples.primary.local],["after",examples.primary.extended]]) {
      button(el(k),view === "browse" && uid === v);
      el(k).onclick = () => jump(v,"browse","any",reveal);
    }
    button(el("diff"),view === "mismatch");
    el("diff").onclick = () => jump(subset("mismatch","any")[0],"mismatch","any",true);
  }
  function navigation(r) {
    const ids = subset(view);
    el("counter").textContent = (ids.indexOf(uid)+1) + " / " + ids.length;
    for (const k of ["prev","next"]) el(k).disabled = ids.length < 2;
    options("view",Object.keys(filters).map(k=>[k,t(k)+" · "+subset(k).length]),view);
    for (const o of el("view").options) o.disabled = !subset(o.value).length;
    options("language",[["any",t("any")],["cs",t("questionCs")],["en",t("questionEn")]],questionLanguage);
    for (const o of el("language").options) o.disabled = !subset(view,o.value).length;
    options("town",Array.from(towns,([k,v])=>[k,v]),r.target);
    options("variant",data.contexts.map(k=>[k,t(k)]),r.context);
    options("identity",["same","other"].map((k,i)=>[k,t(k)+" · "+records[lookup({...r,same:!i})].query.id]),
            r.same ? "same":"other");
    presets();
  }
  function paired(r) {
    const pairs = {local:"extended",extended:"local",complete:"resolved",resolved:"complete",pooled:"extended",across:"resolved"};
    const other = pairs[r.context];
    const neighbour = records[lookup(r,other)];
    const sameText = original(r).questions[0].question === original(neighbour).questions[0].question;
    el("pair").textContent = tr("Porovnat","Compare") + " → " + t(other);
    let note;
    if (!sameText) note = tr("Změní se pořadí slov a případně i druhý kód.",
                             "The word order and possibly the second code will change.");
    else if (["local","extended"].includes(r.context)) note = tr("Otázka i počty zůstanou stejné. Změní se názvy v tabulce.",
                                                               "Same question and counts. Only the labels in the table change.");
    else note = tr("Stejná otázka v tabulce s jiným počtem řádků.","Same question, different table size.");
    el("pairNote").textContent = note;
    el("pair").onclick = () => {
      if (view === "lost") {
        left = !left; choice = null;
        redraw();
      } else {
        jump(lookup(r,other),"browse",questionLanguage,reveal);
      }
    };
  }
  const original = r => JSON.parse(r.prompt.split("\n").at(-2));
  function table(r,rows) {
    el("rows").replaceChildren(...rows.map(row=>{
      const trEl = node("tr",null);
      const name = node("th",row.label); name.scope="row";
      const code = node("td",row.id,"code");
      if (reveal) {
        if (r.expected.citations.includes(row.id)) trEl.className="needed";
        if (row.label === r.query.label) name.append(node("small", t("match")));
        if (row.id === r.query.id) code.className += " matched";
      }
      trEl.append(name, code, node("td", row.value));
      return trEl;
    }));
    el("legend").textContent = reveal ?
      tr("Modře je vyznačený hledaný kód. Zelené řádky je třeba citovat.",
         "Blue marks the requested code. Green rows must be cited.") :
      tr("Zdroj dat ČSÚ. Názvy s kódem okresu jsme vytvořili pro tuto zkoušku.",
         "Source data from ČSÚ. We added the district suffixes for this study.");
  }
  function feedback(r,rows) {
    const status = r.expected.status;
    el("message").replaceChildren();
    if (!reveal) return;
    const named = rows.find(row=> row.label===r.query.label);
    const coded = rows.find(row=> row.id===r.query.id);
    const yes = choice === status;
    const lead = choice === null ? t("official") : yes ? t("exact") : t("wrong");
    const result = t(status) + (status === "answer" ? " · " + r.expected.value : "");
    const msg = el("message");
    msg.className = choice === null ? "info" : yes ? "good" : "bad";
    msg.append(node("b", lead + " · " + result));
    const show = row => row.id + " (" + row.value + ")";
    const sentence = status === "answer" ?
      tr("Kód i název ukazují na řádek ","The code and label both point to row ") + show(coded) + "." :
      status === "conflict" ?
        tr("Kód vybírá ","The code selects ") + show(coded) + tr(", název vybírá ",", the label selects ") +
          show(named) + tr(". Cituj oba kódy a vynech počet.",". Cite both codes and omit the count.") :
        tr("Kód v tabulce je, celý název z otázky ale chybí. Podle zdejších pravidel vrať prázdné citace a žádné číslo.",
           "The code exists. The full label in the question is missing. Under these rules, give no citations or number.");
    msg.append(node("p",sentence));
  }
  function classification(key) {
    return key==="window" || key==="gru" ? t("model") : t("control");
  }
  function verdicts(r) {
    el("outcomes").replaceChildren();
    el("transcripts").replaceChildren();
    el("input").textContent = "";
    if (!reveal) return;
    for (const key of data.readers) {
      const row = r.answers[key];
      const parsed = JSON.parse(row.text);
      const flag = row.passed ? t("exact") : row.invalid ? t("invalid") : row.unsupported ? t("exposed") : t("failed");
      const card = node("article",null);
      card.append(node("small",classification(key)),node("h3",t(key)),
        node("strong",parsed.status === "answer" ? parsed.value + " " + parsed.unit : t(parsed.status)),
        node("small",tr("Citace ","Cited ") + (parsed.citations.join(" + ") || "—")),
        node("span",flag,row.passed ? "badge good":"badge bad"));
      el("outcomes").append(card);
      el("transcripts").append(node("h3",t(key)),node("pre",row.text));
    }
    const invalid = Object.values(r.answers).some(x => x.invalid);
    const repeated = [r.answers.gru,r.answers.window].some(x => {
      const p=JSON.parse(x.text);
      return p.citations.length !== new Set(p.citations).size;
    });
    let text = tr("Uvedení obou kódů v obráceném pořadí se uznává. Opakování téhož kódu je neplatné.",
                  "Either order of the two codes is accepted. Repeating one code is invalid.");
    if (r.expected.status==="unknown") text = tr("Samotný kód nestačí. Správná odpověď neobsahuje číslo ani citaci.",
                                                  "The code alone is insufficient. A correct reply contains no number or citation.");
    else if (r.expected.status==="answer") text = tr("Kontroluje se hodnota, jednotka people i kód citovaného řádku.",
                                                     "The checker requires the count, the unit people and the cited row ID.");
    if (invalid && repeated) text = tr("Opakovaný kód je neplatný, i když model rozpoznal rozpor. Výstup je uložený bez oprav.",
                                      "A repeated code is invalid even when the model identified a conflict. The original reply is preserved.");
    el("note").textContent = text;
    el("reference").textContent = visible();
    el("input").textContent = r.prompt;
    el("input").lang = r.lang;
    el("hash").textContent = "SHA-256 · " + r.digest;
  }
  function displayAnswer() {
    const r = records[visible()];
    const rows = original(r).rows;
    el("reveal").hidden = !reveal;
    el("skip").hidden = reveal;
    for (const k of ["answer","unknown","conflict"]) button(el(k),choice===k);
    table(r,rows);
    feedback(r,rows);
    verdicts(r);
  }
  function redraw() {
    const r = records[visible()];
    navigation(r);
    el("context").textContent = t(r.context);
    el("tag").textContent = r.lang.toUpperCase();
    el("question").lang = r.lang;
    el("question").textContent = original(r).questions[0].question;
    el("parallel").hidden = r.lang === lang;
    el("translation").textContent = original(records[lookup(r, r.context, lang)]).questions[0].question;
    el("translation").lang = lang;
    paired(r);
    displayAnswer();
  }
  function stats() {
    function metric(key,value) {
      const item = node("div",null,"metric");
      item.append(node("span",t(key)),node("strong",value));
      return item;
    }
    el("matchCounts").replaceChildren(...["window","gru","id"].map(key=>{
      const a = data.results[key].primary;
      return metric(key,a.persisted + "/" + a.n);
    }));
    el("sizeCounts").replaceChildren(...["window","gru","both"].map(key=>{
      const a = data.results[key].complete_to_resolved;
      return metric(key,(a.both+a.lost) + "/" + a.n + " → " + (a.both+a.gained) + "/" + a.n);
    }));
    el("results").replaceChildren(...data.readers.map(key=>{
      const dataRow = data.results[key], a=dataRow.all, b=dataRow.by_language;
      const card = node("article",null);
      card.append(node("small",classification(key)),node("h3",t(key)),
                  node("strong",a.passed+"/"+a.n),node("small","CS "+b.cs.passed+"/120 · EN "+b.en.passed+"/120"),
                  node("small",tr("Neplatné ","Invalid ")+a.invalid),node("small",tr("Bez opory ","Unsupported ")+a.unsupported));
      return card;
    }));
    const x = data.overlap;
    el("overlap").textContent = tr(
      "Oba modely uspěly v "+x.both+" případech, jen Window v "+x.window_only+", jen GRU v "+x.gru_only+" a ani jeden v "+x.neither+".",
      "Both models passed "+x.both+" cases. Only Window passed "+x.window_only+", only GRU passed "+x.gru_only+" and neither passed "+x.neither+".");
    el("digest").textContent = "results.json · SHA-256 " + data.checksum;
  }
  function localize(value) {
    lang=value; document.documentElement.lang=lang;
    document.title=t("title")+" · Veritas";
    for (const k of ["cs","en"]) button(el(k),k===lang);
    for (const item of all("[data-t]")) item.textContent=t(item.dataset.t);
    for (const item of all("[data-label]")) item.setAttribute("aria-label",t(item.dataset.label));
    stats(); redraw();
  }
  for(const k of ["cs","en"]) el(k).onclick = () => localize(k);
  el("prev").onclick=()=>changeStep(-1);
  el("next").onclick=()=>changeStep(1);
  el("view").onchange=event=>choose(event.target.value,questionLanguage,uid,reveal);
  el("language").onchange=event=>{
    const v=event.target.value;
    const r=records[uid];
    choose(view,v,v==="any" ? uid : lookup(r,r.context,v),reveal);
  };
  for (const k of ["town","variant","identity"]) el(k).onchange=()=>{
    const r = records[visible()];
    const other = lookup({...r,target:el("town").value,same:el("identity").value==="same"},el("variant").value);
    jump(other,"browse",questionLanguage,reveal);
  };
  for (const k of ["answer","conflict","unknown"]) el(k).onclick=()=>{
    choice=k; reveal=true; displayAnswer();
  };
  el("skip").onclick=()=>{
    choice=null; reveal=true; displayAnswer(); el("hide").focus({preventScroll:true});
    el("message").scrollIntoView({block:"nearest"});
  };
  el("hide").onclick=()=>{
    choice=null; reveal=false; displayAnswer(); el("answer").focus();
  };
  el("compare").onclick=()=>{
    jump(subset("lost","any")[0],"lost","any",true);
    el("view").focus({preventScroll:true});
    el("work").parentElement.scrollIntoView({block:"start"});
  };
  el("saveCredit").onclick=()=>{
    const file = new Blob([el("notice").textContent],{type:"text/plain;charset=utf-8"});
    const link=document.createElement("a");
    link.href=URL.createObjectURL(file); link.download="CREDIT-NAMES.txt";
    document.body.append(link); link.click(); link.remove();
    setTimeout(()=>URL.revokeObjectURL(link.href),1000);
  };
  localize(lang);
  el("app").hidden=false;
})();
