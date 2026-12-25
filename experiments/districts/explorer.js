"use strict";
(() => {
  const id = name => document.getElementById(name);
  const all = selector => [...document.querySelectorAll(selector)];
  let ui = document.documentElement.lang === "cs" ? 0 : 1;
  const t = name => copybook[name][ui];
  const el = (tag, cls, ...children) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    node.append(...children);
    return node;
  };
  const error = () => {
    for (const section of all("main section")) section.hidden = true;
    id("broken").hidden = false;
  };
  let data, items, select, first;
  try {
    data = JSON.parse(id("data").textContent);
    ({items, select, first} = Districts.project(data));
  } catch { error(); return; }
  let current = first, reader = 0, lastModel = 0, focus = "lab", full = false, practice = null;
  let page = 0, hits = items;
  const size = 10;
  const rowOf = (item, code) => data.tables[item.year].find(r => r.id === code);
  const nameOf = code => rowOf(current, code)?.label || t("out");
  const amount = text => ui ? text : text.replace(".", ",");
  const age = row => amount(row.value) + " " + (row.unit === "years" ? t("years") : row.unit);
  const references = codes => codes.length ? codes.map(c => nameOf(c) + " · " + c).join(" / ") : t("noCite");
  const join = (...labels) => labels.join("  ·  ");
  const anchor = (node, fn) => node.addEventListener("click", fn);
  const pressed = (attr,value) => {
    for (const b of all("[data-" + attr + "]"))
      b.setAttribute("aria-pressed", String(b.dataset[attr] === String(value)));
  };
  const chip = r => el("span","chip " + (r.pass ? "good" : "bad"),(r.pass ? "✓ " : "× ") +
                      t(!r.usable ? "invalid" : r.pass ? "pass" : "fail"));
  const see = () => {id("main").focus({preventScroll:true}); window.scrollTo(0,0);};
  function show(view, scroll=true) {
    focus = view;
    for (const b of all("[data-view]")) {
      const active = b.dataset.view === view;
      if (active) b.setAttribute("aria-current","page");
      else b.removeAttribute("aria-current");
      id(b.dataset.view).hidden = !active;
    }
    if (view === "lab") renderLab();
    if (view === "results") { stats(); renderList(); }
    if (scroll) see();
  }

  function drawTable(result) {
    const wanted = current.expected, target = current.target, competitor = current.competitor;
    const refs = result?.p?.citations || [];
    const conflict = wanted.status === "conflict", absent = wanted.status === "unknown";
    const chosen = new Set([target, ...wanted.citations, competitor, ...refs]);
    const rows = full ? data.tables[current.year] : [...chosen].map(k => rowOf(current,k)).filter(Boolean);
    id("evidence").replaceChildren(...rows.map(row => {
      let role = "neither", cls = "";
      if (row.id === target) {
        role = absent ? "nameOnly" : conflict ? "idrole" : "qrole";
        cls = absent || conflict ? "conflict" : "target";
      } else if (wanted.citations.includes(row.id)) { role="labelrole"; cls="conflict"; }
      else if (row.id === competitor && current.style === "excluded") { role="xrole"; cls="excluded"; }
      else if (refs.includes(row.id)) { role="citedrole"; cls="cited"; }
      else if (row.id === competitor) role="partner";
      return el("tr","role-"+cls,
        el("td","",el("strong","",row.label),el("span","code",row.id)),
        el("td","",t(role)),el("td","",amount(row.value)));
    }));
    id("date").textContent = (ui ? "1 Jan " : "1. 1. ") + current.year;
    id("explain").textContent = t(conflict ? "mismatch" : absent ? "missing" : current.tied ? "tie" : "split");
    id("allRows").textContent = t(full ? "fewRows" : "showRows");
    id("allRows").setAttribute("aria-expanded",String(full));
    id("pdf").href = current.year === 2024 ? "https://csu.gov.cz/docs/107508/5a525c55-b2fb-c915-3305-ec5a23a32e90/1300722401.pdf?version=1.0#page=2" : "https://csu.gov.cz/docs/107508/7697943c-dedb-c8a1-4446-2864def14a14/1300722501.pdf?version=1.1#page=2";
  }

  function drawResult(result) {
    const box = id("readout"), panel = id("compareNote");
    box.replaceChildren(); panel.replaceChildren();
    id("rawPanel").hidden = reader === 2;
    if (reader !== 2) {
      id("raw").textContent = current.raw[reader];
      if (current.raw[0] === current.raw[1]) panel.append(t("agree"));
      else {
        const other = 1 - reader;
        const b = el("button","link",t("switchReader") + " " + (other ? "GRU" : "Window") + " →");
        anchor(b,() => setReader(other));
        panel.append(b,chip(current.row[other]));
      }
    }
    if (!result) {box.append(el("p","annotation",t("instruction")));return;}
    const gold = current.expected, r = result;
    const heading = el("div","row",el("span","code",reader === 2 ? t("practice") : t("actual")),chip(r));
    if (!r.usable) {
      const reason = r.reason === "invalid_format" && r.detail && Object.hasOwn(copybook,r.detail) ? r.detail : r.reason;
      box.append(el("div","answer",heading,el("strong","",t("invalidText"))),
                 el("div","insight bad",el("b","",t(reason)),t("flag")));
      return;
    }
    const p = r.p;
    const headline = r.numeric
      ? el("strong","",amount(p.value),el("small",""," " + (p.unit === "years" ? t("years") : p.unit)))
      : el("strong","",t(p.status));
    box.append(el("div","answer",heading,headline,el("div","citation",t("cited")+" · "+references(p.citations))));
    const check = (val,title,msg) => el("div","test",
      el("span","stamp " + (val === null ? "neutral" : val ? "good" : "bad"),
         val === null ? "–" : val ? "✓" : "×"),
      el("div","",el("b","",title),el("p","muted",msg)));
    const expected = gold.status === "answer" ? age(gold) : t(gold.status);
    const checks = el("div","checks",check(r.answer,t(gold.status === "answer" ? "amount" : "stepDecision"),
                                           t("expect") + " · " + expected));
    if (r.numeric || gold.status === "answer")
      checks.append(check(r.numeric ? r.source : null,t("rowCheck"),
                          t(!r.numeric ? "noNumber" : r.source ? "supported" : "unsupportedRow")));
    checks.append(check(r.required,t("exactRow"),t("required") + " · " + references(gold.citations)));
    box.append(checks);
    const reason = el("div","insight " + (r.pass ? "good" : "bad"));
    if (r.pass) reason.append(t("success"));
    else if (r.masked) reason.append(el("b","",t("catches")),
      t(r.source && p.citations.length === 1 ? "tiedFailure" : "otherFailure"));
    else reason.append(t(r.unsupported ? "ungrounded" : r.wrongRows ? "wrongSet" :
                        r.decision && r.numeric ? "badAmount" : "badDecision"));
    box.append(reason);
  }

  function quickSummary(result) {
    const box = id("quick");
    const label = reader === 2 ? t("mine") : reader === 0 ? "Window" : "GRU";
    box.hidden = false;
    if (!result) {box.replaceChildren(t("edit")+" ↓");return;}
    const row = result.p;
    const summary = !result.usable ? t("invalidText") : result.numeric ? age(row) : t(row.status);
    const codes = row?.citations || [];
    const labelText = join(label,t("jump")+" ↓");
    const names = codes.slice(0,2).map(nameOf).join(" / ");
    const text = el("span","captionText",el("small","",labelText),
                    summary.slice(0,48) + (summary.length > 48 ? "…" : "") +
                    (names ? " · " + names : "") + (codes.length > 2 ? "…" : ""));
    box.replaceChildren(text,chip(result));
  }
  function renderLab() {
    id("story").textContent = t(current.id === first.id ? "story" : "inspect");
    id("requestKey").textContent = current.case + " · " + current.lang.toUpperCase();
    id("extra").checked = current.style === "excluded";
    id("extraLabel").textContent = t("extra") + " " + nameOf(current.competitor);
    id("lang").value = current.lang;
    pressed("year",current.year); pressed("reader",reader);
    const q = id("question");
    q.lang = current.lang;
    q.replaceChildren();
    if (current.style === "direct") q.append(current.question);
    else {
      const base = select(current,{style:"direct"}).question;
      const i = current.question.indexOf(base);
      if (i < 0) throw new Error("wording");
      if (i) q.append(el("mark","",current.question.slice(0,i-1))," ");
      q.append(base);
      if (!i) q.append(" ",el("mark","",current.question.slice(base.length+1)));
    }
    id("prompt").value = Districts.prompt(data,current);
    id("prompt").lang = current.lang;
    id("promptHash").textContent = current.id + " · SHA-256 " + current.prompt_hash;
    id("ownPanel").hidden = reader !== 2;
    const result = reader === 2 ? practice : current.row[reader];
    drawTable(result);
    drawResult(result);
    quickSummary(result);
    const pos = hits.indexOf(current);
    const group = pos < 0 ? items : hits;
    id("position").textContent = (group.indexOf(current)+1) + " / " + group.length;
    id("prev").disabled = id("next").disabled = group.length < 2;
    id("backResults").textContent = t(hits.length === items.length ? "browse" : "back");
    id("restart").hidden = current === first && reader === 0 && !full && hits.length === items.length;
  }

  function choose(item) {
    if (current !== item) {
      id("entry").value = "";
      practice = null;
      id("copyNote").textContent = "";
      id("prompt").scrollTop = 0;
      current = item;
    }
    renderLab();
  }
  function setReader(number) {
    reader = number;
    if (number !== 2) lastModel = number;
    renderLab();
  }
  function move(delta) {
    const group = hits.includes(current) ? hits : items;
    const index = (group.indexOf(current) + delta + group.length) % group.length;
    choose(group[index]);
    if (group === hits) page = Math.floor(index / size);
    see();
  }

  function stats() {
    const bar = (label,n,total,bad=false) => {
      const ns = "http://www.w3.org/2000/svg";
      const graph = document.createElementNS(ns,"svg");
      graph.setAttribute("viewBox","0 0 100 8");
      graph.setAttribute("preserveAspectRatio","none");
      graph.setAttribute("width","100%");
      graph.setAttribute("aria-hidden","true");
      const rect = document.createElementNS(ns,"rect");
      rect.setAttribute("width",String(n * 100 / total)); rect.setAttribute("height","8");
      rect.setAttribute("fill",bad ? "#c15926" : "#075a50");
      graph.append(rect);
      return el("div","chart",el("div","row",t(label),el("b","",n+" / "+total)),el("div","track",graph));
    };
    id("stats").replaceChildren(...["window","gru"].map(k => {
      const {counts:s,details:d} = data.summary[k];
      const name = k === "window" ? "Window" : "GRU";
      return el("div","paper",
        el("div","row",el("h2","",name),el("span","count",s.passed+" / "+s.total)),
        bar("rightAge",d.answer_value_unit,s.answer_total),
        bar("fullPass",s.answer_passed,s.answer_total),
        el("div","insight bad",el("b","",t("errors")+" · "+d.right_number_unit_wrong_citations+" / "+d.answer_value_unit),
            t("maskTied")+" · "+data.summary[k].wrong_rows.same_age),
        bar("unsafe",s.unsupported_number,s.conflict_total + s.unknown_total,true),
        el("p","statline",join("CS "+data.summary[k].by_language.cs.passed+"/288",
                                "EN "+data.summary[k].by_language.en.passed+"/288",t("badForm")+" "+s.invalid)));
    }));
  }

  const filters = {
    any:() => true, mask:c => c.row.some(r => r.masked),
    maskTied:c => c.row.some(r => r.masked && r.source && r.p.citations.length === 1),
    unsupported:c => c.row.some(r => r.unsupported), invalid:c => c.row.some(r => !r.usable),
    changed:c => c.row[0].pass !== c.row[1].pass, error:c => c.row.some(r => !r.pass),
    bothFail:c => c.row.every(r => !r.pass), bothPass:c => c.row.every(r => r.pass)
  };
  function options(name, keys) {
    const node = id(name), previous = node.value;
    node.replaceChildren(...keys.map(k => new Option(k === "cs" ? "Čeština" : k === "en" ? "English" : t(k),k)));
    node.value = previous || "any";
  }
  function normalize(value) {
    return value.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().trim();
  }
  function filterItems() {
    const query = normalize(id("find").value);
    hits = items.filter(c => {
      return filters[id("filter").value](c) &&
        ["any",c.expected.status].includes(id("kind").value) && ["any",c.lang].includes(id("language").value) &&
        normalize([c.question,c.id,c.case].join(" ")).includes(query);
    });
    page = 0;
    renderList();
  }
  function renderList() {
    const total = hits.length, offset = page * size;
    const visible = hits.slice(offset,offset+size);
    id("found").textContent = t("rowsFound") + " · " + total + " / " + items.length;
    id("list").replaceChildren(...visible.map(item => {
      const info = join(item.case, item.lang.toUpperCase(),item.year, t(item.expected.status),
                        t(item.style === "excluded" ? "wording" : "short"));
      const text = el("span","",item.question); text.lang = item.lang;
      const link = el("button","rowItem",el("span","preview",el("span","tiny",info),text),
        ...item.row.map((r,i) => el("span","itemScore",el("span","model",i ? "GRU" : "Window"),chip(r))),
        el("span","arrow","→"));
      anchor(link,() => {
        if (reader === 2) reader = lastModel;
        full = false; choose(item); show("lab");
      });
      return link;
    }));
    if (!total) id("list").append(el("p","muted",t("noMatch")));
    id("range").textContent = total ? (offset + 1) + "–" + (offset + visible.length) + " / " + total : "0";
    id("pageBack").disabled = page === 0;
    id("pageNext").disabled = offset + size >= total;
  }
  function resetFilters() {
    for (const k of ["filter","kind","language"]) id(k).value = "any";
    id("find").value = "";
    filterItems();
  }
  function translate() {
    document.documentElement.lang = ui ? "en" : "cs";
    for (const node of all("[data-text]")) node.textContent = t(node.dataset.text);
    for (const node of all("[data-aria]")) node.setAttribute("aria-label",t(node.dataset.aria));
    pressed("ui",ui ? "en" : "cs");
    options("filter",Object.keys(filters));
    options("kind",["any","answer","conflict","unknown"]);
    options("language",["any","cs","en"]);
    id("planHash").textContent = "Plan SHA-256 · " + data.pins.plan;
    id("taskHash").textContent = "Districts-576.zip SHA-256 · " + data.pins.task;
    id("copyNote").textContent = "";
    show(focus,false);
  }

  for (const b of all("[data-ui]")) anchor(b,() => {ui = +(b.dataset.ui === "en");translate();});
  for (const b of all("[data-view]")) anchor(b,() => show(b.dataset.view));
  for (const b of all("[data-year]")) anchor(b,() => choose(select(current,{year:+b.dataset.year})));
  for (const b of all("[data-reader]")) anchor(b,() => setReader(+b.dataset.reader));
  id("extra").onchange = e => choose(select(current,{style:e.target.checked ? "excluded" : "direct"}));
  id("lang").onchange = e => choose(select(current,{lang:e.target.value}));
  anchor(id("quick"),() => {
    id("answerPanel").focus({preventScroll:true});
    id("answerPanel").scrollIntoView({block:"start"});
  });
  anchor(id("allRows"),() => {full = !full;renderLab();});
  anchor(id("restart"),() => {
    resetFilters(); full = false; reader = 0; lastModel = 0; practice = null;
    id("entry").value = ""; id("copyNote").textContent = "";
    id("rawPanel").open = false; id("promptPanel").open = false; choose(first); see();
  });
  anchor(id("copy"),async() => {
    const source = id("prompt"), active = current.id;
    try {
      await navigator.clipboard.writeText(source.value);
      if (current.id === active) id("copyNote").textContent = t("copied");
    } catch {
      if (current.id === active) {
        source.focus(); source.select(); id("copyNote").textContent = t("manual");
      }
    }
  });
  anchor(id("savePrompt"),() => {
    const link = el("a");
    const location = URL.createObjectURL(new Blob([Districts.prompt(data,current)],{type:"text/plain;charset=utf-8"}));
    link.download = current.id + ".txt"; link.href = location;
    document.body.append(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(location),1500);
  });
  anchor(id("judge"),() => {
    const text = id("entry").value;
    practice = text.length > 32768 ? {pass:false, usable:false, reason:"long"} : Districts.judge(data,current,text);
    renderLab();
  });
  const fresh = () => {practice = null;renderLab();};
  id("entry").oninput = () => {if (practice) fresh();};
  anchor(id("sample"),() => {id("entry").value = current.raw[lastModel]; fresh();id("entry").focus();});
  anchor(id("clear"),() => {id("entry").value = "";fresh();id("entry").focus();});
  anchor(id("backResults"),() => show("results"));
  anchor(id("prev"),() => move(-1));
  anchor(id("next"),() => move(1));
  for (const key of ["filter","kind","language"]) id(key).onchange = filterItems;
  id("find").oninput = filterItems;
  anchor(id("resetFilters"),resetFilters);
  const step = n => { page += n; renderList(); id("found").scrollIntoView({block:"start"}); };
  anchor(id("pageBack"),() => step(-1));
  anchor(id("pageNext"),() => step(1));
  translate();
})();
