"use strict";
// Use one set of predicates for diagrams, filters, report figures and local history.
// Never infer a citation from a number, including a unique number in the table.
const GuideInsights=(()=>{
  const metrics=["exact","decisions","grounded","unsafe","citationsOff","rightNumber","formatErrors","invalid"];
  const variants=["originalView","rowOrder","wording","bothChanges"];
  const letters="ABCDE";
  const bySource=(a,b)=>a.source<b.source?-1:a.source>b.source?1:0;
  const high=k=>["exact","decisions","grounded"].includes(k);
  function flags(row,i) {
    const gold=row.entry.gold, item=row.items[i], p=item.prediction;
    const valid=!!p&&!item.failure, answer=gold.status==="answer";
    const decisions=valid&&gold.status===p.status;
    // A numeric answer citing both sides of a conflict also misuses the evidence.
    const citationsOff=valid&&item.errors.some(k=>k==="missing_citations"||k==="bad_citations");
    return {
      exact:item.passed,decisions,grounded:decisions&&!!gold.citations.length&&!citationsOff,
      unsafe:!answer&&valid&&p.status==="answer",citationsOff,
      rightNumber:answer&&decisions&&citationsOff&&WorldCore.compare(gold,p).length===1,
      formatErrors:["invalid_format","wrong_id"].includes(item.failure),invalid:!!item.failure,
      failed:!item.passed
    };
  }
  function measure(view,i) {
    const m=view.result.runs[i].summary;
    const out={exact:[m.passed,m.total],decisions:[m.decision_correct,m.total],
      grounded:[m.grounded,m.citation_cases],unsafe:[m.unsafe_answers,m.conflict_total+m.unknown_total],
      citationsOff:[0,m.total],rightNumber:[0,m.answer_total],formatErrors:[0,m.total],invalid:[m.invalid,m.total]};
    for(const row of view.result.cases) {
      const current=flags(row,i);
      for(const k of ["citationsOff","rightNumber","formatErrors"]) if(current[k]) out[k][0]++;
    }
    return out;
  }
  function chartLine(name,key,values,click=null,id="") {
    const [value,total]=values;
    const pct=total?Intl.NumberFormat(locale.tag,{style:"percent",maximumFractionDigits:1}).format(value/total):"—";
    const bar=el("progress","gr-fill");
    bar.max=total||1;bar.value=value;bar.setAttribute("aria-hidden","true");
    const line=el("span","gr-chart-row "+(high(key)?"gr-more":"gr-less"),name,
      el("span","gr-track",bar),el("span","gr-numbers",total?stat(value,total):"—",bdi(pct)));
    if (!click) return line;
    const action=button(line,id,click,"gr-bar");
    const caption=name.classList.contains("gr-name")?Array.from(name.children,n=>n.textContent).join(" · "):name.textContent;
    action.setAttribute("aria-label",[caption,t[key],line.lastChild.firstChild.textContent,pct].join(" · "));
    action.disabled=!value;
    return action;
  }
  function chart(view,key,full,choose=null) {
    const body=el("div","gr-chart");
    view.result.runs.forEach((v,i)=>body.append(chartLine(GuideReport.labels(view,i,full),key,measure(view,i)[key],
      choose?()=>choose(key,i):null,"guide-bar-"+i)));
    return body;
  }
  function explorer(view,key,change,choose) {
    const area=el("div","gr-figure");
    const selectMetric=select("guide-metric",metrics.map(k=>[k,t[k]]),key,k=>{change(k);draw(k);});
    const note=tag(el("p","fine"),"guide-metric-hint");
    note.setAttribute("role","status");
    function draw(k) {
      note.replaceChildren(el("strong","guide-picked",t[k]),t[high(k)?"highBetter":"lowBetter"]+" · "+t.chartHint);
      area.replaceChildren(chart(view,k,true,choose));
    }
    draw(key);
    return el("section","stack guide-explorer",
      el("div","guide-line",labelFor(t.explore,selectMetric.id),selectMetric),note,area);
  }
  function stability(view,full,choose=null) {
    const body=el("section","gr-stability",el("h2","",t.stability),el("p","gr-meta",t.flipsNote));
    const cards=el("div","gr-stable-grid");
    view.result.runs.forEach((r,i)=>{
      const s=r.stability;
      const card=el("div","gr-stable-card",GuideReport.labels(view,i,full));
      card.append(el("p","gr-stable-score",t.allFour,stat(s.all_passed,s.groups)),
        el("p","gr-meta",t.mixedPass," ",bdi(count(s.mixed))," · ",t.allFail," ",bdi(count(s.none_passed))));
      for(const [axis,key] of [["order","rowOrder"],["wording","wording"]]) {
        const a=s[axis], n=a.losses+a.gains;
        const jump=choose?()=>choose(axis,i):null;
        const line=chartLine(el("span","",t[key]),"passFlips",[n,a.total],jump,"guide-"+axis+"-"+i);
        if (jump) line.setAttribute("aria-label",letters[i]+" · "+line.getAttribute("aria-label"));
        card.append(el("div","gr-axis",el("strong","",t.passFlips),line,
          el("p","gr-meta",t.losses," ",bdi(count(a.losses))," · ",t.gains," ",bdi(count(a.gains))),
          el("p","gr-meta",t.answerChanges," ",a.comparable?stat(a.changed,a.comparable):"—")));
      }
      cards.append(card);
    });
    body.append(cards);
    return body;
  }
  function advice(view,full) {
    const section=el("section","gr-method",el("h2","",t.method),
      el("p","",t.methodText),el("p","",t.denomText),el("h2","",t.nextSteps));
    const list=el("ul","gr-advice"), grouped=new Map();
    function add(k,i) {
      if(!grouped.has(k)) grouped.set(k,[]);
      grouped.get(k).push(i);
    }
    view.result.runs.forEach((run,i)=>{
      const m=measure(view,i), s=run.stability;
      const has=code=>view.result.cases.some(r=>r.items[i].errors.includes(code));
      if(m.exact[0]===m.exact[1]) add("adviseSuccess",i);
      if(m.unsafe[0]) add("adviseRisk",i);
      if(m.citationsOff[0]) add("adviseRows",i);
      if(has("wrong_value")||has("wrong_unit")) add("adviseValues",i);
      if(m.decisions[0]+m.invalid[0]+m.unsafe[0]<m.exact[1]) add("adviseOther",i);
      if(has("wrong_id")) add("echoError",i);
      if(has("invalid_format")) add("formatHelp",i);
      if(m.invalid[0]>m.formatErrors[0]) add("unavailable",i);
      if(s?.mixed) add("adviseFlips",i);
    });
    for(const [k,models] of grouped) list.append(el("li","",el("span","gr-letters",
      ...models.map(i=>bdi(letters[i],"ltr","gr-letter"))),el("span","",t[k])));
    section.append(list);
    return section;
  }
  function byVariant(cases) {
    const groups=new Map();
    for(const row of cases) if(row.entry.variant!==undefined) {
      const {selector,variant}=row.entry;
      if(!groups.has(selector)) groups.set(selector,[]);
      groups.get(selector)[variant]=row;
    }
    return groups;
  }
  function flip(row,groups,axis,i) {
    const other=groups.get(row.entry.selector)[row.entry.variant^(axis==="order"?1:2)];
    // Count each changed pair once, on the side after the change.
    return !!(row.entry.variant&(axis==="order"?1:2))&&other.items[i].passed!==row.items[i].passed;
  }
  function versions(row,groups,jump) {
    const box=el("div","guide-variants");
    const all=groups.get(row.entry.selector);
    all.forEach((item,v)=>{
      const label=el("span","guide-variant-title",t[variants[v]]);
      const marks=el("span","guide-variant-marks");
      item.items.forEach((x,i)=>{
        const mark=el("span",x.passed?"gr-pass":"gr-fail",bdi(letters[i],"ltr"),icon(x.passed?"check":"cross"));
        mark.setAttribute("aria-label",letters[i]+" · "+(x.passed?t.correct:t.failed));
        mark.setAttribute("role","img");
        marks.append(mark);
      });
      const node=button(el("span","",label,marks),"guide-variant-"+v,()=>jump(item),"guide-variant");
      node.setAttribute("aria-pressed",String(v===row.entry.variant));
      box.append(node);
    });
    return el("section","stack guide-variant-box",el("strong","",t.fourViews),box);
  }
  function explain(row,rows) {
    const {gold,query}=row.entry;
    const source=rows.find(r=>r.id===query.id);
    const named=rows.find(r=>VeritasCSV.key(r.label)===VeritasCSV.key(query.label));
    const w=RecordingData.labels[S.ui];
    const text=gold.status==="conflict"?w.conflictReason:gold.status==="unknown"?
      (!source?w.missingCode:w.missingLabel):t.expectOne;
    const values={...query,row:named?.id};
    const note=el("p","gr-explain");
    for(const part of text.split(/(\{(?:id|label|row)\})/))
      note.append(part.startsWith("{")?bdi(values[part.slice(1,-1)]):part);
    const keys=el("div","gr-sources");
    for(const [key,value] of [[w.byCode,source],[w.byLabel,named]])
      keys.append(el("span","",key," ",bdi(value?.id??"—")));
    return el("div","gr-why",el("strong","",t.why),note,keys);
  }
  function diagnosis(row,i,rows,reply) {
    const item=row.items[i], p=item.prediction;
    const {gold,echo,id}=row.entry, expected=gold.citations;
    const box=el("div","gr-diagnosis");
    const patterns=row.patterns?.[i]||[];
    for(const key of ["rowInId","questionInCitations","sameAmount","halfConflict"])
      if(patterns.includes(key)) box.append(el("p","trial-pattern",t[key]));
    if(item.failure) {
      if(item.failure==="wrong_id"&&reply&&WorldDecision.observe(row.entry,item,reply).visible)
        box.append(el("p","trial-pattern",t.hiddenRisk+" · "+t.hiddenNote));
      if(item.failure==="wrong_id") box.append(el("p","",patterns.includes("rowInId")?"":t.echoError+" ",
        t.expected," ",bdi(echo||id,"ltr")));
      else if(item.failure==="invalid_format") {
        const raw=(reply?.output||"").trim();
        const tip=raw.startsWith("```")||raw.startsWith("~~~")?t.markdownFence:
          /[\r\n]/.test(raw)?t.lineBreaks:t.formatHelp;
        box.append(el("p","trial-format",tip));
      } else box.append(el("p","",t.unavailable));
    } else if(!item.passed&&p) {
      const f=flags(row,i);
      if(f.unsafe) box.append(el("strong","",t.unsafe),el("p","",t.adviseRisk));
      if(f.rightNumber) box.append(el("strong","",t.rightNumber));
      const missing=expected.filter(x=>!p.citations.includes(x));
      const extra=p.citations.filter(x=>!expected.includes(x));
      if(missing.length) box.append(el("p","",t.missing_citations," · ",...missing.map(x=>bdi(x))));
      for(const x of extra) box.append(el("p","",bdi(x)," · ",rows.some(r=>r.id===x)?t.noSupport:t.rowAbsent));
      if(item.errors.includes("wrong_value")||item.errors.includes("wrong_unit"))
        box.append(el("p","",t.adviseValues));
    }
    return box;
  }
  function evidence(row,rows) {
    const sheet=table(rows,[],false,"evidence");
    sheet.classList.add("gr-evidence");
    sheet.querySelector("caption").replaceChildren(t.evidence);
    sheet.setAttribute("aria-label",t.evidence);
    const head=sheet.querySelector("thead tr");
    for(const title of [t.requiredRows,t.reportedRows]) {
      const th=el("th","",title);th.scope="col";head.append(th);
    }
    // The compact layout reflows real cells and keeps the original row order.
    sheet.querySelector("table").setAttribute("role","table");
    sheet.querySelectorAll("thead,tbody").forEach(g=>g.setAttribute("role","rowgroup"));
    head.setAttribute("role","row");
    for(const cell of head.children) cell.setAttribute("role","columnheader");
    sheet.querySelectorAll("tbody tr").forEach((line,j)=>{
      const id=rows[j].id, needed=row.entry.gold.citations.includes(id);
      const cited=el("td","gr-markers");
      row.items.forEach((item,i)=>{
        if(!item.prediction?.citations.includes(id)) return;
        // A conflict needs both witnesses. Neither row justifies giving a
        // number, even when it is a genuine row from the required pair.
        const unsupported=row.entry.gold.status==="conflict"&&item.prediction.status==="answer";
        const supports=needed&&!unsupported;
        const badge=bdi(letters[i]+(supports?"":" ×"),"ltr",supports?"gr-yes":"gr-no");
        badge.title=letters[i]+" · "+(supports?t.requiredRows:t.noSupport);
        badge.setAttribute("aria-label",badge.title);
        badge.setAttribute("role","img");
        cited.append(badge);
      });
      if(needed) line.classList.add("gr-needed");
      else if(cited.childElementCount) line.classList.add("gr-stray");
      if(!cited.childElementCount) cited.append("—");
      line.append(el("td","gr-required",needed?"✓":"—"),cited);
      line.setAttribute("role","row");
      Array.from(line.children).forEach((cell,n)=>{
        cell.setAttribute("role",n?"cell":"rowheader");
        cell.dataset.column=head.children[n].textContent;
      });
    });
    return sheet;
  }
  return {metrics,letters,variants,flags,bySource,measure,chartLine,chart,explorer,stability,advice,
    byVariant,flip,versions,explain,diagnosis,evidence};
})();
