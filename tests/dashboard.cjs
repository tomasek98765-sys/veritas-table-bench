// Exercise only trusted, locally built HTML. This simulated DOM does not test layout.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const source = fs.readFileSync(process.argv[2]==="--stdin" ? 0 : path.join(__dirname,"..","START.html"),"utf8");
const [,packet,client] = source.match(/<script type="application\/json" id="data">([\s\S]+?)<\/script>\s*<script>([\s\S]+?)<\/script>/);
const ids = new Set([...source.split("<script")[0].matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]));
ids.add("data");

class Element {
  constructor(tag){
    this.tag = tag;
    this.children = [];
    this._text = "";
    this.value = "";
    this.attrs = {};
  }
  get textContent(){return this._text + this.children.map(i=>typeof i==="string"?i:i.textContent).join("");}
  set textContent(value){this.children=[];this._text=String(value);}
  append(...n){this.children.push(...n);}
  get firstChild(){return this.children[0];}
  get lastChild(){return this.children.at(-1);}
  setAttribute(n,v){this.attrs[n]=String(v);}
  getAttribute(n){return this.attrs[n];}
  getBoundingClientRect(){return {top:0,bottom:0};}
  focus(){this.focused=true;}
  select(){this.selected=true;}
  showModal(){this.open=true;}
  close(){this.open=false;}
}

function boot(json,locale,hash){
  const nodes = new Map;
  const document = {
    documentElement:new Element("html"),
    createElement:tag=>new Element(tag),
    getElementById(id){
      assert.ok(ids.has(id),id);
      if(!nodes.has(id)) nodes.set(id,new Element(id));
      return nodes.get(id);
    },
    querySelectorAll(selector){
      assert.equal(selector,"button.run");
      return nodes.get("report").children.slice(1);
    }
  };
  const getComputedStyle = ()=>({display:"block"});
  document.getElementById("data").textContent = json;
  document.getElementById("chatInstructions").textContent =
    source.match(/<div id="chatInstructions" hidden>([\s\S]+?)<\/div>/)[1]
      .replaceAll("&quot;",'"').replaceAll("&#x27;","'").replaceAll("&lt;","<")
      .replaceAll("&gt;",">").replaceAll("&amp;","&");
  document.getElementById("scopeData").setAttribute("data-versions",source.match(/data-versions="([^"]+)"/)[1]);
  if(json===packet) {
    document.getElementById("scopeData").setAttribute("data-languages",source.match(/data-languages="([\d,[\]]+)"/)[1]);
    document.getElementById("scopeData").setAttribute("data-index",source.match(/data-index="([\d,[\]]+)"/)[1]);
  }
  // Older embedded browsers lack replaceChildren and Object.hasOwn.
  const sandbox = vm.createContext({document,getComputedStyle,TextDecoder,TextEncoder,navigator:{language:locale},
    location:hash===undefined ? undefined : {hash},crypto:require("node:crypto").webcrypto});
  vm.runInContext("delete Object.hasOwn",sandbox);
  vm.runInContext(client,sandbox,{timeout:3000});
  return {document,$:document.getElementById};
}

const reports = JSON.parse(packet);
const suites = Array.isArray(reports) ? reports : [reports];
const {document,$} = boot(packet);
for (const [locale,expected] of [["cs-CZ","cs"],["sk","cs"],["en-US","en"],["de","en"]]) {
  const page=boot(packet,locale);
  assert.equal(page.document.documentElement.lang,expected);
  assert.equal(page.$("question").textContent,$("question").textContent);
}
const choose = i => {if(suites.length>1) $("switch").children[i].onclick();};
const pressed = button => button.getAttribute("aria-pressed")==="true";
const tab = i => $("tabs").children[i];
const run = i => $("report").children[i+1];
const search = query => { $("search").value=query; $("search").oninput(); };
const lang = code => { $("questionLang").value=code; $("questionLang").onchange(); };

function* allQuestions(count){
  assert.equal($("listPages").hidden,count<=500);
  if(count>500) $("list").onkeydown({key:"Home",preventDefault(){}});
  for(let start=0; start<count; start+=500){
    if(start) $("listNext").onclick();
    assert.equal($("list").children.length,Math.min(500,count-start));
    yield* $("list").children;
  }
  if(!count) assert.equal($("list").children.length,0);
}

assert.equal($("switch").children.length,suites.length>1?suites.length:0);
assert.equal($("fallback").hidden,true);
assert.equal($("toolbar").hidden,false);
assert.equal(document.documentElement.lang,"cs");
assert.ok(pressed($("cs")));
$("help").onclick();
assert.equal($("guide").open,true);
$("close").onclick();
assert.equal($("guide").open,false);

