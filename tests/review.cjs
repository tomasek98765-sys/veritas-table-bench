// Inspect only locally generated review pages from a trusted checkout.
// This exercises client behavior in a simulated DOM. It does not test layout.
const assert=require("node:assert/strict");
const fs=require("node:fs");
const vm=require("node:vm");
const page=fs.readFileSync(0,"utf8");
const [,data,code]=page.match(/<script type="application\/json" id="review">([\s\S]+?)<\/script>\s*<script>([\s\S]+?)<\/script>/);
const {info,cases}=JSON.parse(data);
const changes=process.argv[2] ? JSON.parse(fs.readFileSync(process.argv[2],"utf8")) : null;

class Element {
  constructor(tag){
    this.tag=tag;
    this.children=[];
    this.attrs={};
    this.events={};
    this.value="";
    this.text="";
  }
  get textContent(){return this.text+this.children.map(n=>n.textContent).join("");}
  set textContent(value){this.children=[];this.text=String(value);}
  setAttribute(name,value){this.attrs[name]=String(value);}
  append(...nodes){this.children.push(...nodes);}
  replaceChildren(...nodes){this.text="";this.children=nodes;}
  addEventListener(name,fn){this.events[name]=fn;}
  click(){assert(!this.disabled);this.events.click();}
  focus(){this.focused=true;}
}
const tags=[...page.split('<script type="application/json"')[0].matchAll(/<([\w-]+)\b[^>]*?\bid="([^"]+)"/g)];
function boot(locale){
  const elements=new Map(tags.map(([,tag,id])=>[id,new Element(tag)]));
  assert.equal(elements.size,tags.length,"duplicate HTML identifier");
  const element=id=>{assert(elements.has(id),id);return elements.get(id);};
  const document={documentElement:new Element("html"),createElement:tag=>new Element(tag),getElementById:element};
  elements.set("review",new Element("script"));
  element("review").textContent=data;
  vm.runInNewContext(code,{document,navigator:{language:locale}},{timeout:10000});
  assert.equal(element("fallback").hidden,true);
  assert.equal(element("app").hidden,false);
  return {element,document};
}
const {element:e,document}=boot("en-US");
assert.equal(document.documentElement.lang,"en");
const choose=(id,value)=>{
  const box=e(id);
  if (id!=="find") assert(box.children.some(c=>c.value===value && !c.disabled),id+"="+value);
  box.value=value;
  box.events[id==="find"?"input":"change"]();
};
const current=()=>e("ids").textContent.split(" · ").at(-1);
const visible=()=>Number(e("count").textContent.split(" ")[2]);
function inspect(row){
  assert.equal(e("case").hidden,false);
  assert.equal(current(),row.request);
  assert.equal(e("question").textContent,row.question);
  assert.equal(e("question").lang,row.language);
  assert(e("hashes").textContent.includes(row.prompt_sha256));
  assert(e("targets").textContent.includes(row.requested.label));
  assert.equal(e("compare").children.length,1+info.readers.length);
  for (const [i,reply] of row.replies.entries()){
    const block=e("compare").children[i+1];
    assert.equal(block.children[1].className,reply.passed?"tag good":"tag bad");
    assert(block.textContent.includes(info.readers[i].model));
    if (reply.answer) assert(block.textContent.includes(reply.answer.status));
    for (const reason of reply.errors){
      const message=info.messages[reason]?.[document.documentElement.lang==="cs"?1:0]??reason;
      assert(block.textContent.includes(message));
    }
    for (const id of reply.unrecognized_rows) assert(block.textContent.includes(id));
  }
  for (const source of row.rows){
    for (const field of Object.values(source)) assert(e("rows").textContent.includes(field));
  }
}

