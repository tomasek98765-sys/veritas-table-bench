// Public-page additions. Never use a visitor's project as an input to the quick test.
const supportLinks = Object.fromEntries(WorldData.codes.map(code =>
  [code, document.querySelector("#lang-" + code + " .support")]));

const WebDemo=(()=>{
  // Each translation has its own request ID. Switching languages never relabels a draft.
  const drafts=new Map();
  const copy=()=>WebData.labels[S.ui];
  const search=new URLSearchParams(location.search);
  let active=SignalReplay.active()?"":search.get("try")==="1"?"try":search.get("models")==="1"?"models":"";
  // Only public selectors travel with the study table. Drafts stay in the replay.
  let returnTo=null;

  function changeView(next) {
    if (active===next) return;
    active=next;
    if (next!=="models") returnTo=null;
    try {
      const url=new URL(location.href);
      url.searchParams.delete("try");
      url.searchParams.delete("models");
      url.searchParams.delete("study");
      if (next) url.searchParams.set(next,"1");
      if (next==="models") url.searchParams.set("study",ModelBoard.study());
      history.replaceState(null,"",url);
    } catch { /* An opaque local preview can still switch views. */ }
  }

  function begin(name) {
    changeView(name);
    paint("heading");
  }

  const testButton=cls=>button(copy().open,"try-ai",()=>begin("try"),cls,"arrow");
  const modelButton=()=>button(copy().board,"board-open",()=>begin("models"),"link","table");

  function offer(main) {
    const quiz=main.querySelector(".quiz");
    const complete=quiz.querySelector(".tally");
    const enter=testButton(complete?"solid":"outline");
    const link=main.querySelector("#toBuild");
    const options=el("div","actions try-actions");
    link.replaceWith(options);
    if (complete) {
      quiz.querySelector("#lesson-results").className="link";
      const score=S.picks.map((v,i)=>Tutorial.lessons[i].choices[v].passed);
      quiz.append(group(enter,button(copy().card,"share-quiz",()=>ResultCard.show(score),"outline","up")));
    } else options.append(enter);
    options.append(modelButton(),link);
  }

  function verdict(data,result) {
    const {item}=data;
    const box=tag(el("section","feedback "+(result.passed?"positive":"negative")),"one-verdict");
    box.setAttribute("role","status");
    box.tabIndex=-1;
    const wrongRow=result.errors.includes("bad_citations") &&
      result.errors.every(k=>k==="bad_citations"||k==="missing_citations");
    const status=result.failure||(result.passed?"correct":wrongRow?"wrongRow":"incorrect");
    const message=status==="wrongRow"?copy().wrongRow:t[status];
    box.append(el("h3","",icon(result.passed?"check":"cross")," ",message));
    if (result.failure) {
      box.append(el("p","",copy().format));
    } else {
      if (!result.passed) {
        if (!wrongRow) box.append(el("p","",result.errors.map(k=>t[k]).join(" · ")));
        box.append(el("p","",t.given," · ",answer(result.prediction,true)));
      }
      box.append(el("p","",t.expected," · ",answer(item.gold,true)),
                 el("p","",isolate(locale.explain[0])));
    }
    if (status!=="empty") box.append(button(copy().card,"share-reply",()=>ResultCard.show(status),"outline","up"));
    return box;
  }

  function screen(main) {
    if (active==="models") return ModelBoard.show(main,external,testButton("outline"),returnTo);
    const words=copy(), data=WebData.cases[S.ui], {item,request}=data;
    if (!drafts.has(S.ui)) drafts.set(S.ui,{text:"",result:null});
    const draft=drafts.get(S.ui);
    document.title="Veritas Table Bench · "+words.open+" · "+locale.name;
    const intro=heading(words.title,words.lead);
    const back=button(t.back+" · "+t.practice,"one-back",()=>go("practice"),"link","back");
    const source=el("section","panel source",table(Tutorial.rows,[],true));
    function highlight(result) {
      for (const tr of source.querySelectorAll("tbody tr")) {
        const id=tr.querySelector("th").textContent;
        const expected=Boolean(result?.prediction&&item.gold.citations.includes(id));
        tr.classList.toggle("highlight",expected);
        tr.classList.toggle("misquoted",!expected&&Boolean(result?.prediction?.citations.includes(id)));
      }
    }
    const text=textArea("one-prompt",request.prompt,words.prompt,()=>{},8);
    text.readOnly=true;
    mark(text,S.ui);
    const preview=details("one-preview",t.preview,text);
    const copied=tag(el("span","help"),"one-copied");
    copied.setAttribute("role","status");
    const send=button(t.copy,"one-copy",async()=>{
      try { await navigator.clipboard.writeText(request.prompt); copied.textContent=t.copied; }
      catch { preview.open=true; text.focus(); text.select(); copied.textContent=t.manual; }
    },"solid","copy");
    const first=el("section","one-step",el("h2","",count(1),". ",words.prompt),
      el("p","",questionText(S.ui,item.query)),group(send,copied),preview);
    const outcome=el("div","one-outcome");
    const field=replyField("one-reply",draft,words.paste,()=>{
      if (draft.result) {
        draft.result=null; outcome.replaceChildren(); highlight(null);
      }
    });
    const evaluate=button(t.evaluate,"one-evaluate",()=>{
      draft.result=checkSingle(data,draft.text);
      highlight(draft.result);
      const result=verdict(data,draft.result);
      outcome.replaceChildren(result);
      result.focus();
    },"solid","tick");
    if (draft.result) {
      highlight(draft.result);
      outcome.append(verdict(data,draft.result));
    }
    const label=labelFor(count(2)+". "+words.paste,"one-reply");
    const second=el("section","one-step",el("h2","",label),field,group(evaluate),outcome);
    const panel=el("div","panel inside one-panel",first,second,el("p","fine",words.scope));
    const aside=el("div","stack",source,group(back,modelButton()));
    main.append(intro,el("div","columns practice one",aside,panel));
  }

  function external(name,href) {
    const a=el("a","web-link",name);
    a.href=href;
    a.target="_blank";
    a.rel="noopener noreferrer";
    return a;
  }

  function issue() {
    // This allowlist is the entire report context. Never forward a URL, a table or a reply.
    const view=SignalReplay.active()?"replay":active==="try"?"quick":active||S.tab;
    const context="Veritas "+WorldData.version+" · GitHub Pages · "+view+" · "+S.ui;
    const query=new URLSearchParams({template:"bug_report.yml",environment:context,
      title:"[Demo / "+view+" / "+S.ui+"] "});
    const link=tag(external(copy().bug,WebData.repo+"/issues/new?"+query),"report-issue");
    link.setAttribute("aria-describedby","report-note");
    return el("div","issue",link,tag(el("span","",copy().public),"report-note"));
  }

  // Compose links exclusively from the built-in catalog. Never forward the current URL,
  // a table, a draft, an error message, the clipboard or any other visitor-supplied text.
  function feedback(sample,key) {
    const w=copy(), caseId=sample.item.group;
    const url=new URL(WebData.home);
    url.searchParams.set("replay",caseId);
    if (key!=="qwen") url.searchParams.set("model",key);
    url.hash=S.ui;
    const receipt=tag(el("span","help"),"replay-link-status");
    receipt.setAttribute("role","status");
    const manual=tag(el("input"),"replay-url");
    manual.readOnly=true;
    manual.hidden=true;
    manual.dir="ltr";
    manual.value=url.href;
    manual.setAttribute("aria-label",w.link);
    const share=button(w.link,"replay-link",async()=>{
      let ok=false;
      try { await navigator.clipboard.writeText(url.href); ok=true; } catch {}
      if (!share.isConnected) return;
      receipt.textContent=ok?t.copied:t.manual;
      manual.hidden=ok;
      if (!ok) {manual.focus();manual.select();}
    },"link","copy");
    const context="Veritas "+WorldData.version+" · Signal-48 · "+url.href;
    const draft=tag(external(w.draft,""),"replay-draft");
    const notice=tag(el("p","help",w.public," ",w.privacy),"replay-privacy");
    draft.setAttribute("aria-describedby",notice.id);
    const subjects=["scoring","translation","navigation"];
    function link(value) {
      if (!subjects.includes(value)) return;
      const params=new URLSearchParams({template:"demo_feedback.yml",context,
        title:"[Signal-48 / "+caseId+" / "+S.ui+" / "+value+"] "});
      draft.href=WebData.repo+"/issues/new?"+params;
    }
    link(subjects[0]);
    const choice=select("replay-subject",subjects.map(x=>[x,w[x]]),subjects[0],link);
    const form=details("replay-feedback",w.feedback,el("div","replay-feedback-body",notice,
      el("p","replay-context",bdi(context,"ltr")),labelFor(w.subject,choice.id),group(choice,draft)));
    return el("div","replay-follow",group(share,receipt),manual,form);
  }

  function extras(main,footer) {
    if (SignalReplay.active()) {
      // Cite a pinned first reply only for a recorded system, never for a visitor.
      const {sample,key}=SignalReplay.current();
      const model=RecordingData.models[key];
      const root=WebData.repo+"/blob/"+(model?.commit||RecordingData.commit)+"/";
      const study=model?.study||"constrained";
      const words=RecordingData.labels[S.ui];
      const links=main.querySelector(".replay-links");
      links.append(external(words.question,root+"experiments/signal48/frozen/suite/questions.jsonl#L"+sample.line));
      if (model) links.append(external(words.original,root+model.path+"#L"+sample.replies[key].line));
      links.append(external(words.method,root+"experiments/"+study+"/README"+(S.ui==="cs"?".cs":"")+".md"));
      main.querySelector(".replay-nav").append(button(copy().board,"replay-board",()=>{
        returnTo={study,id:sample.item.group,key};
        SignalReplay.leave();
        ModelBoard.choose(study);
        begin("models");
      },"link","table"));
      main.append(feedback(sample,key));
    } else if (S.tab==="practice"&&!active&&!EvidenceLab.active()) offer(main);
    footer.prepend(issue());
  }

  return {active:()=>Boolean(active),leave:()=>changeView(""),screen,extras};
})();