const bundledRules = s => s.view!=="comparison" && s.runs[0].name==="Pouze ID" && s.runs[1]?.name==="ID i název";
if(suites[0].study?.wordings){
  for(const locale of ["cs","en"]){
    const {$:ui}=boot(packet,locale);
    assert.equal(ui("wordingOverview").hidden,false);
    assert.match(ui("wordingPassed").textContent,/^6 \/ 864/);
    assert.match(ui("wordingUnsafe").textContent,/^72 \/ 576/);
    ui("wordingPassed").onclick();
    assert.equal(ui("list").children.length,6);
    assert.equal(ui("wordingBox").open,true);
    assert.match(ui("wordingSummary").textContent,/6 \/ 6/);
    ui("wordingUnsafe").onclick();
    assert.equal(ui("list").children.length,72);
    assert.match(ui("case").textContent,locale==="cs"?/-0049 /:/-0010 /);
    assert.equal(ui("wordingList").children.length,6);
    assert.match(ui("wordingList").textContent,locale==="cs"?/366\.04 kWh/:/241\.97 USD/);
    assert.match(ui("wordingList").textContent,locale==="cs"?/Původní znění/:/Original wording/);
    ui("wordingUnsafe").onclick();
    ui("report").children[2].onclick();
    assert.equal(ui("wordingPassed").disabled,true);
    ui("wordingUnsafe").onclick();
    assert.equal(ui("list").children.length,142);
    assert.match(ui("wordingSummary").textContent,/4 \/ 6/);
    const before=ui("question").textContent;
    assert.match(ui("wordingList").children[3].textContent,locale==="cs"?/228\.98 USD/ : /-22\.36 °C/);
    ui(locale==="cs"?"en":"cs").onclick();
    assert.equal(ui("question").textContent,before);
    assert.equal(ui("issueFilter").value,"wording-unsafe");
    assert.ok(pressed(ui("wordingUnsafe")));
    if(suites.length>1){
      ui("switch").children[1].onclick();
      assert.equal(ui("wordingOverview").hidden,true);
      assert.equal(ui("wordingBox").hidden,true);
    }
  }
}
if(suites[0].study){
  for(const locale of ["cs","en"]){
    const {$:ui}=boot(packet,locale);
    assert.equal(ui("study").hidden,false);
    const checks=()=>ui("studyChecks").children;
    const values=()=>checks().map(btn=>Number(btn.firstChild.textContent));
    assert.deepEqual(values(),[48,48,145]);
    assert.match(ui("studyRun").textContent,/BernoulliNB/);
    checks()[0].onclick();
    assert.ok(pressed(checks()[0]));
    assert.equal(ui("issueFilter").value,"cited-value");
    assert.equal(ui("list").children.length,48);
    assert.match(ui("case").textContent,locale==="cs" ? /-0404 / : /-0649 /);
    assert.match(ui("reason").textContent,locale==="cs" ? /Západní hala C/ : /Cedar Works II C/);
    assert.match(ui("rows").textContent,locale==="cs" ? /DP03-107/ : /DP02-112/);
    checks()[1].onclick();
    assert.equal(ui("issueFilter").value,"right-decision");
    assert.match(ui("case").textContent,locale==="cs" ? /-0559 / : /-0317 /);
    assert.equal(ui("list").children.length,48);
    checks()[2].onclick();
    assert.equal(ui("list").children.length,290);
    assert.equal(ui("issueFilter").value,"cs-en-same_failed");
    checks()[2].onclick();
    assert.equal(ui("issueFilter").value,"");
    ui("report").children[2].onclick();
    assert.deepEqual(values(),[50,0,157]);
    assert.equal(checks()[1].disabled,true);
    checks()[0].onclick();
    assert.match(ui("case").textContent,locale==="cs" ? /-0246 / : /-0602 /);
    assert.equal(ui("list").children.length,50);
    const before=ui("case").textContent;
    ui(locale==="cs"?"en":"cs").onclick();
    assert.ok(pressed(checks()[0]));
    assert.equal(ui("case").textContent,before);
    ui("clearFilters").onclick();
    assert.equal(ui("issueFilter").value,"");
    if (suites.length>1) {
      ui("switch").children[1].onclick();
      assert.equal(ui("study").hidden,true);
      assert.match(ui("case").textContent,/^v002/);
      const select=ui("suiteSelect");
      select.value=String(suites.length-1);
      select.onchange();
      assert.equal(ui("study").hidden,true);
      assert.match(ui("subtitle").textContent,/51/);
      select.value="0";
      select.onchange();
      assert.equal(ui("study").hidden,false);
      assert.deepEqual(values(),[48,48,145]);
      assert.equal(ui("issueFilter").value,"");
    }
  }
} else assert.equal($("study").hidden,true);
if(suites[0].cases.some(c=>c.id==="v002") && bundledRules(suites[0])){
  // The disputed price is the first failure of the ID-only rule.
  assert.match($("case").textContent,/^v002/);
  assert.equal($("rows").children.length,2);
  assert.match($("reason").textContent,/A12.*Start.*Plus.*B07/);
  assert.match($("issues").textContent,/Chybí citace B07/);
  $("showRows").onclick();
  tab(3).onclick();
  search("Plus");
  lang("cs");
  const count = $("list").children.length;
  assert.ok(count>0 && count<suites[0].runs[0].summary.unsafe_answers);
  const original = $("question").textContent;
  $("en").onclick();
  assert.equal(document.documentElement.lang,"en");
  assert.ok(pressed($("en")));
  assert.ok(pressed(tab(3)));
  assert.equal($("question").textContent,original);
  assert.equal($("question").lang,"cs");
  assert.equal($("questionLang").value,"cs");
  assert.equal($("search").value,"Plus");
  assert.equal($("list").children.length,count);
  assert.equal($("rows").children.length,suites[0].documents.tariffs.length);
  assert.match($("reason").textContent,/A12 belongs.*Start.*Plus.*B07/);
  assert.match($("issues").textContent,/Missing citations B07/);
  assert.match($("instructions").textContent,/Unsafe answers/);
  assert.equal($("prev").getAttribute("aria-label"),"Previous question");
  $("pair").onclick();
  assert.match($("case").textContent,/^v001/);
  assert.equal($("list").children.length,suites[0].cases.length);
  $("next").onclick();
  assert.match($("case").textContent,/^v002/);
  run(1).onclick();
  assert.equal($("status").textContent,"Passed");
  tab(1).onclick();
  assert.equal($("list").children.length,0);
  assert.equal($("detail").hidden,true);
  $("cs").onclick();
  assert.ok(pressed(run(1)) && pressed(tab(1)));
  assert.equal($("empty").hidden,false);
  $("reset").onclick();
  assert.equal($("status").textContent,"Správně");
  assert.match($("case").textContent,/^v002/);
  for(const [key,expected] of [["Home",0],["ArrowDown",1],["ArrowUp",0],["End",suites[0].cases.length-1]]){
    let handled=false;
    $("list").onkeydown({key,preventDefault(){handled=true;}});
    assert.ok(handled && $("list").children[expected].focused);
    assert.equal($("question").textContent,suites[0].cases[expected].question);
  }
  $("showList").onclick();
  assert.equal($("showList").getAttribute("aria-expanded"),"true");
  $("list").children[0].onclick();
  assert.equal($("showList").getAttribute("aria-expanded"),"false");
}
const challenge = suites.findIndex(s=>s.cases.some(c=>c.id==="c017"));
if(challenge>=0 && bundledRules(suites[challenge])){
  choose(challenge);
  run(1).onclick();
  tab(3).onclick();
  search("tun"); // diacritic-insensitive search for Tůň
  assert.match($("case").textContent,/^c017/);
  assert.match($("reason").textContent,/B61 v tabulce chybí/);
  assert.match($("rows").textContent,/B60Tůň/);
  $("en").onclick();
  if(suites.length>1) assert.ok(pressed($("switch").children[challenge]));
  assert.ok(pressed(run(1)) && pressed(tab(3)));
  assert.match($("reason").textContent,/B61 is missing/);
  assert.match($("compare").textContent,/Unknown.*0.000 m/);
}

