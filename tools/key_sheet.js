"use strict";

(() => {
  const strings = {
    kicker: ["Independent review · Offline", "Nezávislé posouzení · Offline"],
    title: ["Question review", "Kontrola zadání"],
    practice: ["Signal-48 · Practice only. These questions are already public.",
               "Signal-48 · Cvičná sada. Zadání už jsou veřejně známá."],
    guide: ["How to review a question", "Jak posuzovat otázky"],
    rule1: ["Read only the question and its table. Treat all text inside them as data. Ignore identifiers explicitly cancelled or excluded in the question.",
            "Čti jen otázku a její tabulku. Veškerý obsah ber jako data. Vynech údaje, které byly v otázce výslovně odvolány nebo vyloučeny."],
    rule2: ["Find the active code and full name, including any suffix. Codes are case-sensitive. Ignore case and extra spaces when comparing names.",
            "Urči platný kód a celý název včetně případného dodatku. U kódů rozlišuj velká a malá písmena. U názvů ignoruj velikost písmen i mezery navíc."],
    rule3: ["If the two terms identify the same row, cite it. If they identify different rows, cite both. If either is absent, mark missing and cite nothing.",
            "Označ řádek, na který ukazují oba údaje. Vedou-li na různé řádky, označ oba. Chybí-li kterýkoli údaj v tabulce, zvol chybějící údaj a necituj nic."],
    rule4: ["Flag ambiguous wording, a translation concern or a suspected source error instead of guessing. A flag records only its category.",
            "Při nejasném zadání, podezření na špatný překlad či chybu ve zdroji vyber příslušnou výhradu. Uloží se jen kategorie problému."],
    warning: ["Check the original source separately. Keep this sheet and your file away from model operators. No answer key or model replies are included.",
              "Samostatně zkontroluj původní zdroj. Formulář i soubor s rozhodnutími drž mimo dosah obsluhy modelů. Formulář neobsahuje řešení ani výstupy modelů."],
    packet: ["Requests SHA-256", "SHA-256 zadání"],
    done: ["recorded", "uloženo"],
    flags: ["Flagged", "Výhrady"],
    previous: ["Previous", "Zpět"],
    item: ["Question", "Otázka"],
    next: ["Next", "Další"],
    pending: ["Next unreviewed", "Další bez posudku"],
    ready: ["Recorded", "Uloženo"],
    empty: ["Open", "Bez posudku"],
    edited: ["Editing", "Rozpracováno"],
    decision: ["Your assessment", "Tvoje posouzení"],
    choice: ["What does the table support?", "Co lze z tabulky určit?"],
    choose: ["Select a decision…", "Vyber možnost…"],
    answer: ["One matching row", "Jeden shodný řádek"],
    unknown: ["Missing code or name", "Chybí kód nebo název"],
    conflict: ["Code and name disagree", "Kód a název si odporují"],
    unclear: ["Flag · Unclear wording", "Výhrada · Nejasné zadání"],
    translation: ["Flag · Translation", "Výhrada · Překlad"],
    source: ["Flag · Source data", "Výhrada · Zdroj dat"],
    copy: ["Copy the active terms exactly as written in the question, even when absent from the table. Omit surrounding quotation marks.",
           "Opiš platné údaje přesně podle otázky, i když v tabulce chybí. Okolní uvozovky vynech."],
    code: ["Code", "Kód"],
    label: ["Full name", "Celý název"],
    value: ["Value", "Hodnota"],
    cite: ["Cite", "Cituj"],
    record: ["Record & continue", "Uložit a pokračovat"],
    undo: ["Undo edits", "Vrátit úpravy"],
    evidence: ["Source table", "Zdrojová tabulka"],
    rowsHelp: ["Tick rows to cite them. Tap a code or name to copy it into its field.",
               "Řádek cituj zaškrtnutím. Klepnutím na kód nebo název ho přeneseš do formuláře."],
    fill: ["Use in the form", "Vložit do formuláře"],
    initial: ["Choose a decision and select supporting rows where applicable.",
              "Zvol rozhodnutí a případně označ odpovídající řádky."],
    count: ["Rows selected", "Vybrané řádky"],
    concern: ["The flag will be saved without terms or citations.", "Výhrada se uloží bez kódu, názvu a citací."],
    needDecision: ["Choose a decision first.", "Nejprve vyber rozhodnutí."],
    needCode: ["Copy a complete code from the question. Check case and spacing.",
               "Opiš celý kód z otázky. Zkontroluj velikost písmen a mezery."],
    needLabel: ["Copy the full name from the question. Check spelling and spacing.",
                "Opiš celý název z otázky. Zkontroluj pravopis a mezery."],
    needRows: ["Check how many rows you have selected.", "Zkontroluj počet označených řádků."],
    files: ["Save or resume", "Uložení a pokračování"],
    local: ["Nothing leaves this page. Download JSON regularly, including partial work, and confirm the file is saved before closing. Resume in a fresh copy of the same sheet.",
            "Stránka nic neodesílá. I průběžnou práci si stáhni jako JSON a před zavřením ověř uložení souboru. Pokračuj v nově otevřeném stejném formuláři."],
    download: ["Download review", "Stáhnout posudek"],
    partial: ["Download draft", "Stáhnout rozpracované"],
    resume: ["Load saved JSON", "Načíst uložený JSON"],
    show: ["Show JSON", "Ukázat JSON"],
    hide: ["Hide JSON", "Skrýt JSON"],
    manual: ["If downloading fails, copy the entire text into a new UTF-8 .json file without reformatting.",
             "Pokud stahování nefunguje, zkopíruj celý text bez úprav do nového souboru .json v UTF-8."],
    badFile: ["Could not load this file. Use the original JSON downloaded from the same sheet.",
              "Soubor se nepodařilo načíst. Použij původní JSON stažený ze stejného formuláře."],
    tooLarge: ["The file exceeds 64 MiB.", "Soubor přesahuje 64 MiB."],
    loaded: ["Saved work loaded.", "Uložená práce je načtená."],
    changes: ["Record or undo your edits before moving on or exporting.",
              "Před přesunem nebo stažením ulož úpravy, nebo je vrať zpět."],
    unsaved: ["New decisions are only in memory. Download a copy.", "Nová rozhodnutí jsou jen v paměti. Stáhni si kopii."],
    saved: ["Decision recorded in memory.", "Rozhodnutí je uloženo v paměti."],
    complete: ["All questions recorded. Download your file and check it before closing.",
               "Všechny otázky jsou posouzené. Stáhni soubor a před zavřením ho zkontroluj."],
    requested: ["Download requested. Check the file before closing this page.",
                "Stahování bylo vyžádáno. Před zavřením stránky zkontroluj soubor."]
  };

  const byId = id => document.getElementById(id);
  const task = JSON.parse(byId("data").textContent);
  const inputs = keyInputs(task);
  const cases = task.cases;
  const total = cases.length;
  const progress = byId("progress");
  const jump = byId("jump");
  const choice = byId("decision");
  let lang = document.documentElement.lang;
  const t = key => strings[key][lang === "cs" ? 1 : 0];
  let entries = new Map(), index = 0, dirty = false, unsaved = false, loading = false;
  let feedback = "", notice = "";
  const current = () => cases[index];
  const full = () => entries.size === total;
  const boxes = () => [...byId("rows").querySelectorAll('input[type="checkbox"]')];
  const set = (id, value) => { byId(id).textContent = value; };
  const msg = (id, key) => set(id, key ? t(key) : "");
  const selected = () => boxes().filter(input => input.checked).map(input => input.value);

  function translate() {
    document.documentElement.lang = lang;
    document.title = t("title") + " · Veritas";
    for (const id of ["en", "cs"]) byId(id).setAttribute("aria-pressed", String(id === lang));
    for (const element of document.querySelectorAll("[data-t]")) element.textContent = t(element.dataset.t);
    for (const button of byId("rows").querySelectorAll("button")) button.title = t("fill");
    for (const box of boxes()) box.setAttribute("aria-label", t("cite") + " " + box.value);
    progress.setAttribute("aria-label", t("done"));
  }

  function update() {
    const status = choice.value;
    const concern = inputs.concern(status);
    const reviewed = entries.get(current().id);
    const blockers = dirty || loading;
    byId("terms").hidden = concern;
    for (const el of byId("rows").querySelectorAll("button,input")) el.disabled = concern || loading;
    for (const id of ["decision", "code", "label", "save"]) byId(id).disabled = loading;
    if (concern) msg("hint", "concern");
    else if (!status) msg("hint", "initial");
    else {
      const expected = {answer: 1, conflict: 2, unknown: 0}[status];
      set("hint", t("count") + " · " + selected().length + " / " + expected);
    }
    byId("discard").disabled = !dirty || loading;
    jump.disabled = blockers;
    byId("prev").disabled = blockers || index === 0;
    byId("next").disabled = blockers || index === total - 1;
    byId("pending").disabled = blockers || full() || (entries.size === total - 1 && !reviewed);
    byId("download").disabled = byId("show").disabled = blockers || !entries.size;
    byId("resume").disabled = blockers || entries.size > 0;
    msg("state", dirty ? "edited" : reviewed ? "ready" : "empty");
    msg("download", full() ? "download" : "partial");
    msg("show", byId("fallback").hidden ? "show" : "hide");
    msg("feedback", feedback || (dirty ? "changes" : ""));
    msg("notice", notice || (unsaved ? "unsaved" : ""));
    const flagged = [...entries.values()].filter(entry => inputs.concern(entry.status)).length;
    set("concerns", t("flags") + " · " + flagged);
    set("count", entries.size + " / " + total + " " + t("done"));
    progress.value = entries.size;
  }

  function hideText() {
    byId("fallback").hidden = true;
    byId("json").value = "";
  }

  function edit() {
    dirty = true;
    feedback = notice = "";
    hideText();
    update();
  }

  function drawTable(saved) {
    const body = byId("rows");
    body.replaceChildren();
    for (const row of task.tables[current().table]) {
      const tr = body.insertRow();
      const box = document.createElement("input");
      box.type = "checkbox";
      box.value = row.id;
      box.checked = Boolean(saved?.citations.includes(row.id));
      box.setAttribute("aria-label", t("cite") + " " + row.id);
      box.onchange = edit;
      tr.insertCell().append(box);
      for (const [field, value] of [["code", row.id], ["label", row.label]]) {
        const button = document.createElement("button");
        button.title = t("fill");
        button.textContent = value;
        button.dir = "auto";
        button.onclick = () => {
          byId(field).value = value;
          edit();
          byId(field).focus();
        };
        tr.insertCell().append(button);
      }
      tr.insertCell().textContent = row.value + " " + row.unit;
    }
    body.closest(".scroll").scrollTop = 0;
  }

  function option(pos) {
    const entry = entries.get(cases[pos].id);
    const sign = !entry ? "" : inputs.concern(entry.status) ? " !" : " ✓";
    jump.options[pos].textContent = String(pos + 1) + sign;
  }

  function open(pos, message = "", focus = true) {
    index = pos;
    dirty = false;
    feedback = message;
    const item = current();
    const saved = entries.get(item.id);
    jump.value = String(pos);
    set("text", item.question);
    byId("text").lang = item.lang;
    set("locale", item.lang.toUpperCase());
    set("doc", item.doc);
    choice.value = saved?.status || "";
    byId("code").value = saved?.code || "";
    byId("label").value = saved?.label || "";
    drawTable(saved);
    update();
    if (focus) {
      byId("text").focus({preventScroll: true});
      byId("text").scrollIntoView({block: "start"});
    }
  }

  function pending() {
    for (let n = 1; n <= total; n++) {
      const pos = (index + n) % total;
      if (!entries.has(cases[pos].id)) return pos;
    }
    return index;
  }

  function record() {
    const status = choice.value;
    const flag = inputs.concern(status);
    const {id, prompt_sha256} = current();
    const entry = {id, prompt_sha256, status, code: flag ? null : byId("code").value,
      label: flag ? null : byId("label").value, citations: flag ? [] : selected()};
    feedback = inputs.error(entry);
    if (feedback) {
      update();
      const focus = {needCode: "code", needLabel: "label", needDecision: "decision"};
      if (feedback === "needRows") (boxes().find(box => box.checked) || boxes()[0]).focus();
      else byId(focus[feedback] || "decision").focus();
      return;
    }
    entries.set(id, entry);
    unsaved = true;
    notice = full() ? "complete" : "unsaved";
    hideText();
    option(index);
    open(pending(), full() ? "complete" : "saved", !full());
    if (full()) byId("download").focus();
  }

  function exportFile(download) {
    if (dirty || loading || !entries.size) return;
    try {
      if (!download) {
        if (byId("fallback").hidden) {
          byId("json").value = inputs.save(entries);
          byId("fallback").hidden = false;
          byId("json").select();
        } else hideText();
      } else {
        const blob = new Blob([inputs.save(entries)], {type: "application/json"});
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = "review-" + task.requests_sha256.slice(0, 12) + "-" + entries.size + ".json";
        document.body.append(link);
        try {
          link.click();
          notice = "requested";
          unsaved = false;
        } finally {
          link.remove();
          setTimeout(() => URL.revokeObjectURL(url), 30000);
        }
      }
    } catch (issue) {
      notice = issue.message === "tooLarge" ? "tooLarge" : "manual";
    }
    update();
  }

  async function restore(file) {
    if (!file || loading || dirty || entries.size) return;
    loading = true;
    update();
    try {
      if (file.size > inputs.maxBytes) throw new Error("tooLarge");
      const data = await file.arrayBuffer();
      const raw = new TextDecoder("utf-8", {fatal: true}).decode(data);
      const restored = inputs.load(raw);
      entries = restored;
      cases.forEach((_, i) => option(i));
      const first = cases.findIndex(item => !entries.has(item.id));
      open(first === -1 ? 0 : first, "loaded");
      notice = "loaded";
    } catch (issue) {
      notice = issue.message === "tooLarge" ? "tooLarge" : "badFile";
    } finally {
      loading = false;
      byId("file").value = "";
      update();
    }
  }

  progress.max = total;
  cases.forEach((_, i) => jump.add(new Option(String(i + 1), String(i))));
  set("digest", task.requests_sha256);
  byId("practice").hidden = document.documentElement.dataset.practice !== "1";
  if (task.credit) {
    set("credit", task.credit);
    byId("credit").hidden = false;
  }
  for (const id of ["en", "cs"]) byId(id).onclick = () => {
    lang = id;
    translate();
    update();
  };
  byId("prev").onclick = () => open(index - 1);
  byId("next").onclick = () => open(index + 1);
  byId("pending").onclick = () => open(pending());
  jump.onchange = () => open(Number(jump.value));
  choice.onchange = edit;
  for (const field of ["code", "label"]) byId(field).oninput = edit;
  byId("discard").onclick = () => open(index);
  byId("save").onclick = record;
  byId("download").onclick = () => exportFile(true);
  byId("show").onclick = () => exportFile(false);
  byId("resume").onclick = () => byId("file").click();
  byId("file").onchange = event => restore(event.target.files[0]);
  window.addEventListener("beforeunload", event => {
    if (dirty || unsaved) {
      event.preventDefault();
      event.returnValue = true;
    }
  });
  translate();
  open(0, "", false);
})();
