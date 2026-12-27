"use strict";
// A report is an independent, script-free document. Build text nodes, never HTML from user input.
const GuideReport=(()=>{
  function labels(view,i,full) {
    const label=bdi(i?"B":"A","ltr","gr-letter");
    const name=full||view.study?view.state.runs[i].name:"";
    return el("span","gr-name",label,name?bdi(name):"");
  }
  function metrics(m) {
    return [[t.exact,m.passed,m.total],[t.decisions,m.decision_correct,m.total],
      [t.grounded,m.grounded,m.citation_cases],[t.unsafe,m.unsafe_answers,m.conflict_total+m.unknown_total],
      [t.invalid,m.invalid,m.total]];
  }
  function breakdown(view,full) {
    const {runs,changes}=view.result;
    const table=el("table","gr-scores");
    table.append(el("caption","",t.reviewResults));
    const head=el("tr","",el("th","",t.questionCount));
    runs.forEach((v,i)=>head.append(el("th","",labels(view,i,full))));
    for (const cell of head.children) cell.scope="col";
    const body=el("tbody");
    const numbers=runs.map(r=>metrics(r.summary));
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
    const block=el("section","gr-score-block",table);
    if (runs.length===2) {
      const pairs=el("dl","gr-pairs");
      for (const k of ["bothPass","leftOnly","rightOnly","bothFail"])
        pairs.append(el("div","",el("dt","",t[k]),el("dd","",count(changes[k]))));
      block.append(pairs);
    }
    return block;
  }
  function status(item) {
    return item.passed?t.correct:item.errors.map(e=>t[e]||t.invalid).join(" · ");
  }
  function build(view,full) {
    const {runs,cases}=view.result;
    const section=el("article","gr-page");
    mark(section,S.ui);
    const title=view.study?t.archiveTitle:t.reviewResults;
    const brand=el("header","gr-head",bdi("Veritas Table Bench · "+WorldData.version,"ltr"),
      el("span","",view.study?bdi("Signal-48","ltr"):full?t.privateOnly:t.guide));
    section.append(brand,el("h1","",title));
    if (view.study) {
      section.append(el("p","",t.archiveNote),el("p","",RecordingData.labels[S.ui][
        view.study==="matched"?"sizeNote":"constrainedNote"]));
    } else section.append(el("p","",t.reportNote),el("p","",full?t.shareWarning:t.shareSafe));
    const langNames=view.state.project.settings.languages.map(c=>catalog[c].name).join(" · ");
    section.append(el("p","gr-meta",t.questionLocale," · ",bdi(langNames)),breakdown(view,full));
    if (full&&!view.study) section.append(table(view.state.project.settings.rows));
    section.append(el("h2","",t.details));
    for (const row of cases) {
      const {entry:c,index}=row;
      const name=view.study?bdi(row.source,"ltr"):bdi(count(index+1));
      const group=el("section","gr-item");
      group.append(el("h3","",t.question," ",name," · ",bdi(catalog[c.lang].name)," · ",t[c.gold.status]));
      if (full) {
        group.append(mark(el("p","gr-question",c.question),c.lang));
        if (view.study) group.append(table(row.rows));
        group.append(el("div","gr-expected",el("strong","",t.expected),answer(c.gold)));
      }
      const pair=el("div","gr-outcomes");
      runs.forEach((_,i)=>{
        const item=row.items[i];
        const card=el("div","gr-answer "+(item.passed?"gr-pass":"gr-fail"),
          labels(view,i,full),el("strong","",status(item)));
        if (full) {
          if (item.prediction) card.append(answer(item.prediction));
          const reply=view.state.runs[i].replies[index];
          const text=el("pre","",reply.output===null?t[reply.outcome]:reply.output);
          text.dir="auto";
          card.append(el("p","",RecordingData.labels[S.ui].original),text);
        }
        pair.append(card);
      });
      group.append(pair);
      section.append(group);
    }
    section.append(el("footer","gr-meta",bdi("Veritas Table Bench · "+WorldData.version,"ltr"),
      " · ",t.questionCount," ",bdi(count(cases.length))));
    return section;
  }
  function save(view,full) {
    const doc=document.implementation.createHTMLDocument("Veritas · "+t.reviewResults);
    mark(doc.documentElement,S.ui);
    const meta=el("meta");meta.setAttribute("charset","utf-8");
    const policy=el("meta");policy.httpEquiv="Content-Security-Policy";
    policy.content="default-src 'none'; base-uri 'none'; form-action 'none'; style-src 'sha256-"+GuideReportHash+"'";
    const viewport=el("meta");
    viewport.name="viewport";viewport.content="width=device-width, initial-scale=1";
    doc.head.prepend(meta,policy,viewport);
    doc.body.append(build(view,full));
    // A detached document still inherits this page's CSP. Insert only the pinned,
    // build-time CSS after serialization. All user data remain escaped DOM text.
    const html=doc.documentElement.outerHTML.replace("</head>",()=>"<style>"+GuideReportStyle+"</style></head>");
    download(full?"Veritas-private-report.html":"Veritas-report.html",
      "<!doctype html>\n"+html+"\n","text/html");
  }
  function print(view,full) {
    const sheet=tag(build(view,full),"guide-print");
    document.body.append(sheet);
    app.hidden=true;
    try { window.print(); } finally { app.hidden=false;sheet.remove(); }
  }
  return {labels,metrics,breakdown,status,build,save,print};
})();
