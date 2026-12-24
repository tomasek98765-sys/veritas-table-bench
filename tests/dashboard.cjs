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
  replaceChildren(...n){this._text="";this.children=[...n];}
  append(...n){this.children.push(...n);}
  get firstChild(){return this.children[0];}
  get lastChild(){return this.children.at(-1);}
  setAttribute(n,v){this.attrs[n]=String(v);}
  getAttribute(n){return this.attrs[n];}
  getBoundingClientRect(){return {top:0,bottom:0};}
  focus(){this.focused=true;}
  showModal(){this.open=true;}
  close(){this.open=false;}
}

function boot(json){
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
  vm.runInNewContext(client,{document,getComputedStyle},{timeout:3000});
  return {document,$:document.getElementById};
}

const reports = JSON.parse(packet);
const suites = Array.isArray(reports) ? reports : [reports];
const {document,$} = boot(packet);
const choose = i => {if(suites.length>1) $("switch").children[i].onclick();};
const pressed = button => button.getAttribute("aria-pressed")==="true";
const tab = i => $("tabs").children[i];
const run = i => $("report").children[i+1];
const search = query => { $("search").value=query; $("search").oninput(); };
const lang = code => { $("questionLang").value=code; $("questionLang").onchange(); };

assert.equal($("switch").children.length,suites.length>1?suites.length:0);
assert.equal($("fallback").hidden,true);
assert.equal($("toolbar").hidden,false);
assert.equal(document.documentElement.lang,"cs");
assert.ok(pressed($("cs")));
$("help").onclick();
assert.equal($("guide").open,true);
$("close").onclick();
assert.equal($("guide").open,false);

if(suites[0].cases.some(c=>c.id==="v002") && suites[0].runs.length>=2){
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
if(challenge>=0 && suites[challenge].runs.length>=2){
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
    assert.equal($("list").children.length,suite.cases.length);
    assert.equal($("report").children.length,suite.runs.length+1);
    assert.equal($("tabs").children.length,9);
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
      assert.equal($("list").children.length,suite.cases.filter(q=>q.lang===language).length);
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
      for(const [filter,n] of counts.entries()){
        assert.equal(Number(tab(filter).lastChild.textContent),n);
        tab(filter).onclick();
        assert.equal($("list").children.length,n);
        assert.equal($("detail").hidden,n===0);
      }
      tab(0).onclick();
      for(const [idx,q] of $("list").children.entries()){
        q.onclick();
        const test = suite.cases[idx];
        const result = entry.items[test.id];
        const rows = suite.documents[test.doc];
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
        if($("showRows").getAttribute("aria-expanded")==="false") $("showRows").onclick();
        assert.equal($("rows").children.length,rows.length);
        checked++;
      }
    }
  }
}
assert.equal(checked,2*suites.reduce((n,s)=>n+s.runs.length*s.cases.length,0));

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
console.log(checked,"cases inspected in simulated DOM across both interface languages.");
