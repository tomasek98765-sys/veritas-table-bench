"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const el = (name, value, cls) => {
    const n = document.createElement(name);
    if (value !== undefined) n.textContent = value;
    if (cls) n.className = cls;
    return n;
  };
  const data = JSON.parse($("data").textContent), idx = beroun.organize(data);
  const {verdict} = beroun;
  let ui = document.documentElement.lang, mode = "move", trial = null;
  const t = k => {
    if (!Object.hasOwn(words[ui],k)) throw new Error("Missing UI text " + k);
    return words[ui][k];
  };
  const title = (id, text) => { $(id).textContent = text; };
  const readerName = k => k === "window" ? "Window" : k === "gru" ? "GRU" : t("rule");
  const home = () => {
    const q = mode === "move" ? data.move.records[data.move.score.example.before] :
      data.cells.records["q-c6f7f466d53936f11c9f7d2d"];
    return {reader:mode === "move" ? "window" : "gru", language:q.lang, type:q.status,
      treatment:q.note || q.axis, cell:q.target};
  };
  const states = {move:home()};
  let comparing=false, group="split", at=0;
  let s = states.move, items, pos, next;
  const choices = (id, options) => {
    const node = $(id);
    node.replaceChildren(...options.map(([k,v])=>new Option(v,k)));
    node.value = s[id];
  };
  const pressed = (i, active) => $(i).setAttribute("aria-pressed",String(active));
  const cellName = id => {
    const r = idx.addresses.get(id);
    return r.id + " · " + r.place + " · " + r.year + " · " + t(r.group);
  };

  function matrix(doc, wanted, practice) {
    const table = el("table",undefined,"matrix"), head = el("tr"), body = el("tbody");
    const cells = idx.cells.filter(x=>x.doc===doc);
    table.setAttribute("aria-label",cells[0].place + " · " + t("date"));
    for (const key of ["yearHead","men","women"]) {
      const field = el("th",t(key)); field.scope="col"; head.append(field);
    }
    const header = el("thead"); header.append(head); table.append(header,body);
    for(const yr of ["2024","2025"]) {
      const tr = el("tr"), h = el("th",yr); h.scope="row"; tr.append(h);
      for(const row of cells.filter(r=>r.year===yr)) {
        const td = el("td"), entry = practice ? el("button") : td;
        if(practice) {
          td.className="clickable"; td.append(entry);
          entry.dataset.cell = row.id;
          entry.setAttribute("aria-pressed",String(trial===row.id));
          entry.setAttribute("aria-label",cellName(row.id)+" · "+row.value);
          entry.addEventListener("click",()=>{
            trial=row.id;
            for(const b of $("choose").querySelectorAll("button")) b.setAttribute("aria-pressed",String(b===entry));
            feedback();
          });
        } else if(wanted.includes(row.id)) {
          td.className="required";
        }
        entry.append(el("b",row.value),el("small",row.id));
        tr.append(td);
      }
      body.append(tr);
    }
    return table;
  }

  function feedback() {
    const box = $("feedback");
    box.replaceChildren(); box.className="";
    if(!trial) {box.textContent=t("begin"); return;}
    const r = beroun.choice(idx,"B036",trial);
    box.classList.toggle("wrong",!r.right);
    box.append(el("strong",trial+" · "+t(r.right?"good":"d_"+r.difference)),
      el("span",t(r.right?"right":r.matches?"support":"unsupported")));
  }
  function explain(q) {
    const intro = el("div"), required = q.expected, first = idx.addresses.get(q.target);
    intro.append(el("h3",first.place+" · "+t("date")));
    const line = (k,id) => {
      const row = idx.addresses.get(id), p=el("p");
      p.append(el("span",t(k)+" ","muted"),el("b",id+" · "+row.year+" · "+t(row.group)+" · "+row.value));
      intro.append(p);
    };
    line(required.length===1 ? "lookupPrompt":"byId",q.target);
    if(required.length===2) line("byName",required.find(id=>id!==q.target));
    intro.append(el("p",t(required.length===1 ? "exactCell":"proof"),"small"));
    $("table").replaceChildren(intro,matrix(q.doc,required,false));
  }
  function responseText(p) {
    const ids = p.citations.length ? " · "+p.citations.join(" + ") : "";
    return (p.status==="answer" ? p.value+" "+t("persons") : t(p.status)) + ids;
  }
  function explainVerdict(r,q) {
    if(r.passed) return t(q.status==="conflict"?"conflictOk":"satisfied");
    if(r.repeated) return t("duplicate");
    if(r.p.status==="abstain") return t("abstained");
    if(r.p.status==="unknown") return t("missing");
    return t(q.status==="conflict"?"wrongSet":"wrongRow");
  }
  function card(q,label,reference=false,other=null) {
    const box=el("article",undefined,"card"), h=el("div",undefined,"answerHead");
    h.append(el("h3",other ? readerName(other) : t(label)));
    box.append(h);
    const line = el("p",undefined,"q"); line.lang=q.lang;
    if(q.old) {
      const question=data.cells.records[q.old].text;
      if(q.side==="before") line.append(el("mark",q.text.slice(0,-question.length-1))," "+question);
      else line.append(question+" ",el("mark",q.text.slice(question.length+1)));
    } else if(!reference) line.textContent=q.text;
    if(!reference && !other) box.append(line);
    if(reference) {
      box.append(el("p",t("pilotHint"),"explain"));
      const value=idx.addresses.get(q.target).value;
      box.append(el("p",responseText({status:q.status,citations:q.expected,value}),"response"));
      box.append(el("p",t(q.status==="conflict"?"conflictOk":"exactCell"),"explain"));
    } else {
      const r=verdict(q,other || s.reader);
      h.append(el("span",t(r.passed?"ok":"bad"),"badge"+(r.passed?"":" fail")));
      box.append(el("p",responseText(r.p),"response"),el("p",explainVerdict(r,q),"explain"));
    }
    return box;
  }
  function evidence(cases, readers) {
    const log=$("log"), messages=$("messages");
    log.replaceChildren(el("p",t("rawHint"),"muted"));
    messages.replaceChildren();
    for (const q of cases) {
      const header=t(q.side || "original");
      for (const r of readers) {
        log.append(el("p",header+" · "+readerName(r)),el("pre",verdict(q,r).raw));
      }
      const text=el("pre",beroun.prompt(data,q)); text.lang=q.lang;
      messages.append(el("p",header),text,el("small","SHA-256  "+q.digest));
    }
  }
  function comparison() {
    const list=idx.groups[group], q=list[at];
    title("counter",(at+1)+" "+t("from")+" "+list.length);
    title("position",t(q.lang+"Short")+" · "+t(q.side)+" · "+cellName(q.target));
    $("single").lang=q.lang; title("single",q.text);
    $("cases").replaceChildren(card(q,null,false,"window"),card(q,null,false,"gru"));
    explain(q); evidence([q],["window","gru"]);
  }
  function displayRows() {
    const moving = mode==="move", row = items[pos], q = moving ? row.before:row;
    const cases = moving ? [row.before,row.after] : [q];
    $("cases").replaceChildren(...(moving ? [card(row.before,"before"),card(row.after,"after")] :
      [card(q,"original"),card(q,"reference",true)]));
    const key = cellName(q.target)+" · "+(pos+1)+" "+t("from")+" "+items.length;
    title("position",key+(q.excluded && q.status==="answer" ? " · "+t(q.tied?"equal":"unequal"):""));
    explain(q);
    evidence(cases,[s.reader]);
    next=beroun.next(items,mode,s.reader,pos);
    $("go").disabled=next<0;
    const changed = moving ? verdict(q,s.reader).passed !== verdict(row.after,s.reader).passed :
      !verdict(q,s.reader).passed;
    if (next<0 && changed) title("go",t(moving?"onlyChange":"onlyFail"));
    else title("go",t(moving ? (next<0?"noDiff":"nextDiff"):(next<0?"noError":"nextError")));
  }
  function selection() {
    items=beroun.options(idx,mode,s.language,s.type,s.treatment);
    pos=idx.cells.findIndex(c=>c.id===s.cell);
    const moving = mode==="move";
    const m=beroun.score(items,mode,s.reader);
    const block=el("div",undefined,"score");
    block.append(el("span",readerName(s.reader)+" · "+t("countLabel"),"small"),
      el("strong",(moving ? m.before+" → "+m.after : m.direct)+" "+t("from")+" "+m.n));
    const caption = moving ? [t("same")+" "+m.both,t("prefix")+" "+m.beforeOnly,
      t("suffix")+" "+m.afterOnly,t("none")+" "+m.neither].join(" · ") : t("pilotHint");
    $("strip").replaceChildren(block,el("span",caption,"small"));
    $("cell").value=s.cell;
    displayRows();
  }
  function focusCell(n) {
    pos=(n+items.length)%items.length;
    s.cell=idx.cells[pos].id;
    $("cell").value=s.cell;
    displayRows();
  }
  function scoreTable() {
    const move=mode==="move", stats=data[mode].score.results;
    title("summaryTitle",t(mode+"Summary")); title("narrative",t(mode+"Body")); title("limits",t(mode+"Limit"));
    const table=el("table",undefined,"numbers"), head=el("thead"), tr=el("tr"), body=el("tbody");
    for(const v of [t(move?"pairHdr":"checks"),"Window","GRU"]) {
      const th=el("th",v); th.scope="col"; tr.append(th);
    }
    head.append(tr); table.append(head,body);
    const row=(label,format)=>{
      const r=el("tr"), h=el("th",label); h.scope="row"; r.append(h);
      for(const which of ["window","gru"]) r.append(el("td",format(stats[which])));
      body.append(r);
    };
    if(move) {
      for(const note of ["source","selectors"]) for(const lang of ["en","cs"]) {
        row(t(lang+"Short")+" · "+t(note+"Short"), v=>{
          const m=v.paired[note+"_"+lang+"_conflict"];
          return m.before.passed+" → "+m.after.passed;
        });
      }
    } else {
      row(t("measure"),v=>v.answer.lookup_measurement+"/288");
      row(t("exact"),v=>v.answer.exact+"/288");
      row(t("rightConflicts"),v=>v.conflict.exact+"/288");
      row(t("repeated"),v=>v.all.duplicate+"/576");
      row(t("all"),v=>v.all.exact+"/576");
    }
    $("breakdown").replaceChildren(table);
  }
  function paint() {
    const moving = mode==="move"; document.documentElement.lang=ui;
    const split=moving && comparing;
    document.title="Veritas · "+t(moving?"title":"teach");
    for(const node of document.querySelectorAll("[data-t]")) node.textContent=t(node.dataset.t);
    for(const node of document.querySelectorAll("[data-label]")) node.setAttribute("aria-label",t(node.dataset.label));
    for(const key of ["cs","en"]) pressed(key,key===ui);
    for(const key of ["move","cells"]) pressed(key,key===mode);
    $("lead").hidden=!moving; $("practice").hidden=moving;
    $("overlap").replaceChildren(...["both","window_only","gru_only","neither"].map(k=>{
      const item=el("span"); item.append(el("b",data.move.score.overlap[k]),el("em",t(k))); return item;
    }));
    if(!moving) {
      $("choose").replaceChildren(matrix("beroun-531529",[],true)); feedback();
    }
    title("setHead",moving?"Placement-768":"Beroun-576");
    title("studyTitle",t(split?"compareTitle":moving?"moveTitle":"cellTitle"));
    title("worked",t(moving?"moveExample":"cellExample"));
    $("comparison").hidden=!split;
    $("filters").hidden=split; $("worked").hidden=split;
    pressed("compare",split); title("compare",t(split?"returnTo":"compare"));
    if (split) {
      $("group").replaceChildren(...["split","window_only","gru_only","neither","both"]
        .map(k=>new Option(t(k)+" · "+idx.groups[k].length,k)));
      $("group").value=group;
    }
    title("kind",t(moving?"note":"variant"));
    choices("reader",["window","gru","both"].map(r=>[r,readerName(r)]));
    choices("language",["en","cs"].map(l=>[l,t(l)]));
    choices("type",["conflict","answer"].map(a=>[a,t(a)]));
    choices("treatment",(moving?["source","selectors"]:["direct","year","column"]).map(k=>[k,t(k)]));
    choices("cell",idx.cells.map(c=>[c.id,c.id+" · "+c.place]));
    for(const op of $("cell").options) op.setAttribute("aria-label",cellName(op.value));
    $("hashes").replaceChildren(...[["cells","cells"],["move","placement"]].map(([key,cmd])=>
      el("pre","python -BS -m experiments."+cmd+".verify --out runs/"+cmd+"\nSHA-256  "+data[key].sha256)));
    if(split) comparison(); else selection();
    scoreTable();
    $("app").hidden=false;
  }
  for(const key of ["move","cells"]) $(key).addEventListener("click",()=>{
    mode=key;
    comparing=false;
    if(!states[mode]) states[mode]=home();
    s=states[mode]; paint();
  });
  $("compare").addEventListener("click",()=>{
    comparing=!comparing;
    if(comparing) { group="split"; at=0; }
    paint();
    if(comparing) $("group").focus();
  });
  $("group").addEventListener("change",()=>{group=$("group").value;at=0;comparison()});
  for(const [id,d] of [["back",-1],["forth",1]]) $(id).addEventListener("click",()=>{
    const n=idx.groups[group].length; at=(at+d+n)%n; comparison();
  });
  $("inspect").addEventListener("click",()=>{
    const q=idx.groups[group][at];
    comparing=false;
    s=states.move={cell:q.target,language:q.lang,type:q.status,treatment:q.note,
      reader:verdict(q,"window").passed && !verdict(q,"gru").passed ? "gru":"window"};
    paint(); $("reader").focus();
  });
  for(const key of ["cs","en"]) $(key).addEventListener("click",()=>{ui=key;paint()});
  for(const key of ["reader","language","type","treatment","cell"]) $(key).addEventListener("change",()=>{
    s[key]=$(key).value;selection();
  });
  $("prev").addEventListener("click",()=>focusCell(pos-1));
  $("next").addEventListener("click",()=>focusCell(pos+1));
  $("worked").addEventListener("click",()=>{s=states[mode]=home();paint()});
  $("go").addEventListener("click",()=>{if(next>=0)focusCell(next)});
  paint();
})();
