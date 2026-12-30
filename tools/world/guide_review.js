"use strict";
const GuideReview=(()=>{
  const I=GuideInsights;
  let filter="allResults",cursor=0,focusCase="",visibleId="",model=-1,metric="exact";
  function reset(target="",initial="exact") {
    filter="allResults";cursor=0;focusCase=target;visibleId="";model=-1;metric=initial;
  }
  function exportPanel(view) {
    // Opt in per render. Switching tests, languages or reports restores the privacy default.
    const compact=view.study||view.relay||view.anchor?t.reportNote:t.shareSafe;
    const note=tag(el("p","help",compact),"guide-share-note");
    note.setAttribute("role","status");
    const option=check("guide-full",t.privateReport,false,yes=>{
      note.textContent=yes?t.shareWarning:compact;
      note.classList.toggle("guide-sensitive",yes);
    });
    const field=option.querySelector("input");
    field.autocomplete="off";
    field.setAttribute("aria-describedby",note.id);
    const short=check("guide-summary-only",t.summaryOnly,false,yes=>{
      field.checked=false;
      field.disabled=yes;
      note.classList.remove("guide-sensitive");
      note.textContent=yes?t.reportNote:compact;
    });
    const summary=short.querySelector("input");
    summary.autocomplete="off";
    const save=button(t.report,"guide-report",()=>GuideReport.save(view,field.checked,summary.checked),"solid","down");
    const print=button(t.printReport,"guide-print-open",()=>GuideReport.print(view,field.checked,summary.checked),"outline");
    return el("aside","panel inside stack guide-export",group(save,print),short,option,note);
  }
  function inspect(view,row,i,rows) {
    const item=row.items[i], name=GuideReport.labels(view,i,true);
    const original=view.state.runs[i].replies[row.index];
    const raw=el("pre","guide-raw",original.output??t[original.outcome]);
    raw.dir="auto";
    raw.tabIndex=0;
    const label=RecordingData.labels[S.ui].original;
    raw.setAttribute("aria-label",label+" · "+I.letters[i]);
    const block=el("section","stack guide-side "+(item.passed?"positive":"negative"),
      el("h3","",name),el("strong","guide-verdict",icon(item.passed?"check":"cross"),GuideReport.status(item)));
    if (item.prediction) block.append(answer(item.prediction));
    block.append(I.diagnosis(row,i,rows,original),details("guide-raw-"+i,label,raw));
    if (view.study) block.append(button(RecordingData.labels[S.ui].replay,"guide-replay-"+i,
      ()=>SignalReplay.open(row.source,view.keys[i]),"link","arrow"));
    return block;
  }
  function focusQuestion() {
    const target=get("guide-detail-question")||get("guide-filter");
    target.focus({preventScroll:true});
    target.scrollIntoView({block:"start"});
  }
  function review(view) {
    const {runs,cases}=view.result;
    const recorded=!!(view.study||view.relay||view.anchor);
    const box=el("section","panel inside stack guide-drill");
    const back=button(t.explore,"guide-to-metrics",()=>{
      get("guide-metric").focus({preventScroll:true});
      get("guide-metric").scrollIntoView({block:"center"});
    },"link","back");
    const detailLabel=el("span","");
    const toQuestion=button(detailLabel,"guide-to-question",focusQuestion,"link","arrow");
    const groups=I.byVariant(cases);
    // Each reader sees the same prompts. A chart and its detail view must
    // use the same eligible questions, or the same matched pairs for flips.
    const base=I.measure(view,0);
    function denominator(key) {
      if(key==="newUnsafe"||key==="resolvedUnsafe") return base.unsafe[1];
      if(key==="order"||key==="wording") return runs[0].stability[key].total;
      return I.metrics.includes(key)?base[key][1]:DecisionUI.denominator(key,cases);
    }
    const keys=["allResults","failed","invalid","bad_citations","unsafe","rightNumber","formatErrors",
      "exact","grounded","decisions"];
    keys.push(...DecisionUI.filters);
    if(!view.study) keys.push("filterIDs");
    if(view.state.trial?.targets.length) keys.push("targetCases","controlCases");
    if(TrialUI.pair(view.state)) keys.push("newUnsafe","resolvedUnsafe","bothPass","bothFail",...DecisionUI.changes);
    if(groups.size) keys.push("order","wording");
    if (runs.length===2) keys.push("showDifferences","leftOnly","rightOnly","differentOnly");
    if (runs.length>2) keys.push("allPass","mixedPass","allFail","differentOnly");
    const names={leftOnly:t.correctA,rightOnly:t.correctB,bad_citations:t.citationsOff,
      order:t.passFlips+" · "+t.rowOrder,wording:t.passFlips+" · "+t.wording};
    for(const k of DecisionUI.types) names[k]=t.failed+" · "+t[k];
    if(TrialUI.pair(view.state)) Object.assign(names,{leftOnly:t.losses,rightOnly:t.gains});
    function matches(row,key) {
      if(key==="newUnsafe"||key==="resolvedUnsafe") return row[key];
      if(key==="targetCases"||key==="controlCases") return row.target===(key==="targetCases");
      if(DecisionUI.changes.includes(key)) return DecisionUI.matches(view,row,key,0);
      if(key==="differentOnly") return row.different;
      if(key==="showDifferences") return ["leftOnly","rightOnly"].includes(row.group);
      if(key==="allResults"||key===row.group) return true;
      return row.items.some((_,i)=>{
        if(model>=0&&model!==i) return false;
        if(DecisionUI.filters.includes(key)) return DecisionUI.matches(view,row,key,i);
        if(key==="filterIDs") return row.patterns[i].some(k=>k==="rowInId"||k==="questionInCitations");
        if(key==="order"||key==="wording") return I.flip(row,groups,key,i);
        return I.flags(row,i)[key==="bad_citations"?"citationsOff":key];
      });
    }
    const area=el("div","stack");
    const picker=select("guide-filter",keys.map(k=>[k,""]),filter,value=>{
      filter=value;cursor=0;focusCase="";draw();
    });
    const readers=select("guide-focus",[["-1",t.everyModel],
      ...runs.map((_,i)=>[String(i),I.letters[i]+" · "+(view.state.runs[i].name||t.focusModel)])],
      String(model),value=>{model=Number(value);cursor=0;focusCase="";draw();});
    function choose(k,i) {
      model=i;filter=k==="citationsOff"?"bad_citations":k;cursor=0;focusCase="";
      draw();
      picker.focus();
      box.scrollIntoView({block:"start"});
    }
    function jump(row) {
      if (!matches(row,filter)) filter="allResults";
      if (recorded) focusCase=row.source;
      else cursor=cases.filter(r=>matches(r,filter)).indexOf(row);
      draw();
      get("guide-variant-"+row.entry.variant).focus();
    }
    const counter=tag(el("p","fine"),"guide-matches");
    counter.setAttribute("role","status");
    const controls=el("div","guide-filter",el("div","guide-select",labelFor(t.details,picker.id),picker));
    if(runs.length>1) controls.append(el("div","guide-select",labelFor(t.focusModel,readers.id),readers));
    controls.append(counter);
    function draw() {
      const global=["showDifferences","leftOnly","rightOnly","allPass","mixedPass","allFail","differentOnly","allResults",
        "targetCases","controlCases","newUnsafe","resolvedUnsafe","bothPass","bothFail",...DecisionUI.changes];
      if(global.includes(filter)) model=-1;
      readers.value=String(model);
      readers.disabled=global.includes(filter);
      picker.value=filter;
      keys.forEach((k,i)=>{
        picker.options[i].textContent=(names[k]||t[k])+" · "+count(cases.filter(r=>matches(r,k)).length);
      });
      const shown=cases.filter(r=>matches(r,filter));
      if (recorded) shown.sort(I.bySource);
      visibleId="";
      const chosen=el("span","guide-picked",names[filter]||t[filter]);
      if(model>=0) chosen.append(" · ",bdi(I.letters[model],"ltr"));
      counter.replaceChildren(chosen,stat(shown.length,denominator(filter)));
      area.replaceChildren();
      if (!shown.length) {
        detailLabel.textContent=t.details;
        if (recorded) GuideUI.navigate("guide");
        area.append(el("p","",t.noItems));return;
      }
      if (focusCase) {
        const pos=shown.findIndex(c=>c.source===focusCase);
        cursor=Math.max(pos,0);focusCase="";
      }
      if (cursor>=shown.length) cursor=0;
      const row=shown[cursor], item=row.entry, rows=row.rows||view.state.project.settings.rows;
      visibleId=recorded?row.source:"";
      if (recorded) GuideUI.navigate("guide",visibleId);
      const name=recorded?row.source:count(row.index+1);
      const h=tag(el("h3","",t.question," ",bdi(name)," · ",mark(bdi(catalog[item.lang].name),item.lang)),
        "guide-detail-question");
      h.tabIndex=-1;
      detailLabel.replaceChildren(t.details," · ",bdi(name));
      const nav=pageControls(shown.length,cursor,n=>{
        cursor=n;draw();get("guide-detail-question").focus();
      },"guide-pager");
      const question=mark(el("p","guide-question",view.study?item.question:questionText(item.lang,item.query,!!(item.variant&2))),item.lang);
      const source=el("div","guide-key",el("strong","",t.expected),answer(item.gold));
      const sides=el("div","guide-cards");
      runs.forEach((v,i)=>sides.append(inspect(view,row,i,rows)));
      const tableBox=details("guide-evidence",t.evidence,I.evidence(row,rows));
      tableBox.open=rows.length<=8||row.items.some((_,i)=>I.flags(row,i).citationsOff);
      const prompt=mark(textArea("guide-detail-prompt",view.state.project.requests[row.index].prompt,t.preview,()=>{},8),item.lang);
      prompt.readOnly=true;
      area.append(el("div","guide-line guide-item-bar",h,nav,back));
      if(view.state.trial?.targets.length) h.append(" · ",row.target?t.targetCases:t.controlCases);
      if (view.study) {
        const input=RecordingData.cases[row.source];
        const related=cases.filter(x=>{
          const other=RecordingData.cases[x.source];
          return input.topic===other.topic&&item.lang===x.entry.lang&&
            item.gold.status===x.entry.gold.status&&input.style!==other.style;
        });
        if (related.length!==1) throw new WorldCore.Problem("generic");
        const other=related[0];
        const text=RecordingData.labels[S.ui];
        const toggle=check("guide-exclusion",text.withSkip,input.style==="excluded",()=>{
          // Reveal the counterpart even if it is outside the current result filter.
          if (!matches(other,filter)) { filter="allResults";picker.value=filter; }
          focusCase=other.source;
          draw();get("guide-exclusion").focus();
        });
        area.append(toggle);
      }
      if (groups.size) area.append(I.versions(row,groups,jump));
      area.append(question,source,I.explain(row,rows),tableBox,sides);
      if(TrialUI.pair(view.state)) {
        const cards=el("div","guide-cards");
        for(const i of [0,1]) {
          const id="trial-detail-"+i;
          cards.append(el("div","field",labelFor(t.preview+" · "+"AB"[i],id),
            TrialUI.preview(view.state,row.index,i,item.lang,id)));
        }
        area.append(details("guide-ask",t.preview,cards));
      } else area.append(details("guide-ask",t.preview,prompt));
    }
    draw();
    box.append(controls,area);
    const charts=I.explorer(view,metric,k=>{metric=k;},choose);
    const stability=groups.size?details("guide-stability",t.stability,I.stability(view,true,choose)):null;
    if(stability) stability.open=!view.relay;
    return {box,charts,stability,toQuestion,choose};
  }
  function screen(main,view,extra=null) {
    const title=view.relay?bdi("Relay-48","ltr"):view.study?t.archiveTitle:t.reviewResults;
    const lead=view.relay?t.relayNote:view.study?t.archiveNote:t.ownNote;
    const intro=heading(title,lead);
    if(view.relay) {
      // Keep every exact score visible alongside the initial citation diagnostic.
      const strip=el("dl","");
      strip.setAttribute("aria-label",t.exact);
      view.result.runs.forEach((run,i)=>{
        const id=el("dt","",bdi(I.letters[i],"ltr"));
        id.title=view.state.runs[i].name;
        id.setAttribute("aria-label",I.letters[i]+" · "+id.title);
        strip.append(el("div","",id,el("dd","",stat(run.summary.passed,run.summary.total))));
      });
      intro.append(el("div","relay-totals",el("strong","",t.exact),strip));
    }
    const {box,charts,stability,toQuestion,choose}=review(view);
    const shortcuts=group(toQuestion);
    const summary=el("section","panel inside guide-summary",charts,shortcuts,
      details("guide-all-metrics",t.summaryTable,GuideReport.breakdown(view,true)),
      details("guide-analysis",t.nextSteps,I.advice(view,true)));
    const detailsByTask=DecisionUI.card(view,choose);
    if(TrialUI.pair(view.state)) summary.prepend(detailsByTask);
    else shortcuts.after(detailsByTask);
    if (stability) summary.append(stability);
    let jump=null;
    if(!view.study&&view.result.runs.some(r=>r.summary.passed<r.summary.total)) {
      jump=button(t.retestTitle,"guide-to-retest",()=>{
        const target=get("trial-reader")||get("trial-retest");
        target.focus({preventScroll:true});
        get("trial-actions").scrollIntoView({block:"start"});
      },"link","arrow");
      jump.setAttribute("aria-controls","trial-actions");
    }
    if(view.state.trial) {
      const diff=TrialUI.comparison(view,choose);
      if(jump) diff.append(jump);
      summary.prepend(diff);
      summary.append(details("trial-conditions",t.extraInstruction,TrialUI.conditions(view.state,true)));
    } else if(jump) shortcuts.append(jump);
    if (extra) summary.append(extra);
    const context=view.study?el("p","fine",RecordingData.labels[S.ui][
      view.study==="matched"?"sizeNote":"constrainedNote"]):el("div","hash",
      bdi("SHA-256 · "+view.state.project.settings.requests_sha256,"ltr"));
    summary.append(context);
    if(!view.anchor) main.append(intro);
    main.append(summary,exportPanel(view),box);
    if(view.relay) main.append(TrialUI.actions(view,null));
  }
  return {screen,reset,focusQuestion,selected:()=>visibleId};
})();