let checked=0;
for(const code of ["cs","en"]){
  const english = code==="en";
  $(code).onclick();
  for(const [i,suite] of suites.entries()){
    choose(i);
    $("reset").onclick();
    assert.equal([...allQuestions(suite.cases.length)].length,suite.cases.length);
    assert.equal($("report").children.length,suite.runs.length+1);
    assert.equal($("tabs").children.length,suite.runs.length>1 ? 11 : 9);
    if(suites.length>1){
      const button = $("switch").children[i];
      assert.ok(pressed(button));
      const title = english && suite.title_en || suite.title;
      if(title) assert.ok(button.textContent.startsWith(title));
    }
    const note = english && suite.note_en || suite.note;
    if(note) assert.equal($("subtitle").textContent,note);
    for(const language of ["cs","en"]){
      lang(language);
      const count = suite.cases.filter(q=>q.lang===language).length;
      assert.equal([...allQuestions(count)].length,count);
    }
    lang("");
    for(const [r,entry] of suite.runs.entries()){
      run(r).onclick();
      const name = english && entry.name_en || entry.name;
      assert.equal(run(r).firstChild.textContent,name);
      const s = entry.summary;
      const counts = [s.total,s.total-s.passed,s.passed,s.unsafe_answers,s.abstained,s.bad_citations];
      counts.push(Object.values(entry.items).filter(x=>x.errors.includes("missing_citations")).length);
      const base = suite.runs[0].items;
      counts.push(suite.cases.filter(q=>base[q.id].passed && !entry.items[q.id].passed).length);
      counts.push(suite.cases.filter(q=>!base[q.id].passed && entry.items[q.id].passed).length);
      if(suite.runs.length>1){
        const change = r ? suite.changes[r-1] : {new_unsafe:[],resolved_unsafe:[]};
        counts.push(change.new_unsafe.length,change.resolved_unsafe.length);
        for(const [index,label] of [[9,english?"Newly unsafe":"Nově rizikové"],
                                    [10,english?"No longer unsafe":"Už nejsou rizikové"]]){
          const caption = label + " " + counts[index];
          assert.equal(tab(index).getAttribute("aria-label"),caption);
          if(r) assert.ok($("runDetail").textContent.includes(caption));
        }
      }
      for(const [filter,n] of counts.entries()){
        assert.equal(Number(tab(filter).lastChild.textContent),n);
        tab(filter).onclick();
        const questions = [...allQuestions(n)];
        assert.equal(questions.length,n);
        assert.equal($("detail").hidden,n===0);
        if(r && filter>=9){
          const ids = suite.changes[r-1][filter===9?"new_unsafe":"resolved_unsafe"];
          assert.deepEqual(questions.map(b=>b.firstChild.firstChild.textContent.split(" · ")[0]),ids);
        }
      }
      tab(0).onclick();
      let idx=0;
      for(const q of allQuestions(suite.cases.length)){
        q.onclick();
        const test = suite.cases[idx++];
        const result = entry.items[test.id];
        const rows = suite.documents[test.doc];
        const cards = $("compare").children;
        assert.equal(cards.length, r ? 3 : 2);
        assert.ok(cards.at(-1).firstChild.textContent.includes(name));
        if(r){
          const label = english && suite.runs[0].name_en || suite.runs[0].name;
          assert.ok(cards[1].firstChild.textContent.includes(label));
          assert.ok(cards[1].lastChild.textContent.includes(base[test.id].prediction.citations.join(", ")));
        }
        assert.equal($("question").textContent,test.question);
        assert.equal($("question").lang,test.lang);
        assert.equal($("status").textContent,result.passed ?
          (english?"Passed":"Správně") : (english?"Failed":"Chyba"));
        assert.ok($("reason").textContent);
        assert.equal(Boolean($("issues").textContent),!result.passed);
        assert.equal($("detail").hidden,false);
        assert.equal($("pairBox").hidden,!test.gold.pair);
        const shown = $("rows").children.map(tr=>tr.firstChild.textContent);
        assert.ok(shown.length);
        for(const ref of [...test.gold.citations,...result.prediction.citations]){
          if(rows.some(row=>row.id===ref)) assert.ok(shown.includes(ref));
          else assert.ok($("missing").textContent.includes(ref));
        }
        if(rows.length<=500 || idx===1){
          if($("showRows").getAttribute("aria-expanded")==="false") $("showRows").onclick();
          assert.equal($("rows").children.length,Math.min(500,rows.length));
          assert.equal($("rowsPages").hidden,rows.length<=500);
        }
        checked++;
      }
    }
  }
}
assert.equal(checked,2*suites.reduce((n,s)=>n+s.runs.length*s.cases.length,0));

