"use strict";
// A report is an independent, script-free document. Build text nodes, never HTML from user input.
const GuideReport=(()=>{
  const I=GuideInsights;
  function labels(view,i,full) {
    const label=bdi(I.letters[i],"ltr","gr-letter");
    const name=full||view.study||view.relay||view.anchor?view.state.runs[i].name:"";
    return el("span","gr-name",label,name?bdi(name):"");
  }
  function metrics(view,i) {
    const m=I.measure(view,i);
    return I.metrics.map(k=>[t[k],...m[k]]);
  }
  function breakdown(view,full) {
    const {runs,changes}=view.result;
    const table=el("table","gr-scores");
    table.append(el("caption","",t.reviewResults));
    const head=el("tr","",el("th","",t.questionCount));
    runs.forEach((v,i)=>head.append(el("th","",labels(view,i,full))));
    for (const cell of head.children) cell.scope="col";
    const body=el("tbody");
    const numbers=runs.map((_,i)=>metrics(view,i));
    numbers[0].forEach(([name],i)=>{
      const th=el("th","",name); th.scope="row";
      const line=el("tr","",th);
      for (const data of numbers) {
        const [,value,total]=data[i];
        line.append(el("td","",total?stat(value,total):"—"));
      }
      body.append(line);
    });
    table.append(el("thead","",head),body);
    const wrap=el("div","gr-scroll",table);
    wrap.setAttribute("role","region");
    wrap.setAttribute("aria-label",t.summaryTable);
    wrap.tabIndex=0;
    const block=el("section","gr-score-block",wrap);
    if (runs.length>=2) {
      const two=runs.length===2;
      if(!two) table.classList.add("gr-wide");
      const pairs=el("dl","gr-pairs"+(two?"":" gr-trio"));
      const names={leftOnly:t.correctA,rightOnly:t.correctB};
      for (const k of two?["bothPass","leftOnly","rightOnly","bothFail"]:["allPass","mixedPass","allFail"])
        pairs.append(el("div","",el("dt","",names[k]||t[k]),el("dd","",count(changes[k]||0))));
      block.append(pairs);
    }
    return block;
  }
  function status(item) {
    return item.passed?t.correct:item.errors.map(e=>t[e]||t.invalid).join(" · ");
  }
  function build(view,full,summary=false) {
    if(summary) full=false;
    const {runs,cases}=view.result;
    const section=el("article","gr-page "+(full?"gr-private":"gr-public"));
    mark(section,S.ui);
    const title=view.anchor||view.relay||view.study?t.archiveTitle:t.reviewResults;
    const brand=el("header","gr-head",bdi("Veritas Table Bench · "+WorldData.version,"ltr"),
      el("span","",view.anchor?bdi(view.anchor.title,"ltr"):view.relay?bdi("Relay-48","ltr"):
        view.study?bdi("Signal-48","ltr"):full?t.privateOnly:t.guide));
    section.append(brand,el("h1","",title));
    if(view.anchor) section.append(el("p","",t[view.anchor.kind+"Note"]),el("p","",t[view.anchor.kind+"Design"]),
      el("strong","",t.anchorSlice," · ",bdi(view.anchor.table+".csv","ltr")));
    else if (view.relay) section.append(el("p","",t.relayNote));
    else if (view.study) {
      section.append(el("p","",t.archiveNote),el("p","",RecordingData.labels[S.ui][
        view.study==="matched"?"sizeNote":"constrainedNote"]));
    } else {
      section.append(el("p","",t.reportNote));
      if(!summary) section.append(el("p","",full?t.shareWarning:t.shareSafe));
    }
    if(summary) section.append(el("p","gr-meta",t.summaryOnly));
    const langNames=view.state.project.settings.languages.map(c=>catalog[c].name).join(" · ");
    section.append(el("p","gr-meta",t.questionLocale," · ",bdi(langNames)," · ",t.questionCount," ",bdi(count(cases.length))));
    if(view.state.trial) {
      section.append(TrialUI.comparison(view));
      if(full) section.append(TrialUI.conditions(view.state,true));
    }
    const charts=el("div","gr-charts");
    for(const key of ["exact","unsafe","rightNumber","invalid"])
      charts.append(el("section","gr-mini",el("h3","",t[key]),I.chart(view,key,full)));
    section.append(charts,breakdown(view,full),DecisionUI.card(view));
    if (runs[0].stability) section.append(I.stability(view,full));
    section.append(I.advice(view,full));
    if (full&&!view.study)
      section.append(el("p","gr-meta",bdi("SHA-256 · "+view.state.project.settings.requests_sha256,"ltr")));
    // For long tables keep the source once. Each case still exposes both
    // selector lookups and every raw citation in the private report.
    const source=view.state.project.settings.rows;
    const shared=full&&source?.length>12&&!view.study;
    if(shared) {
      const sheet=table(source,[],false,"print");
      sheet.querySelector("caption").textContent=t.fullTable;
      sheet.id="report-source";
      section.append(sheet);
    }
    if(!summary) section.append(el("h2","",t.details));
    // Match the guide's public case numbers without reordering the recorded replies.
    const recorded=view.study||view.relay||view.anchor;
    const items=summary?[]:recorded?cases.slice().sort(I.bySource):cases;
    for (const row of items) {
      const {entry:c,index}=row;
      const name=recorded?bdi(row.source,"ltr"):bdi(count(index+1));
      const group=el("section","gr-item");
      group.append(el("h3","",t.question," ",name," · ",bdi(catalog[c.lang].name)," · ",t[c.gold.status]));
      if(view.state.trial?.targets.length) group.append(el("p","gr-meta",row.target?t.targetCases:t.controlCases));
      if(c.variant!==undefined) group.append(el("p","gr-meta",t[I.variants[c.variant]],full?bdi(" · "+c.echo):""));
      const rows=row.rows||view.state.project.settings.rows;
      if (full) {
        group.append(mark(el("p","gr-question",c.question),c.lang));
        group.append(I.explain(row,rows));
        if(shared) {
          const cited=new Set(row.items.flatMap(item=>item.prediction?.citations||[]));
          const query=c.query;
          const relevant=rows.filter(r=>r.id===query.id||VeritasCSV.key(r.label)===VeritasCSV.key(query.label)
            ||c.gold.citations.includes(r.id)||cited.has(r.id));
          if(relevant.length&&relevant.length<=12) group.append(I.evidence(row,relevant));
        } else group.append(I.evidence(row,rows));
        group.append(el("div","gr-expected",el("strong","",t.expected),answer(c.gold)));
      }
      const pair=el("div","gr-outcomes");
      runs.forEach((_,i)=>{
        const item=row.items[i];
        const card=el("div","gr-answer "+(item.passed?"gr-pass":"gr-fail"),
          full?labels(view,i,true):bdi(I.letters[i],"ltr","gr-letter"),el("strong","",status(item)));
        if (full) {
          if (item.prediction) card.append(answer(item.prediction));
          const reply=view.state.runs[i].replies[index];
          card.append(I.diagnosis(row,i,rows,reply));
          const text=el("pre","",reply.output===null?t[reply.outcome]:reply.output);
          text.dir="auto";
          card.append(el("p","",RecordingData.labels[S.ui].original),text);
        }
        pair.append(card);
      });
      group.append(pair);
      section.append(group);
    }
    const footer=el("footer","gr-meta",bdi("Veritas Table Bench · "+WorldData.version,"ltr"),
      " · ",t.questionCount," ",bdi(count(cases.length)));
    // A public replay can be matched against the independently exported session.
    // Keep private tests free of any such identifier in both redacted formats.
    if(view.anchor) {
      footer.append(el("div","gr-pin",bdi(view.anchor.path+"/test.json · SHA-256 · "+view.anchor.pin,"ltr")));
    } else if(view.relay) {
      const file="Relay-48-"+view.relay+".json";
      const pin=RelayData.languages[view.relay].tests;
      footer.append(el("div","gr-pin",bdi(file+" · SHA-256 · "+pin,"ltr")));
    }
    section.append(footer);
    return section;
  }
  function save(view,full,summary=false) {
    saveArticle(build(view,full,summary),
      summary?"Veritas-summary.html":full?"Veritas-private-report.html":"Veritas-report.html");
  }
  function saveArticle(article,filename) {
    const doc=document.implementation.createHTMLDocument("Veritas · "+t.reviewResults);
    mark(doc.documentElement,S.ui);
    const meta=el("meta");meta.setAttribute("charset","utf-8");
    const policy=el("meta");policy.httpEquiv="Content-Security-Policy";
    policy.content="default-src 'none'; base-uri 'none'; form-action 'none'; style-src 'sha256-"+GuideReportHash+"'";
    const viewport=el("meta");
    viewport.name="viewport";viewport.content="width=device-width, initial-scale=1";
    doc.head.prepend(meta,policy,viewport);
    doc.body.append(article);
    // A detached document still inherits this page's CSP. Insert only the pinned,
    // build-time CSS after serialization. All user data remain escaped DOM text.
    const html=doc.documentElement.outerHTML.replace("</head>",()=>GuideReportStyle+"</head>");
    download(filename,
      "<!doctype html>\n"+html+"\n","text/html");
  }
  function print(view,full,summary=false) {
    const sheet=tag(build(view,full,summary),"guide-print");
    document.body.append(sheet);
    app.hidden=true;
    try { window.print(); } finally { app.hidden=false;sheet.remove(); }
  }
  return {labels,metrics,breakdown,status,build,save,saveArticle,print};
})();
