"use strict";
// This renderer also supplies the script-free HTML report. All content is
// derived from re-scored results. The grid retains only anonymous counts.
const DecisionUI=(()=>{
  const D=WorldDecision;
  const titles={inspect:"reviewInspect",unchanged:"reviewTie",repeat:"reviewRepeat",candidate:"reviewCandidate"};
  const reasons={risk:"riskWarning",evidence:"evidenceWarning",validity:"validityWarning",mixed:"mixedWarning",
    targeted:"targetedWarning",validity_only:"onlyValid",residual:"residualWarning",small:"smallWarning",
    unstable:"unstableWarning"};
  const abilities={answer:"lookupTask",conflict:"conflict",unknown:"unknown"};
  const types=Object.values(abilities);
  const changes=["wasHidden","newVisible","gainedInvalid"];
  const filters=[...types,"hiddenRisk",...D.failures,"abstained"];
  const signed=x=>(x>0?"+":"")+count(x);
  const bp=x=>Intl.NumberFormat(locale.tag,{maximumFractionDigits:2,minimumFractionDigits:2}).format(x/100);
  const range=([lo,hi])=>lo===hi?bp(lo):bp(lo)+" – "+bp(hi);
  const cell=(label,type)=>{const h=el("th","",label);h.scope=type;return h;};
  function scroll(title,columns,lines) {
    const body=el("tbody");
    for(const [key,...values] of lines) {
      const row=el("tr","",cell(key,"row"));
      values.forEach((value,i)=>{
        const col=columns[i+1],item=el("td","",value);
        item.dataset.label=typeof col==="string"?col:col.textContent;
        row.append(item);
      });
      body.append(row);
    }
    const kind=columns.length<=3?"review-short":"review-long";
    const wrap=el("div","gr-scroll",el("table","review-table "+kind,el("caption","",title),
      el("thead","",el("tr","",...columns.map(k=>cell(k,"col")))),body));
    wrap.setAttribute("role","region");
    wrap.setAttribute("aria-label",title);
    wrap.tabIndex=0;
    return el("div","gr-score-block review-matrix",wrap);
  }
  function matches(view,row,key,i) {
    if(types.includes(key)) return !row.items[i].passed&&key===abilities[row.entry.gold.status];
    if(D.failures.includes(key)) return row.items[i].failure===key;
    if(key==="abstained") return row.items[i].prediction?.status==="abstain";
    if(key==="hiddenRisk") {
      const s=D.side(view,row,i);
      return s.visible&&!s.unsafe;
    }
    if(!changes.includes(key)) return false;
    const a=D.side(view,row,0),b=D.side(view,row,1);
    if(key==="wasHidden") return b.unsafe&&!a.unsafe&&a.visible;
    if(key==="newVisible") return b.visible&&!a.visible;
    return b.passed&&!!a.failure;
  }
  function denominator(key,cases) {
    if(types.includes(key)) return cases.filter(r=>key===abilities[r.entry.gold.status]).length;
    if(["hiddenRisk","wasHidden","newVisible"].includes(key))
      return cases.filter(r=>r.entry.gold.status!=="answer").length;
    return cases.length;
  }
  function spotlight(pair) {
    const {action,reasons:why,total:m}=pair;
    const head=el("div","review-lead",el("strong","",t[titles[action]]),
      bdi("A "+count(m.a)+"/"+count(m.n)+" → B "+count(m.b)+"/"+count(m.n)+" ("+signed(m.net)+")","ltr"));
    const card=el("section","review-brief "+action,head);
    const langs=Object.entries(pair.slices.language);
    if(pair.declines.includes("language")&&langs.some(([,v])=>v.net>0))
      card.append(el("div","review-langs",...langs.map(([k,v])=>el("span","",
        bdi(catalog[k].name)," ",bdi(signed(v.net),"ltr")))));
    const notes=why.filter(k=>reasons[k]).map(k=>t[reasons[k]]);
    if(notes.length) card.append(el("p","",notes[0]));
    return card;
  }
  function rationale(pair,choose) {
    const {reasons:why,flags:f,sensitivity:s}=pair;
    const content=el("section","review-check");
    const more=why.filter(k=>reasons[k]).slice(1).filter(k=>k!=="small");
    if(more.length) content.append(el("ul","",...more.map(k=>el("li","",t[reasons[k]]))));
    const span=el("p","",t.ppDelta," ",bdi(bp(s.delta_bp),"ltr"));
    if(s.range_bp) span.append(" · ",s.unit==="table"?t.leaveTables:t.leaveBlocks," ",bdi(range(s.range_bp),"ltr"));
    content.append(span);
    const points=el("dl","review-transitions");
    for(const [key,n] of [["wasHidden",f.previously_visible],["newVisible",f.new_visible],
                         ["gainedInvalid",f.gains_after_invalid]]) {
      const numeric=key==="wasHidden"?stat(n,f.new_unsupported):key==="gainedInvalid"?stat(n,pair.total.gains):bdi(count(n));
      const text=key==="wasHidden"&&f.new_unsupported===0||key==="gainedInvalid"&&pair.total.gains===0?"—":numeric;
      const label=choose&&n?button(t[key],"review-"+key,()=>choose(key,-1),"link"):t[key];
      points.append(el("div","",el("dt","",label),el("dd","",text)));
    }
    content.append(points,el("p","gr-meta",t.decisionNote));
    return content;
  }
  function skill(runs,choose,prefix="",showSmall=true) {
    const box=el("section","review-skills"),heads=runs.map((r,i)=>bdi(prefix+GuideInsights.letters[i],"ltr","gr-letter"));
    function selectable(value,n,key,i) {
      if(!choose||!n) return value;
      const btn=button(value,"review-"+key+"-"+i,()=>choose(key,i),"review-link");
      const title=GuideInsights.letters[i]+" · "+t[key]+" · "+t.failed+" · "+count(n);
      btn.setAttribute("aria-label",title);
      btn.title=title;
      return btn;
    }
    const rows=D.abilities.map(k=>[t[abilities[k]],...runs.map((r,i)=>{
      const [a,n]=r.skills[k];
      return n?selectable(stat(a,n),n-a,abilities[k],i):"—";
    })]);
    rows.push([t.allViews,...runs.map(r=>stat(...r.consistent))],
      [bdi("Wilson · 95%","ltr"),...runs.map(r=>bdi(range(r.wilson_bp)+" %","ltr"))]);
    box.append(scroll(t.byTask,[t.exact,...heads],rows),el("p","gr-meta",t.wilsonNote));
    if(showSmall&&runs[0].small) box.append(el("p","review-small",t.smallWarning));
    const issues=[];
    for(const key of [...D.failures,"abstained","hiddenRisk"]) {
      const counts=runs.map(r=>key==="hiddenRisk"?r.wrong_id_number:key==="abstained"?r.abstained:r.failures[key]);
      if(counts.some(Boolean))
        issues.push([t[key],...counts.map((n,i)=>selectable(bdi(count(n)),n,key,i))]);
    }
    if(issues.length) {
      box.append(scroll(t.attemptCheck,[t.questionCount,...heads.map(n=>n.cloneNode(true))],issues));
      if(runs.some(r=>r.wrong_id_number)) box.append(el("p","gr-meta",t.hiddenNote));
    }
    return box;
  }
  function card(view,choose) {
    const data=D.summary(view),box=el("div","review-panel");
    if(data.comparison) box.append(spotlight(data.comparison));
    const content=el("div","review-body");
    if(data.comparison) content.append(rationale(data.comparison,choose));
    const first=data.comparison?.reasons.find(k=>reasons[k]);
    content.append(skill(data.runs,choose,"",first!=="small"));
    box.append(choose?details("review-skills",t.byTask+" · "+t.attemptCheck,content):content);
    return box;
  }
  function groups(pair,records,readers=[],tables=[]) {
    const lines=[];
    function add(name,m) {
      const net=bdi(signed(m.net),"ltr","review-net"+(m.net<0?" down":m.net>0?" up":""));
      lines.push([name,bdi(count(m.n)),bdi(count(m.a)),bdi(count(m.b)),bdi(count(m.gains)),bdi(count(m.losses)),net]);
    }
    add(t.exact,pair.total);
    for(const field of ["language","ability","reader","table","variant"]) {
      const slice=pair.slices[field];
      if(!slice||Object.keys(slice).length===1) continue;
      for(const [k,m] of Object.entries(slice)) {
        const name=field==="language"?catalog[k].name:field==="ability"?t[abilities[k]]:
          field==="reader"?readers[Number(k.slice(1))-1]:field==="table"?tables[Number(k.slice(1))-1]:
          t.wording+" / "+t.rowOrder+" · "+k;
        add(bdi(name||k),m);
      }
    }
    if(records) for(const m of records) add(bdi([m.reader,m.table,m.language].join(" · "),"ltr"),m);
    const matrix=scroll(t.gridDetail,[t.gridDetail,"n","A","B",t.gains,t.losses,"Δ"],lines);
    matrix.querySelector("caption").classList.add("review-hidden");
    return matrix;
  }
  function archive(pair,readers,tables) {
    return el("div","review-panel",spotlight(pair),details("anchor-groups",t.gridDetail,
      rationale(pair),groups(pair,null,readers,tables)));
  }
  function gridReport(data,interactive) {
    const card=el("section","review-panel",spotlight(data.comparison),rationale(data.comparison),
      el("p","gr-meta",t.gridOrder),groups(data.comparison,data.cells));
    if(data.comparison.selectors<20&&data.comparison.reasons.find(k=>reasons[k])!=="small")
      card.append(el("p","review-small",t.smallWarning));
    for(const [r,runs] of Object.entries(data.readers)) {
      const title=r+" · "+t.byTask,body=skill(runs,null,r+" ",false);
      if(interactive) card.append(details("review-reader-"+r,title,body));
      else card.append(el("h2","",title),body);
    }
    return card;
  }
  function gridPicker() {
    const field=tag(el("input"),"review-files"),stage=tag(el("div","review-aggregate"),"review-result");
    field.type="file";field.multiple=true;field.hidden=true;field.accept=".json,application/json";
    const open=button(t.gridFile,"review-select",()=>field.click(),"outline","up");
    const clear=()=>{stage.replaceChildren();open.focus();};
    field.addEventListener("change",()=>{
      const files=Array.from(field.files);
      field.value="";
      if(!files.length) return;
      perform(async()=>{
        stage.replaceChildren();
        const cap=64*1024*1024;
        if(files.length<2) throw new C.Problem("gridMismatch");
        if(files.reduce((n,f)=>n+f.size,0)>cap) throw C.Problem.size(cap);
        async function* texts() {
          for(const file of files) {
            if(file.size>limits.save) throw C.Problem.size(limits.save);
            try { yield new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(await file.arrayBuffer()); }
            catch { throw new C.Problem("read"); }
          }
        }
        const data=await task(()=>D.grid(texts()));
        const report=button(t.report,"review-html",()=>{
          const article=el("article","gr-page gr-public",el("h1","",t.gridTitle),
            el("p","gr-meta",bdi("Veritas Table Bench · "+WorldData.version,"ltr")),gridReport(data,false));
          GuideReport.saveArticle(article,"Veritas-comparison.html");
        },"solid","down");
        const json=button(t.download+" · JSON","review-json",
          ()=>download("review.json",C.canonical(data)+"\n"),"outline","down");
        const heading=el("h3","",t.gridDetail);
        heading.tabIndex=-1;
        stage.append(heading,group(report,json,button(t.gridClear,"review-clear",clear,"link")),gridReport(data,true));
        heading.focus();
      });
    });
    return details("review-grid",t.gridTitle,el("div","stack",el("p","help",t.gridHelp),field,group(open),stage));
  }
  return Object.freeze({card,archive,gridPicker,matches,denominator,filters,changes,types});
})();
