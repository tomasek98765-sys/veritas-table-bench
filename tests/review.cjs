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