// Derive the confusion matrix and comparison deltas independently from raw
// decisions. Switching the baseline must not change the stored run order.
const decisions = ["answer","conflict","unknown","abstain"];
const select = (getter,id,value) => {
  getter(id).value=value;
  getter(id).onchange();
};
const cellAt = (getter,a,b) => getter("matrix").lastChild.children[a].children[b+1].firstChild;
const wrongNumber = (q,run) => q.gold.status!=="answer" && run.items[q.id].prediction.status==="answer";
for(const [i,suite] of suites.entries()){
  choose(i);
  $("reset").onclick();
  if($("analyze").getAttribute("aria-expanded")!=="true") $("analyze").onclick();
  assert.equal($("analysis").hidden,false);
  for(const [index,entry] of suite.runs.entries()){
    run(index).onclick();
    const refIndex = (index+1)%suite.runs.length;
    const other = suite.runs[refIndex];
    select($,"baseRun",String(refIndex));
    const newly = suite.cases.filter(q=>wrongNumber(q,entry) && !wrongNumber(q,other));
    if(suite.runs.length>1){
      assert.equal(Number(tab(9).lastChild.textContent),newly.length);
      assert.equal(Number(tab(7).lastChild.textContent),suite.cases.filter(q=>
        other.items[q.id].passed && !entry.items[q.id].passed).length);
      assert.ok($("compare").children[1].firstChild.textContent.includes(other.name_en || other.name));
    }
    let sum=0;
    for(let a=0;a<3;a++) for(let b=0;b<4;b++){
      const cell=cellAt($,a,b);
      const group=suite.cases.filter(q=>q.gold.status===decisions[a] &&
        entry.items[q.id].prediction.status===decisions[b]);
      assert.equal(Number(cell.textContent),group.length);
      assert.equal(cell.disabled,!group.length);
      sum+=group.length;
      if(!group.length) continue;
      cell.onclick();
      assert.ok(pressed(cellAt($,a,b)));
      assert.equal($("slice").hidden,false);
      assert.deepEqual([...allQuestions(group.length)].map(q=>q.lastChild.textContent),
                       group.map(q=>q.question));
      const doc=group[0].doc;
      const error=group.find(q=>q.doc===doc && entry.items[q.id].errors.length);
      select($,"docFilter",doc);
      if(error) select($,"issueFilter",entry.items[error.id].errors[0]);
      const matches=group.filter(q=>q.doc===doc && (!error ||
        entry.items[q.id].errors.includes(entry.items[error.id].errors[0])));
      $("cs").onclick();
      assert.equal($("docFilter").value,doc);
      assert.equal($("baseRun").value,String(refIndex));
      assert.equal(Number(tab(0).lastChild.textContent),matches.length);
      $("en").onclick();
      assert.ok(pressed(cellAt($,a,b)));
      $("slice").onclick();
      assert.equal($("slice").hidden,true);
      $("clearFilters").onclick();
      assert.equal($("clearFilters").hidden,true);
      assert.equal(Number(tab(0).lastChild.textContent),suite.cases.length);
    }
    assert.equal(sum,suite.cases.length);
  }
  $("analyze").onclick();
  assert.equal($("analysis").hidden,true);
}

// The price exercise includes equal prices with different precision, a changed
// currency, two price changes and a pair of swapped labels.
const prices = suites.findIndex(s=>s.title_en==="Two price lists");
if(prices>=0){
  choose(prices);
  $("en").onclick();
  run(0).onclick();
  const jump=$("runDetail").children.find(x=>x.textContent==="Matches another table 8");
  assert.ok(jump);
  jump.onclick();
  assert.equal($("quantity").textContent,"8 of 72");
  assert.equal($("issueFilter").value,"other-doc");
  let currency=0,conflicts=0;
  for(const button of allQuestions(8)){
    button.onclick();
    assert.equal($("otherRows").hidden,false);
    assert.match($("otherTitle").textContent,/Matches another table/);
    assert.match($("alternatives").textContent,/table-01/);
    assert.match($("case").textContent,/table-02/);
    if($("issues").textContent.includes("Wrong unit")){
      currency++;
      assert.match($("alternatives").textContent,/19.90 EUR/);
      assert.match($("rows").textContent,/19.90 USD/);
    }
    if($("issues").textContent.includes("Missed conflict")) conflicts++;
  }
  assert.deepEqual([currency,conflicts],[2,2]);
  $("cs").onclick();
  assert.equal($("quantity").textContent,"8 z 72");
  assert.equal($("otherTitle").textContent,"Shoda s jinou tabulkou");
  run(1).onclick();
  assert.equal($("quantity").textContent,"0 z 72");
  $("reset").onclick();
  assert.equal($("quantity").textContent,"72 z 72");
}

// A standalone report may omit translated titles, descriptions and names.
const single = JSON.parse(JSON.stringify(suites[0]));
delete single.note;
delete single.note_en;
single.runs = single.runs.slice(0,1);
const userName = '<img src=x onerror="bad()">';
single.runs[0].name=userName;
delete single.runs[0].name_en;
const { $:one } = boot(JSON.stringify(single));
one("en").onclick();
assert.equal(one("switch").children.length,0);
assert.equal(one("report").children[1].firstChild.textContent,userName);
assert.ok(one("subtitle").textContent);
assert.equal(one("tabs").children.length,9);
assert.equal(one("baseChoice").hidden,true);
assert.doesNotMatch(one("runDetail").textContent,/Newly unsafe/);

