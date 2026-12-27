// Read-only archived studies. No local imports, quiz answers or drafts can change these counts.
const ModelBoard=(()=>{
  const fromUrl=new URLSearchParams(location.search).get("study");
  let selected=Math.max(0,WebData.studies.findIndex(s=>s.name===fromUrl));
  const mode=s=>s.name==="gguf"?"plain":s.name==="constrained"?"constrained":"trained";

  function show(main,external,test) {
    const w=WebData.labels[S.ui];
    document.title="Veritas Table Bench · "+w.board+" · "+locale.name;
    const nav=el("fieldset","studies",el("legend","caption",w.study));
    const content=tag(el("section","stack board-body"),"study-results");
    const help=details("study-guide",w.how,...[w.readExact,w.readGround,w.readMissing].map(
      text=>el("p","help",text)));
    const home=button(t.back+" · "+t.practice,"board-back",()=>go("practice"),"link","back");
    function draw() {
      const current=WebData.studies[selected], models=current.models, key=mode(current);
      const docs=WebData.repo+"/blob/"+current.commit+"/";
      for (const [i,b] of [...nav.querySelectorAll("button")].entries())
        b.setAttribute("aria-pressed",String(i===selected));
      const cap=el("caption","",bdi(current.task,"ltr")," · ",w[key]);
      const row=el("tr","",el("th","",w.measure));
      for (const m of models) row.append(el("th","",bdi(m.model,"ltr")));
      for (const th of row.children) th.scope="col";
      const table=tag(el("table","model-table",cap,el("thead","",row)),"study-table");
      const body=el("tbody");
      for (const [id,label] of [["exact",w.exact],["cs",w.passCs],["en",w.passEn],
                                ["grounded",w.grounded],["unsupported",w.unsupported],["invalid",w.invalid]]) {
        const th=el("th","",label);
        th.scope="row";
        const line=el("tr","measure-"+id,th);
        for (const m of models) {
          const pair=m.values[id], cell=el("td");
          if (id==="exact") {
            const fmt=Intl.NumberFormat(locale.tag,{style:"percent",maximumFractionDigits:1});
            cell.append(el("strong","rate",bdi(fmt.format(pair[0]/pair[1]))));
          }
          cell.append(pair?stat(...pair):"—");
          line.append(cell);
        }
        body.append(line);
      }
      table.append(body);
      const note=el("p","help",w[key+"Note"]);
      if (current.cases) note.prepend(el("strong","signal-warning",w.signalNote));
      const method="experiments/"+current.name+"/README"+(S.ui==="cs"?".cs":"")+".md";
      const source=el("section","board-sources",el("p","help",w.started," ",bdi(current.date,"ltr")," · ",
        external(w.method,docs+method)," · ",external(w.evidence,docs+current.report)));
      if (models.every(m=>m.source)) {
        const raw=el("div","actions",el("span","caption",w.raw));
        for (const m of models) raw.append(external(bdi(m.model,"ltr"),docs+m.source));
        source.append(raw);
      }
      if (current.cases) {
        const links=external(w.cases,docs+current.cases);
        links.classList.add("cases-link");
        source.append(group(links,button(RecordingData.labels[S.ui].play,"board-replay",()=>{
          WebDemo.leave();
          SignalReplay.open();
        },"outline","arrow")));
      }
      content.replaceChildren(el("div","panel board-panel",table,note,source),help);
    }
    WebData.studies.forEach((s,i)=>{
      const choice=button(bdi(s.task,"ltr"),"study-"+s.name,()=>{
        selected=i;
        try {
          const url=new URL(location.href);
          url.searchParams.set("study",s.name);
          history.replaceState(null,"",url);
        } catch { /* The selected study is still available in memory. */ }
        draw();
      },"study-choice");
      choice.append(el("span","",w[mode(s)]));
      choice.setAttribute("aria-controls",content.id);
      nav.append(choice);
    });
    draw();
    const aside=el("div","stack board-aside",nav,group(test,home));
    main.append(heading(w.board,w.boardLead),el("div","columns board",aside,content));
  }

  function choose(name) {
    selected=Math.max(0,WebData.studies.findIndex(s=>s.name===name));
  }
  return {show,choose,study:()=>WebData.studies[selected].name};
})();
