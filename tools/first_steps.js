(() => {
  "use strict";
  const data = null /*LESSONS*/;
  const root = document.getElementById("session");
  const language = document.getElementById("language");
  const reset = document.getElementById("reset");
  const answers = [];
  let step = 0, lang = document.documentElement.lang;
  const t = (en, cs) => lang === "cs" ? cs : en;
  const letters = "ABC";

  function node(tag, value = "", style = "") {
    const element = document.createElement(tag);
    if (value) element.textContent = value;
    if (style) element.className = style;
    return element;
  }
  function button(label, style, handler) {
    const element = node("button", label, style);
    element.type = "button";
    element.addEventListener("click", handler);
    return element;
  }
  function mass(row) {
    return row.value.replace(".", t(".", ",")) + " " + row.unit;
  }
  function inputTable(chosen) {
    const paper = node("div", "", "paper");
    const table = node("table");
    table.append(node("caption", t("Sample table", "Cvičná tabulka")));
    const header = table.createTHead().insertRow();
    for (const label of ["ID", t("Name", "Název"), t("Mass", "Hmotnost")]) {
      const col = node("th", label);
      col.scope = "col";
      header.append(col);
    }
    const body = table.createTBody();
    for (const row of data.rows) {
      const tr = body.insertRow(), code = node("th", row.id);
      code.scope = "row";
      if (chosen && chosen.includes(row.id)) {
        tr.className = "needed";
        code.append(node("span", t("Required", "Citovat"), "required"));
      }
      tr.append(code, node("td", row.label), node("td", mass(row)));
    }
    paper.append(table);
    return paper;
  }
  function describe(answer) {
    if (answer.status === "conflict") return t("Conflict", "Rozpor");
    if (answer.status === "unknown") return t("Missing data", "Chybějící údaj");
    return mass(answer);
  }
  function evidence(answer) {
    return answer.citations.length ? t("Cite ", "Citovat ") + answer.citations.join(" + ") :
      t("No citation", "Bez citace");
  }
  function details(caseData) {
    const raw = node("details");
    const correct = caseData.choices.find(item => item.passed);
    raw.append(node("summary", t("Inspect the expected JSON", "Zobrazit očekávaný JSON")),
      node("pre", JSON.stringify(correct.reply, null, 2)));
    return raw;
  }
  function progress() {
    const bar = node("div", "", "progress");
    bar.append(node("span", t("Offline exercise", "Cvičení bez připojení"), "label"));
    const group = node("div", "", "steps");
    group.setAttribute("aria-hidden", "true");
    data.lessons.forEach((lesson, i) => {
      group.append(node("i", "", i < answers.length ? "done" : i === step ? "here" : ""));
    });
    bar.append(group);
    return bar;
  }
  function showQuestion() {
    const caseData = data.lessons[step][lang], chosen = answers[step];
    const done = chosen !== undefined;
    const correct = caseData.choices.findIndex(item => item.passed);
    const center = node("div", "", "layout");
    const left = node("div", "", "question");
    left.append(node("p", t("Question ", "Otázka ") + (step + 1) + " / " + data.lessons.length, "label"),
                node("h1", caseData.question),
                inputTable(done ? caseData.choices[correct].reply.citations : null));
    const right = node("div", "", "answers");
    right.append(node("h2", t("Which answer is supported?", "Kterou odpověď doloží tabulka?")));
    const hint = t("Check the value, unit and cited rows.", "Ověř hodnotu, jednotku i citované řádky.");
    right.append(node("p", hint, "muted"));
    const choices = node("div", "", "choices");
    caseData.choices.forEach((item, index) => {
      const btn = button("", "choice", () => {
        if (answers.length !== step) return;
        answers.push(index);
        render("response");
      });
      const description = node("span");
      description.append(node("b", describe(item.reply)), node("small", evidence(item.reply)));
      btn.append(node("span", letters[index], "letter"), description);
      if (done) {
        btn.disabled = true;
        if (item.passed || chosen === index) {
          btn.classList.add(item.passed ? "correct" : "incorrect");
          const tag = item.passed ? t("Correct", "Správně") : t("Your choice", "Tvá volba");
          btn.append(node("small", tag, "badge"));
        }
      }
      choices.append(btn);
    });
    right.append(choices);
    if (done) {
      const box = node("div", "", "feedback");
      box.id = "response";
      const head = chosen === correct ? t("Correct.", "Správně.") :
        t("The supported answer is ", "Správná odpověď je ") + letters[correct] + ".";
      box.append(node("strong", head), node("p", caseData.reason), details(caseData));
      const last = step === data.lessons.length - 1;
      box.append(button(last ? t("See results", "Zobrazit výsledek") : t("Next question", "Další otázka"),
        "primary", () => { step += 1; render("title"); }));
      right.append(box);
    }
    center.append(left, right);
    root.append(center);
  }
  function finish() {
    const total = data.lessons.filter((x, i) => x[lang].choices[answers[i]].passed).length;
    const text = node("div", "", "finish");
    text.append(node("h1", t("Your result", "Tvůj výsledek") + " · " + total + " / " + data.lessons.length));
    const intro = t("Each question has one exact answer. Changing the language keeps your first choices.",
                    "Každá otázka má jednu přesnou odpověď. Přepnutí jazyka zachová tvé první volby.");
    text.append(node("p", intro));
    const list = node("ol", "", "recap");
    data.lessons.forEach((row, i) => {
      const item = row[lang], correct = item.choices.findIndex(c => c.passed);
      const li = node("li");
      const summary = answers[i] === correct ? t("Correct", "Správně") :
        t("Your choice ", "Tvá volba ") + letters[answers[i]] + t(" · Correct ", " · Správně ") + letters[correct];
      li.append(node("b", (i + 1) + " · " + summary, answers[i] === correct ? "good" : "miss"),
                node("h2", item.question), node("p", item.reason), details(item));
      list.append(li);
    });
    text.append(list, node("h2", t("Try all 24 requests", "Vyzkoušej všech 24 dotazů")));
    text.append(node("p", t("With Python 3.10+ in the full Veritas ZIP, compare two simple lookup rules on this table.",
      "S Pythonem 3.10 nebo novějším můžeš v rozbaleném ZIPu Veritasu porovnat dvě jednoduchá pravidla na stejné tabulce.")));
    text.append(node("pre", "python -IBS Lab.py practice --out trial --lang " + lang));
    text.append(node("p", t("Open trial/result/index.html. The exercise compares rules only.",
                          "Otevři trial/result/index.cs.html. Cvičení porovnává jen pravidla.")));
    text.append(button(t("Start again", "Zkusit znovu"), "primary", restart));
    root.append(text);
  }
  function restart() {
    step = 0;
    answers.length = 0;
    render("title");
  }
  function render(focus) {
    document.documentElement.lang = lang;
    document.title = t("Three decisions", "Tři rozhodnutí") + " · Veritas Table Bench";
    language.hidden = false;
    language.textContent = t("Česky", "English");
    language.lang = t("cs", "en");
    reset.hidden = !answers.length || step === data.lessons.length;
    reset.textContent = t("Reset exercise", "Začít znovu");
    document.getElementById("notice").textContent = t(
      "Fictional practice table. Includes the answers. Choices stay in memory until you reset or close this page.",
      "Fiktivní tabulka včetně řešení. Volby zůstanou v paměti do nového začátku nebo zavření stránky.");
    root.replaceChildren(progress());
    if (step === data.lessons.length) finish();
    else showQuestion();
    document.getElementById("fallback").hidden = true;
    root.hidden = false;
    if (focus) {
      const element = root.querySelector(focus === "title" ? "h1" : "#response");
      element.tabIndex = -1;
      element.focus({preventScroll: true});
      element.scrollIntoView({block: focus === "title" ? "start" : "nearest"});
    }
  }
  language.addEventListener("click", () => { lang = t("cs", "en"); render(); });
  reset.addEventListener("click", restart);
  render();
})();
