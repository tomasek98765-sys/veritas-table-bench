/* This file is embedded together with pairs.js and text.js. No network or storage. */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const el = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  const db = JSON.parse($("data").textContent), P = FilterPairs;
  const row = id => db.rows.find(r => r.id === id);
  const text = key => FilterWords[key][document.documentElement.lang === "cs" ? 1 : 0];
  const model = key => text(key === "both" ? "bothRule" : key);
  const grades = ["both","loss","gain","neither"];
  const gradeText = key => text(key === "both" ? "joint" : key);
  let order = true, reader, language, kind, current, list;
  const labels = () => order ? [text("nameFirst"), text("codeFirst")] : [text("before"),text("after")];
  const task = () => order ? "Order-1512" : "Filters-756";
  function options(id, choices, selected, title=text) {
    $(id).replaceChildren(...choices.map(k => {
      const o = el("option",title(k)); o.value = k; return o;
    }));
    $(id).value = selected;
  }
  function displayTotals() {
    const table = el("table"), body = table.createTBody(), head = table.createTHead().insertRow();
    head.append(el("th",text("reader")),el("th","Filters-756"),el("th","Order-1512"));
    for (const key of ["window","gru","both","id"]) {
      const tr = body.insertRow();
      const label = el("th",model(key)); label.scope = "row"; tr.append(label);
      for (const names of [["original"],["name","code"]]) {
        const responses = db.cards.flatMap(c => names.map(k => c[k].replies[key])).filter(Boolean);
        tr.append(el("td",responses.length ? responses.filter(r => !r.error).length + "/" + responses.length : "—"));
      }
    }
    $("totals").replaceChildren(table);
    $("pins").textContent = "Filters-756\n" + db.filters + "\nOrder-1512\n" + db.order;
  }
  function controls() {
    document.querySelectorAll("[data-t]").forEach(n => n.textContent = text(n.dataset.t));
    document.querySelectorAll("[data-label]").forEach(n => n.setAttribute("aria-label",text(n.dataset.label)));
    document.querySelectorAll("[data-ui]").forEach(n =>
      n.setAttribute("aria-pressed",String(n.dataset.ui === document.documentElement.lang)));
    document.querySelectorAll("[data-study]").forEach(n =>
      n.setAttribute("aria-pressed",String((n.dataset.study === "order") === order)));
    $("tag").textContent = task() + "  /  ČSÚ 2025";
    $("title").textContent = text(order ? "orderTitle" : "filtersTitle");
    $("subtitle").textContent = text(order ? "orderIntro" : "filtersIntro");
    options("reader",order ? ["window","gru","both"] : ["window","gru","both","id"],reader,model);
    options("language",["en","cs"],language);
    options("condition",order ? P.conditions : P.contrasts,kind);
    displayTotals();
    select();
  }
  function select() {
    list = P.pairs(db,order,language,kind);
    if (!list.some(p => p.key === current)) current = list[0].key;
    options("place",list.map(p => p.key),current,k => row(k).label + " · " + k);
    render();
  }
  function chart(index) {
    const counts = P.count(list,reader), titles = labels();
    const number = (label,n) => {
      const node = el("div"); node.append(el("strong",n + "/" + counts.total),el("span",label)); return node;
    };
    $("numbers").replaceChildren(number(titles[0],counts.left),el("b","→"),number(titles[1],counts.right));
    $("matrix").classList.toggle("short",list.length === 27);
    $("matrix").replaceChildren(...list.map((p,i) => el("i","",P.grade(p,reader) + (i===index ? " active" : ""))));
    $("legend").replaceChildren(...grades.map(k => {
      const node = el("span");
      node.append(el("i","",k),el("strong",counts[k]),gradeText(k)); return node;
    }));
    $("changed").disabled = counts.loss + counts.gain === 0;
    $("changed").textContent = text($("changed").disabled ? "noChange" : "nextChange");
  }
  function summary(answer) {
    return answer.status === "answer" ? answer.value + " " + text("answer") : text(answer.status);
  }
  function cites(answer) {
    return answer.citations.length ? text("refs") + " · " + answer.citations.join(", ") : text("missing");
  }
  function expand(title, ...nodes) {
    const d = el("details");
    d.append(el("summary",text(title)),...nodes); return d;
  }
  function response(side, title) {
    const {card, prompt} = side, {raw,error} = prompt.replies[reader];
    const article = el("article",undefined,error ? "card fail" : "card");
    const header = el("div",undefined,"answerhead");
    header.append(el("h2",title,"cap"),el("span",text(error?"fail":"pass"),"badge"));
    const question = el("p",prompt.question,"question");
    question.lang = card.lang;
    const desc = el("div",undefined,"reply");
    if (error === "malformed_json") {
      desc.append(el("strong",text(error)),el("p",text("broken")));
    } else {
      const a = JSON.parse(raw);
      desc.append(el("strong",summary(a)),el("p",cites(a)));
      if (error) desc.append(el("p",text(error)));
    }
    const expected = el("p",text("expected") + " · " + summary(card.expected) + " · " + cites(card.expected),"expected");
    const sent = el("pre",P.promptText(db,side),"prompt");
    sent.lang = card.lang;
    article.append(header,question,desc,expected,expand("raw",el("pre",raw,"raw")),
      expand("sent",el("pre",prompt.sha),sent));
    return article;
  }
  function evidenceTable(card, title, compact) {
    const node = el("table"), head = node.createTHead().insertRow(), body = node.createTBody();
    node.createCaption().textContent = title;
    for (const k of ["label","rowCode","population"]) head.append(el("th",text(k)));
    const from = (card.group-1)*2;
    const visible = compact ? db.rows.slice(from,from+3) : P.table(db,card);
    for (const r of visible) {
      const absent = r.id === card.missing;
      const matched = r.id === card.query.id || r.label === card.query.label;
      const tr = body.insertRow();
      tr.className = absent ? "absent" : matched ? "matched" : "";
      tr.append(el("td",r.label),el("td",absent ? "—" : r.id),el("td",absent ? text("absent") : r.value));
    }
    return node;
  }
  function evidence(pair) {
    const a = pair.left.card, b = pair.right.card;
    $("explain").textContent = text(order ? ({answer:"matchText",conflict:"conflictText",unknown:"unknownText"})[a.expected.status] :
      kind === "control" ? "controlText" : "filtersText");
    for (const id of ["evidence","full"]) {
      const compact = id === "evidence";
      const target = $(id); target.className = order ? "" : "dual";
      if (order) target.replaceChildren(evidenceTable(a,text("common") + " · " + text("omitted") + " " + row(a.missing).label,compact));
      else target.replaceChildren(evidenceTable(a,labels()[0],compact),evidenceTable(b,labels()[1],compact));
    }
  }
  function render() {
    const index = list.findIndex(p => p.key === current), pair = list[index];
    $("place").value = current;
    $("position").textContent = text(order && kind==="control" ? "omitted" : "place") + " · " + (index+1) + "/" + list.length;
    chart(index);
    const [first,second] = labels();
    $("comparison").replaceChildren(response(pair.left,first),response(pair.right,second));
    evidence(pair);
    $("announce").textContent = [task(),model(reader),text(language),text(kind),row(current).label,
      gradeText(P.grade(pair,reader))].join(" · ");
  }
  function move(direction, changed=false) {
    const index = list.findIndex(p => p.key === current);
    for (let i=1;i<=list.length;i++) {
      const p = list[(index+direction*i+list.length)%list.length];
      if (!changed || ["loss","gain"].includes(P.grade(p,reader))) {
        current = p.key;
        render(); return;
      }
    }
  }
  function reset() {
    const c = db.cards.find(c => c.original.id === (order ? db.initial : db.example));
    reader = "window"; language = c.lang; kind = order ? c.condition : c.contrast;
    current = P.pairKey(c,order); controls();
  }
  document.querySelectorAll("[data-ui]").forEach(b => b.addEventListener("click",() => {
    document.documentElement.lang = b.dataset.ui; controls();
  }));
  document.querySelectorAll("[data-study]").forEach(b => b.addEventListener("click",() => {
    if (order !== (b.dataset.study === "order")) {order = !order; reset();}
  }));
  $("reader").addEventListener("change",e => {reader=e.target.value; render();});
  $("language").addEventListener("change",e => {language=e.target.value; select();});
  $("condition").addEventListener("change",e => {kind=e.target.value; select();});
  $("place").addEventListener("change",e => {current=e.target.value; render();});
  $("next").addEventListener("click",() => move(1));
  $("prev").addEventListener("click",() => move(-1));
  $("changed").addEventListener("click",() => move(1,true));
  $("reset").addEventListener("click",reset);
  reset();
})();