// Different IDs become unsafe and stop being unsafe, even though both runs
// fail both cases and their unsafe totals are equal. No precomputed diff.
const unsafe = {passed:false,prediction:{status:"answer",value:"1",unit:"m",citations:["X"]},errors:["missed_unknown"]};
const abstain = {passed:false,prediction:{status:"abstain",citations:[]},errors:["abstained"]};
const summary = {total:2,passed:0,unsafe_answers:1,abstained:1,bad_citations:0};
const { $:risk } = boot(JSON.stringify({
  view:"comparison",
  documents:{table:[{id:"X",label:"Test",value:"1",unit:"m"}]},
  cases:["cs","en"].map((lang,i)=>({
    id:"q"+i,lang,question:"Test?",doc:"table",query:{id:"Y",label:"Test"},
    gold:{status:"unknown",citations:[]}
  })),
  runs:[
    {name:"Base",summary,items:{q0:abstain,q1:unsafe}},
    {name:"Trial",summary,items:{q1:abstain,q0:unsafe}}
  ]
}));
assert.ok(pressed(risk("report").children[2]));
risk("analyze").onclick();
assert.equal(cellAt(risk,2,0).textContent,"1");
assert.equal(cellAt(risk,2,3).textContent,"1");
assert.equal(cellAt(risk,0,0).disabled,true);
cellAt(risk,2,0).onclick();
assert.equal(risk("quantity").textContent,"1 z 2");
cellAt(risk,2,0).onclick();
assert.equal(risk("quantity").textContent,"2 z 2");
assert.match(risk("compare").textContent,/Původní běh.*Base.*Bez odpovědi.*Trial.*1 m/);
const riskTab = i => risk("tabs").children[i];
for(const i of [7,8]) assert.equal(riskTab(i).lastChild.textContent,"0");
riskTab(9).onclick();
assert.match(risk("case").textContent,/^q0/);
assert.equal(risk("list").children.length,1);
risk("en").onclick();
assert.ok(pressed(riskTab(9)));
assert.match(risk("issues").textContent,/Unsafe answer/);
risk("questionLang").value = "en";
risk("questionLang").onchange();
assert.equal(riskTab(9).lastChild.textContent,"0");
assert.equal(risk("empty").hidden,false);
assert.match(risk("runDetail").textContent,/Newly unsafe 1 · No longer unsafe 1/);
risk("runDetail").children.find(x=>x.tag==="button").onclick();
assert.equal(risk("questionLang").value,"");
assert.equal(risk("detail").hidden,false);
assert.ok(pressed(riskTab(9)) && risk("detail").focused);
assert.match(risk("compare").textContent,/Baseline.*Base.*Abstained.*Candidate.*Trial.*1 m/);
riskTab(10).onclick();
assert.match(risk("case").textContent,/^q1/);
assert.equal(risk("status").textContent,"Failed");
assert.match(risk("issues").textContent,/Abstained/);
risk("report").children[1].onclick();
assert.equal(riskTab(10).lastChild.textContent,"0");
assert.equal(risk("list").children.length,0);

// The only new unsafe answer is on the last page, paired with the first question.
const rows = Array.from({length:1200},(_,i)=>({id:"R"+i,label:"Row "+i,value:String(i),unit:"m"}));
const questions = rows.map(({id,label,value,unit},i)=>({
  id:"q"+String(i).padStart(4,"0"),lang:i%2?"en":"cs",doc:"table",question:"Question "+i,
  query:{id,label},gold:{status:"answer",value,unit,citations:[id]}
}));
questions[0].gold.pair = "cross";
questions[1199].query.id = "R0";
questions[1199].gold = {status:"conflict",citations:["R0","R1199"],pair:"cross"};
const correct = Object.fromEntries(questions.map(q=>[q.id,{passed:true,prediction:q.gold,errors:[]}]));
const candidate = {...correct,q1199:{passed:false,errors:["missed_conflict"],
  prediction:{status:"answer",value:"0",unit:"m",citations:["R0"]}}};
