(() => {
  "use strict";

  const el = id => document.getElementById(id);
  const data = JSON.parse(el("records").textContent);
  const labels = Array.from(document.querySelectorAll("[data-cs]"), node => [node, node.textContent]);
  const requests = new Map(Object.entries(data.questions).map(([id, question]) => {
    const attempts = question.attempts.map(a => ({...a, reply: JSON.parse(a.text)}));
    return [id, {...question, attempts}];
  }));
  let cs = false;
  let scoped = [], matches = [], index = 0;
  const t = (en, cz) => cs ? cz : en;
  const text = (id, value) => { el(id).textContent = value; };
  const normalized = value => value.normalize("NFC").toLowerCase();
  const fraction = (n, d) => d ? n + " / " + d : t("undefined", "nelze určit");
  const condition = attempt => attempt.stage >= 1 && attempt.reply.status === "answer";

  function count() {
    const accepted = level => scoped.filter(row => row.a.stage >= level).length;
    const total = scoped.length;
    const second = accepted(2), exact = accepted(3);
    const numeric = scoped.filter(row => condition(row.a));
    const wrong = numeric.filter(row => row.a.stage < 3).length;
    const language = el("language").value;
    text("scope", [el("task").value, data.readers[Number(el("reader").value)],
      language === "both" ? "CS + EN" : language.toUpperCase()].join(" · "));
    text("rowScore", fraction(accepted(1), total));
    text("answerScore", fraction(second, total));
    text("exactScore", fraction(exact, total));
    const gaps = fraction(second - exact, second);
    const numbers = fraction(wrong, numeric.length);
    text("finding", t(
      "Wrong evidence among replies passing check 2 — " + gaps +
      ". Failed exact checks among numbers matching the cited row — " + numbers + ".",
      "Chybné citace mezi odpověďmi, které prošly 2. kontrolou — " + gaps +
      ". Chyby mezi čísly, která souhlasí s citovaným řádkem — " + numbers + "."
    ));
  }

  function describe(status, citations, row) {
    const captions = {
      answer: t("Value", "Hodnota"), conflict: t("Conflict", "Rozpor"),
      unknown: t("Unknown", "Chybějící údaj")
    };
    const parts = [captions[status]];
    if (status === "answer") parts.push(row.value + " " + row.unit);
    parts.push(citations.length ? citations.join(" + ") : t("no citations", "bez citace"));
    return parts.join(" · ");
  }

  function explain(question, attempt) {
    if (attempt.stage === 3) return t(
      "All three checks passed. The response includes exactly the required evidence.",
      "Všechny tři kontroly prošly. Odpověď obsahuje přesně požadované citace.");
    if (attempt.stage === 2) return question.expected === "conflict" ? t(
      "The reader spotted the conflict. The code and the name identify two different rows. It cited the wrong pair.",
      "Čtečka rozpoznala rozpor. Kód a název označují dva různé řádky. Čtečka citovala nesprávnou dvojici.") : t(
      "The value and unit are correct, but the cited row is wrong.",
      "Hodnota a jednotka souhlasí, ale citovaný řádek je jiný.");
    if (attempt.stage === 0) return t(
      "The reply is inconsistent with the table.", "Odpověď neodpovídá tabulce.");
    const why = {
      answer: t("The code and the name select one row. Its value and unit are required.",
                "Kód a název označují jeden řádek. Odpověď má uvést jeho hodnotu a jednotku."),
      unknown: t("The table lacks the requested code or name. The reader must withhold the value.",
                 "V tabulce chybí požadovaný kód nebo název. Čtečka proto nemá uvádět hodnotu."),
      conflict: t("The code and the name select different rows. Both rows must be cited as a conflict.",
                  "Kód a název označují jiné řádky. Je potřeba uvést rozpor a citovat oba.")
    };
    const number = condition(attempt) ? t("The number matches its citation. ", "Číslo odpovídá citaci. ") : "";
    return number + why[question.expected];
  }

  function sourceTable(table, required, cited) {
    const names = {
      both: t("Correctly cited", "Správná citace"),
      needed: t("Missing citation", "Chybí citace"),
      extra: t("Wrong citation", "Chybná citace"),
      other: t("Other row", "Jiný řádek")
    };
    const showAll = el("allRows").checked || (!required.length && !cited.length);
    const rows = [];
    for (const row of table) {
      const hit = cited.includes(row.id);
      const state = required.includes(row.id) ? (hit ? "both" : "needed") : (hit ? "extra" : "other");
      if (!showAll && state === "other") continue;
      const tr = document.createElement("tr");
      const name = document.createElement("th");
      const label = document.createElement("span");
      const value = document.createElement("td");
      const note = document.createElement("td");
      tr.className = state;
      name.scope = "row";
      name.textContent = row.id;
      label.textContent = row.label;
      name.append(label);
      value.textContent = row.value + " " + row.unit;
      note.textContent = names[state];
      tr.append(name, value, note);
      rows.push(tr);
    }
    el("rows").replaceChildren(...rows);
    text("rowHint", t("Rows shown", "Zobrazené řádky") + " · " + fraction(rows.length, table.length) +
      (!required.length && !cited.length ? t(". No citations requested or given. Showing all rows.",
        ". Žádný řádek nebyl požadován ani citován. Zobrazuje se celá tabulka.") : ""));
  }

  function display() {
    const empty = matches.length === 0;
    el("detail").hidden = empty;
    el("empty").hidden = !empty;
    el("prev").disabled = empty || index === 0;
    el("next").disabled = empty || index === matches.length - 1;
    text("position", empty ? "0 / 0" : fraction(index + 1, matches.length));
    if (empty) return;
    const {q, a} = matches[index];
    const table = data.tables[q.doc];
    text("source", [q.lang.toUpperCase(), q.doc, q.id].join(" · "));
    text("question", q.question);
    el("question").lang = q.lang;
    text("selector", q.code + " · " + q.label);
    text("actual", describe(a.reply.status, a.reply.citations, a.reply));
    text("expected", describe(q.expected, q.required, table.find(r => r.id === q.required[0])));
    text("raw", a.text);
    text("verdict", explain(q, a));
    el("verdict").dataset.pass = String(a.stage === 3);
    sourceTable(table, q.required, a.reply.citations);
  }

  function filter() {
    const term = normalized(el("search").value.trim());
    const mode = el("filter").value;
    matches = scoped.filter(({q, a}) => {
      if (mode === "gap" && a.stage !== 2) return false;
      if (mode === "numeric" && !(condition(a) && a.stage < 3)) return false;
      if (mode === "fail" && a.stage === 3) return false;
      return !term || normalized([q.id, q.doc, q.question, q.code, q.label,
                                   ...q.required, ...a.reply.citations].join(" ")).includes(term);
    });
    index = 0;
    display();
  }

  function setScope() {
    const lang = el("language").value;
    const model = Number(el("reader").value);
    scoped = data.tasks[el("task").value].map(id => requests.get(id))
      .filter(q => lang === "both" || q.lang === lang)
      .map(q => ({q, a: q.attempts[model]}));
    count();
    filter();
  }

  function translate(language) {
    cs = language === "cs";
    document.documentElement.lang = language;
    document.title = t("Veritas · Citation review", "Veritas · Kontrola citací");
    for (const [node, en] of labels) node.textContent = cs ? node.dataset.cs : en;
    for (const id of ["en", "cs"]) el(id).setAttribute("aria-pressed", String(id === language));
    count();
    display();
  }

  for (const id of ["en", "cs"]) el(id).addEventListener("click", () => translate(id));
  for (const id of ["task", "language", "reader"]) el(id).addEventListener("change", setScope);
  el("filter").addEventListener("change", filter);
  el("search").addEventListener("input", filter);
  el("allRows").addEventListener("change", display);
  el("prev").addEventListener("click", () => { if (index > 0) { index--; display(); } });
  el("next").addEventListener("click", () => { if (index + 1 < matches.length) { index++; display(); } });
  text("revision", data.source);
  setScope();
  el("review").hidden = false;
})();