for (const language of ["en","cs"]){
  e(language).click();
  assert.equal(document.documentElement.lang,language);
  assert.equal(e(language).attrs["aria-pressed"],"true");
  e("clear").click();
  assert.equal(visible(),cases.length);
  assert.equal(e("prev").disabled,true);
  cases.forEach((c,i)=>{if(i)e("next").click();inspect(c);});
  assert.equal(e("next").disabled,true);
  if (cases.length>1){e("prev").click();inspect(cases.at(-2));}
  for (const lang of ["cs","en"]){
    choose("lang",lang);
    const expected=cases.filter(c=>c.language===lang);
    assert.equal(visible(),expected.length);
    if (expected.length) inspect(expected[0]);
  }
  e("clear").click();
  choose("find","__no-such-case-in-fixtures__");
  assert(e("case").hidden&&!e("empty").hidden);
  choose("find",cases.at(-1).request.toUpperCase());
  inspect(cases.at(-1));
  assert.equal(visible(),1);
  e("clear").click();
  for (const [i,c] of info.counts.entries()){
    choose("reader",String(i+1));
    const values={failed:c.total-c.passed,invalid:c.invalid,unsupported:c.unsupported_number,
      "cited-number":c.number_in_cited_row_but_failed,abstain:c.abstained};
    for (const [key,count] of Object.entries(values)){
      choose("mode",key);
      assert.equal(visible(),count,key);
    }
    e("clear").click();
  }
}
if (info.versions){
  const index=new Map(cases.map(c=>[c.request,c]));
  const keys=["value","updated","split","split_updated","no_id","no_label"];
  const parts=info.versions.groups;
  assert.equal(parts.length,96);
  if(info.versions.focus) assert.equal(boot("cs").element("ids").textContent.split(" · ").at(-1),info.versions.focus);
  let visited=0;
  for(const uiLang of ["en","cs"]){
    const keptMode=e("mode").value,keptReader=e("reader").value;
    e(uiLang).click();
    assert.equal(e("mode").value,keptMode);
    assert.equal(e("reader").value,keptReader);
    e("clear").click();
    if (info.versions.focus){
      choose("find","__no_matches__");
      e("versionIntro").children[0].click();
      assert.equal(current(),info.versions.focus);
      assert.equal(e("question").focused,true);
    }
    for(const group of parts){
      const ids=keys.map(key=>group.requests[key]);
      choose("find",ids[0]);
      assert.equal(visible(),1,JSON.stringify([uiLang,group.family,e("reader").value,e("mode").value,current(),ids[0]]));
      const base=index.get(ids[0]);
      for(const [i,uid] of ids.entries()){
        const entry=index.get(uid);
        const controls=e("versionButtons");
        assert.equal(controls.children.length,6);
        const button=controls.children[i];
        assert(button.textContent.includes(entry.replies.filter(r=>r.passed).length+" / "+info.readers.length));
        button.click();
        assert.equal(controls.children[i].attrs["aria-pressed"],"true");
        assert.equal(controls.children[i].focused,true);
        assert.equal(entry.question,base.question);
        inspect(entry);
        const table=e("rows").children[0];
        assert.equal(table.className,"variation");
        const rows=table.children[1].children;
        assert.equal(rows.length,8);
        for(const [k,row] of entry.rows.entries()){
          const old=base.rows[k];
          for(const [j,key] of ["id","label","value"].entries()){
            const td=rows[k].children[j];
            const changed=old[key]!==row[key];
            assert.equal(td.className==="changed",changed);
            if(changed) assert(td.children[0].textContent.includes(old[key]));
          }
          if(!entry.expected.citations.includes(row.id) && entry.replies.some(r=>r.answer?.citations.includes(row.id))){
            assert.equal(rows[k].className,"wrong-row");
          }
        }
        e("translation").click();
        const twin=index.get(current());
        assert.notEqual(twin.language,entry.language);
        for (const key of ["document","requested","expected","rows"]) assert.deepEqual(twin[key],entry[key]);
        assert.equal(e("versionButtons").children[i].attrs["aria-pressed"],"true");
        e("translation").click();
        assert.equal(current(),uid);
        visited++;
      }
    }
    for (const [i,counts] of info.versions.scores.entries()){
      const scale=e("totals").children[i].children.find(x=>x.tag==="progress");
      assert.equal(Number(scale.attrs.value),counts.all_six);
      assert.equal(Number(scale.attrs.max),counts.groups);
      e("clear").click();
      choose("reader",String(i+1));
      let total=0;
      for (const [key,test] of [["six-pass",n=>n===6],["six-mixed",n=>n>0 && n<6],["six-fail",n=>n===0]]){
        choose("mode",key);
        const matching=parts.filter(group=>test(Object.values(group.requests).filter(
          id=>index.get(id).replies[i].passed).length));
        if(key==="six-pass") assert.equal(matching.length,counts.all_six);
        assert.equal(visible(),matching.length*6);
        const expected=new Set(matching.flatMap(g=>Object.values(g.requests)));
        for(let j=0;j<visible();j++){
          if(j)e("next").click();
          assert(expected.delete(current()));
        }
        assert.equal(expected.size,0);
        total+=visible();
      }
      assert.equal(total,cases.length);
    }
  }
  e("clear").click();
  console.log(visited,"table switches and translation round trips verified, including changed cells and group filters.");
}
if (info.territories){
  const pilot=info.territories;
  const index=new Map(cases.map(c=>[c.request,c]));
  const docs=["czso-2024-people","czso-2025-people","czso-2024-years","czso-2025-years"];
  assert.equal(pilot.groups.length,10);
  assert.equal(new Set(pilot.groups.flatMap(g=>[...g.cs,...g.en])).size,80);
  assert.equal(pilot.equal.length,16);
  let switches=0;
  for(const language of ["en","cs"]){
    e(language).click();
    e("clear").click();
    if (pilot.focus){
      e("versionIntro").children[0].click();
      assert.equal(current(),pilot.focus);
    }
    for(const group of pilot.groups){
      for(const lang of ["cs","en"]){
        choose("find",group[lang][0]);
        for (const [i,id] of group[lang].entries()){
          const row=index.get(id);
          const pair=index.get(group[lang==="cs"?"en":"cs"][i]);
          const strip=e("versionButtons");
          assert.equal(strip.children.length,4);
          strip.children[i].click();
          assert.equal(strip.children[i].attrs["aria-pressed"],"true");
          assert(strip.children[i].textContent.includes(docs[i].split("-")[1]));
          inspect(row);
          assert.equal(row.document,docs[i]);
          assert.equal(row.language,lang);
          assert.deepEqual(row.requested,index.get(group[lang][0]).requested);
          assert.equal(row.rows.length,8);
          const rows=e("rows").children[0].children[1].children;
          assert.equal(rows.length,8);
          for(const [k,r] of row.rows.entries()){
            if(row.expected.citations.includes(r.id)) assert.equal(rows[k].className,"match");
            else if(row.replies.some(x=>x.answer?.citations.includes(r.id))) assert.equal(rows[k].className,"wrong-row");
            assert(!rows[k].children.some(cell=>cell.className==="changed"));
          }
          e("translation").click();
          inspect(pair);
          assert.deepEqual(pair.requested,row.requested);
          assert.equal(pair.document,row.document);
          assert.notEqual(pair.language,row.language);
          e("translation").click();
          inspect(row);
          switches++;
        }
      }
    }
    for (const [i,counts] of pilot.scores.entries()){
      e("clear").click();
      choose("reader",String(i+1));
      choose("mode","equal");
      assert.equal(visible(),16);
      choose("mode","equal-failed");
      assert.equal(visible(),16-counts.equal_conflicts);
      choose("mode","citation");
      const selected=cases.filter(row=>{
        const a=row.replies[i].answer;
        return a?.status===row.expected.status &&
          [...a.citations].sort().join("/")!==[...row.expected.citations].sort().join("/");
      });
      assert.equal(visible(),selected.length);
      if(selected.length) inspect(selected[0]);
    }
    e("clear").click();
  }
  console.log(switches,"territory switches and translation round trips verified with evidence and filters.");
}
if (info.sets.length){
  const ids=info.sets[0];
  choose("find",ids[0]);
  const buttons=e("wordings").children.slice(1);
  assert.equal(buttons.length,ids.length);
  const pos=buttons.findIndex(b=>b.attrs["aria-pressed"]==="false");
  buttons[pos].click();
  assert(ids.includes(current()) && current()!==ids[0]);
  assert.equal(e("wordings").children[pos+1].focused,true);
  assert.equal(visible(),cases.length);
  e("clear").click();
}
if (info.readers.length>1){
  choose("reader","1");
  choose("mode","regressed");
  assert(e("reader").children[1].disabled);
  assert.equal(e("reader").value,"all");
  e("clear").click();
  assert(!e("reader").children[1].disabled);
  if (changes) {
    assert.deepEqual(changes.runs_sha256,info.readers.map(r=>r.run_sha256));
    for (const change of changes.comparisons){
      choose("reader",String(change.candidate));
      for (const [key,ids] of Object.entries(change.requests)){
        choose("mode",key.replaceAll("_","-"));
        assert.equal(visible(),ids.length);
        const found=[];
        for (let i=0;i<ids.length;i++){
          if(i)e("next").click();
          found.push(current());
        }
        assert.deepEqual(found.sort(),ids.slice().sort(),key);
      }
      e("clear").click();
    }
  }
} else assert.equal(e("mode").children.some(x=>x.value==="regressed"),false);
assert.equal(boot("cs-CZ").document.documentElement.lang,"cs");
console.log(2*cases.length,"case views in a simulated DOM across both interface languages.",
            info.readers.length,info.readers.length===1?"reader.":"readers.",changes?"Compared every change ID.":"");