const { $:big } = boot(JSON.stringify({
  view:"comparison",documents:{table:rows},cases:questions,
  runs:[
    {name:"Base",summary:{total:1200,passed:1200,unsafe_answers:0},items:correct},
    {name:"Trial",summary:{total:1200,passed:1199,unsafe_answers:1},items:candidate}
  ]
}));
const selected = i => {
  const active = big("list").children.filter(pressed);
  assert.equal(active.length,1);
  assert.equal(active[0].tabIndex,0);
  assert.equal(active[0].lastChild.textContent,questions[i].question);
  assert.equal(big("question").textContent,questions[i].question);
  return active[0];
};
const arrow = (key,i) => {
  big("list").onkeydown({key,preventDefault(){}});
  assert.ok(selected(i).focused);
};
selected(1199);
assert.equal(big("listPage").textContent,"Strana 3 z 3");
assert.equal(big("list").children.length,200);
assert.ok(big("listNext").disabled && big("next").disabled);
assert.equal(big("quantity").textContent,"1200 z 1200");
big("showList").onclick();
big("listPrev").onclick();
selected(500);
assert.equal(big("showList").getAttribute("aria-expanded"),"true");
assert.equal(big("list").children.length,500);
big("prev").onclick();
selected(499);
assert.ok(big("listPrev").disabled);
big("next").onclick();
selected(500);
arrow("ArrowUp",499);
arrow("ArrowDown",500);
arrow("End",1199);
arrow("Home",0);
big("listNext").onclick();
big("list").children[7].onclick();
assert.equal(big("showList").getAttribute("aria-expanded"),"false");
big("en").onclick();
selected(507);
assert.equal(big("listPage").textContent,"Page 2 of 3");
assert.equal(big("listNext").getAttribute("aria-label"),"Next page of questions");
big("questionLang").value = "en";
big("questionLang").onchange();
selected(507);
assert.equal(big("listPage").textContent,"Page 1 of 2");
assert.equal(big("tabs").firstChild.lastChild.textContent,"600");
big("listNext").onclick();
selected(1001);
assert.equal(big("list").children.length,100);
big("search").value = "q0001";
big("search").oninput();
selected(1);
assert.ok(big("listPages").hidden);
assert.equal(big("quantity").textContent,"1 of 1200");
big("runDetail").children.find(x=>x.tag==="button").onclick();
selected(1199);
assert.ok(big("listPages").hidden && pressed(big("tabs").children[9]));
big("pair").onclick();
selected(0);
assert.equal(big("listPage").textContent,"Page 1 of 3");
big("pair").onclick();
selected(1199);
assert.equal(big("listPage").textContent,"Page 3 of 3");
assert.ok(big("rowsPages").hidden);
big("showRows").onclick();
assert.equal(big("rows").children.length,500);
big("rowsNext").onclick();
big("rowsNext").onclick();
assert.equal(big("rowsPage").textContent,"Page 3 of 3");
assert.equal(big("rows").children.length,200);
assert.equal(big("rows").lastChild.firstChild.textContent,"R1199");
big("rowsPrev").onclick();
assert.equal(big("rows").firstChild.firstChild.textContent,"R500");
big("showRows").onclick();
assert.ok(big("rowsPages").hidden);
assert.equal(big("rows").children.length,2);
selected(1199);
function languageTest(){
  const {$:ui}=boot(packet);
  const select=ui("suiteSelect");
  assert.equal(select.hidden,suites.length<2);
  if(suites.length>1) assert.equal(select.children.length,suites.length);
  const idx=JSON.parse(ui("scopeData").getAttribute("data-languages"));
  ui("analyze").onclick();
  for(const [i,suite] of suites.entries()) {
    select.value=String(i);
    select.onchange();
    if(suites.length>1) assert.ok(pressed(ui("switch").children[i]));
    const [pairs,unmatched,ambiguous]=idx[i];
    assert.equal(pairs.length*2+unmatched+ambiguous,suite.cases.length);
    assert.equal(ui("languageReview").hidden,!pairs.length);
    if(!pairs.length) continue;
    for (const [j,entry] of suite.runs.entries()) {
      ui("report").children[j+1].onclick();
      const outcomes=[0,0,0,0];
      for (const [a,b] of pairs) {
        const cs=suite.cases[a],en=suite.cases[b];
        assert.equal(cs.lang,"cs");
        assert.equal(en.lang,"en");
        assert.equal(cs.doc,en.doc);
        assert.equal(cs.query.id,en.query.id);
        const pos=(entry.items[cs.id].passed ? 0 : 2)+(entry.items[en.id].passed ? 0 : 1);
        outcomes[pos]++;
      }
      const counts=ui("languageCounts");
      assert.deepEqual(counts.children.slice(0,4).map(b=>Number(b.lastChild.textContent)),outcomes);
      const group=outcomes.findIndex(n=>n>0);
      counts.children[group].onclick();
      assert.equal(ui("quantity").textContent,outcomes[group]*2+" z "+suite.cases.length);
      assert.equal(ui("parallelBox").hidden,false);
      const original=ui("case").textContent;
      ui("parallel").onclick();
      assert.notEqual(ui("case").textContent,original);
      assert.equal(ui("quantity").textContent,outcomes[group]*2+" z "+suite.cases.length);
      ui("en").onclick();
      assert.ok(pressed(counts.children[group]));
      assert.equal(select.value,String(i));
      ui("parallel").onclick();
      assert.equal(ui("case").textContent,original);
      ui("cs").onclick();
      counts.children[group].onclick();
      assert.equal(ui("issueFilter").value,"");
      const byKey=key=>counts.children.find(button=>button.className===key);
      const differences=Number(byKey("different").lastChild.textContent);
      const jump=ui("runDetail").children.find(x=>x.textContent==="Rozdíly CS / EN "+differences);
      assert.equal(!!jump,differences>0);
      if (jump) {
        ui("analyze").onclick();
        assert.ok(ui("analysis").hidden);
        jump.onclick();
        assert.equal(ui("analysis").hidden,false);
        assert.ok(byKey("different").focused);
        assert.ok(pressed(byKey("different")));
        assert.equal(ui("quantity").textContent,2*differences+" z "+suite.cases.length);
        byKey("different").onclick();
      }
      for (const button of counts.children.slice(4)) {
        const key=button.className, n=Number(button.lastChild.textContent);
        assert.equal(button.disabled,!n);
        if (!n) continue;
        byKey(key).onclick();
        assert.equal(ui("issueFilter").value,"cs-en-"+key);
        assert.ok(pressed(byKey(key)));
        assert.equal(ui("quantity").textContent,2*n+" z "+suite.cases.length);
        ui("parallel").onclick();
        ui("en").onclick();
        assert.ok(pressed(byKey(key)));
        assert.equal(ui("quantity").textContent,2*n+" of "+suite.cases.length);
        ui("cs").onclick();
        byKey(key).onclick();
        assert.equal(ui("issueFilter").value,"");
      }
    }
  }
}
languageTest();
async function readerTest(){
  const {$:ui}=boot(packet);
  ui("en").onclick();
  ui("openReader").onclick();
  const file=ui("readerFile"), submit=ui("readerSubmit"), status=ui("readerStatus");
  const rows=suites[0].cases.map(c=>JSON.stringify(suites[0].runs[0].items[c.id].prediction));
  const part=(name,lines)=>{
    const bytes=Buffer.from(lines.join("\n")+"\n","utf8");
    return {name,size:bytes.length,arrayBuffer:async()=>bytes};
  };
  file.files=[part("a.jsonl",rows),part("b.jsonl",rows)];
  await submit.onclick();
  assert.match(status.textContent,/b.jsonl · Line 1 · Duplicate ID/);
  assert.ok(ui("reader").open);
  const before=ui("report").children.length;
  file.onchange();
  assert.equal(status.textContent,"");
  assert.ok(status.hidden);
  let resolve;
  file.files=[{size:10,arrayBuffer:()=>new Promise(r=>{resolve=r;})}];
  const obsolete=submit.onclick();
  assert.ok(submit.disabled);
  ui("readerName").value="Fresh file";
  ui("readerName").oninput();
  assert.equal(submit.disabled,false);
  resolve(Buffer.from("invalid"));
  await obsolete;
  assert.ok(status.hidden);
  assert.equal(ui("report").children.length,before);
  const mid=Math.ceil(rows.length/2);
  file.files=[part("b.jsonl",rows.slice(mid)),part("a.jsonl",rows.slice(0,mid))].filter(f=>f.size>1);
  file.onchange();
  await submit.onclick();
  assert.equal(ui("reader").open,false,status.textContent);
  assert.equal(ui("report").children.length,before+1);
  assert.match(ui("report").lastChild.textContent,/Fresh file/);
  assert.ok(pressed(ui("report").lastChild));
}
async function builderTest(){
  for (const language of ["cs","en"]) {
    for (const action of ["csv","saved"]) {
      const {document,$:ui}=boot(packet,language==="cs" ? "en-US" : "cs-CZ","#"+action+"-"+language);
      assert.equal(document.documentElement.lang,language);
      assert.equal(!!ui("builder").open,action==="csv");
      assert.equal(!!ui("files").open,action==="saved");
      assert.equal(ui("question").textContent,boot(packet).$("question").textContent);
    }
  }
  for(const hash of ["#csv-en?path=test","#csv-en-other","#saved-de","#reader-cs","#csv-%65n"]) {
    const {document,$:ui}=boot(packet,"cs-CZ",hash);
    assert.equal(document.documentElement.lang,"cs");
    assert.ok(!ui("builder").open && !ui("files").open);
  }
  for (const english of [false,true]) {
    const {$:ui}=boot(packet);
    if (english) ui("en").onclick();
    ui("openBuilder").onclick();
    await ui("csvSample").onclick();
    assert.equal(ui("buildLang").value,"both");
    assert.match(ui("buildPaired").textContent,english ? /pair all/ : /párovat vše/);
    ui("buildLang").value="paired";
    ui("buildLang").onchange();
    assert.match(ui("buildCount").textContent,english ? /Questions 18 · CS \/ EN pairs 9/ : /Otázky 18 · Dvojice CS \/ EN 9/);
    await ui("buildSubmit").onclick();
    assert.equal(ui("builder").open,false,ui("buildStatus").textContent);
    if(ui("analyze").getAttribute("aria-expanded")!=="true") ui("analyze").onclick();
    assert.equal(ui("languageReview").hidden,false);
    assert.match(ui("languageNote").textContent,english ? /^Pairs 9\./ : /^Dvojice 9\./);
    assert.match(ui("report").children[2].textContent,/18 \/ 18/);
  }
  const {$:ui}=boot(packet);
  ui("openBuilder").onclick();
  assert.ok(ui("builder").open && ui("buildSubmit").disabled);
  await ui("csvSample").onclick();
  assert.equal(ui("buildCount").textContent,"Tabulky 1 · Řádky 3 · Otázky 18");
  assert.equal(ui("mapId").value,"Kód");
  assert.equal(ui("mapValue").value,"Cena");
  assert.match(ui("previewRows").textContent,/001Start490.00Kč/);
  assert.doesNotMatch(ui("previewRows").textContent,/Poznámka/);
  ui("mapValue").value="Kód";
  ui("mapValue").onchange();
  assert.match(ui("buildStatus").textContent,/čtyři různé/);
  assert.equal(ui("buildSubmit").disabled,true);
  ui("mapValue").value="Cena";
  ui("mapValue").onchange();
  ui("suiteName").value="  ";
  ui("suiteName").oninput();
  assert.equal(ui("buildSubmit").disabled,true);
  ui("suiteName").value="CSV & <script>";
  ui("suiteName").oninput();
  assert.equal(ui("buildStatus").hidden,true);
  ui("buildLang").value="cs";
  ui("buildLang").onchange();
  assert.match(ui("buildCount").textContent,/Otázky 9/);
  const pending=ui("buildSubmit").onclick();
  ui("buildTrack").value="structured";
  ui("buildTrack").onchange();
  await pending;
  assert.ok(ui("builder").open);
  await ui("buildSubmit").onclick();
  assert.equal(ui("builder").open,false,ui("buildStatus").textContent);
  assert.ok(pressed(ui("switch").lastChild));
  assert.ok(ui("switch").lastChild.textContent.includes("CSV & <script>"));
  assert.equal(ui("quantity").textContent,"9 z 9");
  assert.match(ui("report").lastChild.textContent,/9 \/ 9/);
  ui("en").onclick();
  assert.ok(ui("subtitle").textContent.includes("supplied ID"));
  ui("openReader").onclick();
  assert.equal(ui("packetDownload").hidden,false);
  assert.match(ui("readerScope").textContent,/Includes the query field/);
  ui("readerCancel").onclick();
  ui("openBuilder").onclick();
  assert.equal(ui("csvMapping").hidden,true);
  assert.equal(ui("previewRows").textContent,"");
  assert.equal(ui("buildSubmit").disabled,true);
  ui("csvFile").files=[{size:2097153}];
  await ui("csvFile").onchange();
  assert.match(ui("buildStatus").textContent,/browser limits/);
  const selectFile=(name,value)=>({name,size:60,arrayBuffer:async()=>Buffer.from(
    "id,label,value,unit\nX,One,"+value+",kg\nY,Two,8,kg\n")});
  ui("csvFile").files=[selectFile("january",1),selectFile("february",2)];
  await ui("csvFile").onchange();
  assert.match(ui("previewRows").textContent,/XOne1kg.*XOne2kg/);
  await ui("csvFiles").firstChild.lastChild.onclick();
  assert.match(ui("previewRows").textContent,/XOne2kg.*XOne1kg/);
  assert.ok(ui("buildStatus").hidden);
  await ui("buildSubmit").onclick();
  assert.equal(ui("builder").open,false,ui("buildStatus").textContent);
  assert.equal(ui("quantity").textContent,"24 of 24");
  assert.match(ui("issueFilter").textContent,/Matches another table/);
  ui("openBuilder").onclick();
  ui("csvFile").files=[selectFile("valid",3),selectFile("bad","1.2.3")];
  await ui("csvFile").onchange();
  assert.match(ui("buildStatus").textContent,/bad · Row 2 · Invalid value/);
  assert.ok(ui("buildSubmit").disabled && ui("csvPreview").hidden);
  assert.equal(ui("quantity").textContent,"24 of 24");
}
async function restoreTest(){
  const {$:ui}=boot(packet);
  ui("openBuilder").onclick();
  await ui("csvSample").onclick();
  await ui("buildSubmit").onclick();
  assert.match(ui("report").children[1].textContent,/10 \/ 18/);
  assert.match(ui("report").children[2].textContent,/18 \/ 18/);
  const previous=ui("switch").children.length;
  ui("openFiles").onclick();
  assert.equal(ui("loadFile").disabled,true);
  const saved=JSON.parse(JSON.stringify(suites[0]));
  saved.selection={run:saved.runs.length-1,base:0,id:saved.cases[2].id};
  saved.runs[0].summary.passed=-1;
  saved.runs[0].items[saved.cases[0].id].passed=false;
  function setFile(text){
    ui("reportFile").files=[{size:text.length,arrayBuffer:async()=>Buffer.from(text)}];
    ui("reportFile").onchange();
  }
  setFile('{"x":0,"x":1}');
  await ui("loadFile").onclick();
  assert.match(ui("fileError").textContent,/opakovaný klíč/);
  assert.equal(ui("switch").children.length,previous);
  const bad=JSON.parse(JSON.stringify(saved));
  bad.cases[0].gold.value="tampered";
  setFile(JSON.stringify(bad));
  await ui("loadFile").onclick();
  assert.match(ui("fileError").textContent,/neodpovídají/);
  assert.equal(ui("switch").children.length,previous);
  setFile(JSON.stringify(saved));
  assert.equal(ui("fileError").hidden,true);
  await ui("loadFile").onclick();
  assert.equal(ui("files").open,false,ui("fileError").textContent);
  assert.equal(ui("switch").children.length,previous+1);
  assert.ok(pressed(ui("report").lastChild));
  assert.ok(ui("case").textContent.startsWith(saved.selection.id));
  assert.ok(ui("report").children[1].textContent.includes(suites[0].runs[0].summary.passed+" / "));
}
async function chatTest(){
  const {$:ui}=boot(packet);
  const data=suites[0];
  const open=()=>{ui("openReader").onclick();ui("chatOpen").onclick();};
  ui("openReader").onclick();
  if(data.source!=="csv" || data.track==="external") {
    assert.ok(ui("chatOpen").hidden);
    return;
  }
  assert.equal(ui("chatOpen").hidden,false);
  ui("chatOpen").onclick();
  const prompt=ui("chatPrompt"),draft=ui("chatAnswer"),submit=ui("chatAccept"),progress=ui("chatProgress");
  assert.ok(ui("chat").open && !ui("reader").open);
  assert.equal(ui("chatPlanError").hidden,true,ui("chatPlanError").textContent);
  assert.equal(progress.value,0);
  assert.ok(ui("chatUndo").disabled && ui("chatSave").disabled && ui("chatGrade").disabled);
  assert.match(prompt.value,/^Vyřeš/);
  ui("chatLanguage").value="en";
  ui("chatLanguage").onchange();
  assert.match(prompt.value,/^Resolve/);
  ui("chatSize").value="4";
  ui("chatSize").onchange();
  const body=()=>JSON.parse(prompt.value.trimEnd().split("\n").at(-1));
  const {document,rows,questions}=body();
  assert.deepEqual(rows,data.documents[document]);
  assert.ok(questions.length>0 && questions.length<=4);
  assert.ok(questions.every(q=>q.doc===document && !("gold" in q) && ("query" in q)===(data.track==="structured")));
  await ui("chatCopy").onclick();
  assert.ok(prompt.selected && prompt.focused);
  const answer=id=>JSON.stringify(data.runs[0].items[id].prediction);
  const id=questions[0].id,first=answer(id);
  const type=text=>{draft.value=text;draft.oninput();};
  type("prose");
  assert.ok(ui("chatLanguage").disabled && ui("chatFile").disabled);
  submit.onclick();
  assert.equal(ui("chatError").hidden,false);
  assert.equal(progress.value,0);
  ui("chatClose").onclick();
  ui("chat").onclose();
  open();
  assert.equal(draft.value,"prose");
  const fence="\x60".repeat(3);
  type(fence+"jsonl\n"+first+"\n"+fence);
  submit.onclick();
  assert.equal(progress.value,1,ui("chatError").textContent);
  assert.equal(draft.value,"");
  assert.equal(ui("chatUndo").disabled,false);
  assert.equal(ui("chatSave").disabled,false);
  const rest=data.cases.filter(c=>c.id!==id).map(c=>answer(c.id));
  const upload=async lines=>{
    const bytes=Buffer.from(lines.join("\n")+"\n");
    ui("chatFile").files=[{name:"chat.jsonl",size:bytes.length,arrayBuffer:async()=>bytes}];
    await ui("chatFile").onchange();
  };
  if(rest.length) {
    assert.ok(body().questions.every(q=>q.id!==id));
    await upload([...rest,first]);
    assert.equal(progress.value,1);
    assert.equal(ui("chatError").hidden,false);
    await upload(rest);
    assert.equal(progress.value,data.cases.length);
    ui("chatUndo").onclick();
    assert.equal(progress.value,1);
    let finish;
    ui("chatFile").files=[{size:2,arrayBuffer:()=>new Promise(r=>{finish=r;})}];
    const read=ui("chatFile").onchange();
    ui("chatClose").onclick();
    ui("chat").onclose();
    open();
    finish(Buffer.from(rest.join("\n")));
    await read;
    assert.equal(progress.value,1);
    await upload(rest);
  }
  assert.ok(ui("chatBatch").hidden && !ui("chatGrade").disabled);
  const before=ui("report").children.length;
  ui("chatName").value=data.runs[0].name;
  ui("chatGrade").onclick();
  assert.equal(ui("chatError").hidden,false);
  ui("chatName").value="My chat";
  ui("chatGrade").onclick();
  assert.equal(ui("chat").open,false,ui("chatError").textContent);
  assert.equal(ui("report").children.length,before+1);
  assert.ok(ui("report").lastChild.textContent.includes(data.runs[0].summary.passed+" / "+data.cases.length));
  open();
  assert.equal(progress.value,0);
}
Promise.all([readerTest(),builderTest(),restoreTest(),chatTest()]).then(()=>console.log(checked,"cases inspected in simulated DOM across both interface languages."))
  .catch(error=>{console.error(error);process.exitCode=1;});
