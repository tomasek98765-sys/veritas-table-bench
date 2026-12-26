"use strict";
(() => {
  const ui={
    cs:{
      labels:{
        filesTitle:"Uložit a otevřít sadu",saveFile:"Uložit celou sadu v JSON",
        privateNotice:"Soubor obsahuje tabulky, řešení a odpovědi z dokončených běhů v čitelné podobě. Uchovej ho pro sebe. Rozpracovaný test přes chat ulož zvlášť ve Vlastních odpovědích.",
        loadTitle:"Otevřít uložené výsledky",fileLabel:"Soubor s výsledky",
        loadNote:"Vyber celý report.json z Pythonu nebo uloženou sadu do 32 MiB. Po kontrole otázek a přepočtu odpovědí se otevře nová sada.",
        loadFile:"Ověřit a otevřít",filesCancel:"Zrušit"
      },
      close:"Zavřít práci se soubory",working:"Ověřuji data a přepočítávám výsledky…",
      opened:"Obnovená sada",runs:"Běhy",
      note:"Odpovědi ze souboru byly znovu vyhodnoceny. Názvy běhů pocházejí ze souboru.",
      errors:{
        json:"Očekávám platný JSON v kódování UTF-8.",duplicate:"Soubor obsahuje opakovaný klíč JSON.",
        version:"Chybí podporovaná verze přehledu.",metadata:"Neplatný zdroj nebo typ zadání.",
        full:"Očekávám úplný přehled s tabulkami, otázkami a běhy. Samotné souhrny nestačí.",
        original:"Otevři přehled s původní sadou nebo použij veritas restore s volbou --suite.",
        evidence:"Tabulky, otázky nebo klíč neodpovídají původní sadě.",
        names:"Názvy běhů musí být různé a neprázdné.",runs:"Chybí odpovědi nebo mají neplatný formát.",
        large:"Pro soubory přes 32 MiB nebo rozsáhlé vlastní sady použij v Pythonu veritas restore.",
        crypto:"Tvorba sady potřebuje podporu SHA-256 v prohlížeči. Můžeš také použít veritas restore.",
        error:"Soubor nelze zpracovat. Ověř ho příkazem veritas restore."
      }
    },
    en:{
      labels:{
        filesTitle:"Save and open a suite",saveFile:"Save full suite as JSON",
        privateNotice:"This readable file contains the tables, key and completed runs. Keep it private. Save unfinished chat replies separately in Test your answers.",
        loadTitle:"Open saved results",fileLabel:"Results file",
        loadNote:"Select a full report.json from Python or a saved suite up to 32 MiB. A new suite opens after verification and rescoring.",
        loadFile:"Verify and open",filesCancel:"Cancel"
      },
      close:"Close file dialog",working:"Checking data and rescoring predictions…",
      opened:"Restored suite",runs:"Runs",
      note:"The imported answers were scored again. Run names come from the file.",
      errors:{
        json:"Expected valid UTF-8 JSON.",duplicate:"The file contains a duplicate JSON key.",
        version:"Missing or unsupported report version.",metadata:"Invalid source or task track.",
        full:"Select a full report with tables, questions and runs. A summary is insufficient.",
        original:"Open a page containing the original suite or use veritas restore with --suite.",
        evidence:"The tables, cases or key do not match the original suite.",
        names:"Run names must be distinct and nonempty.",runs:"One or more predictions are missing or invalid.",
        large:"For reports over 32 MiB or large custom suites, use veritas restore in Python.",
        crypto:"Regenerating this suite requires browser SHA-256 support. You can also use veritas restore.",
        error:"Cannot process this file. Check it with veritas restore."
      }
    }
  };
  const dialog=$("files"), file=$("reportFile"), load=$("loadFile");
  const limit=32*1024*1024;
  let ticket=0,w;
  function resetFile() {
    ticket++;
    $("fileError").hidden=true;
    $("fileError").textContent="";
    $("fileProgress").textContent="";
    load.disabled=!file.files || !file.files.length;
  }
  function error(code) {
    $("fileError").textContent=w.errors[code] || w.errors.error;
    $("fileError").hidden=false;
    $("fileProgress").textContent="";
    load.disabled=!file.files || !file.files.length;
  }
  $("openFiles").onclick=()=>{
    w=ui[lang];
    for (const [id,label] of Object.entries(w.labels)) $(id).textContent=label;
    $("filesClose").setAttribute("aria-label",w.close);
    $("filesScope").textContent=[label(data,"title") || t.suite+" "+(suites.indexOf(data)+1),
      t.ui.questionsTitle+" "+cases.length,w.runs+" "+runs.length].join(" · ");
    file.value="";
    resetFile();
    dialog.showModal();
    dialog.scrollTop=0;
  };
  file.onchange=resetFile;
  $("filesClose").onclick=$("filesCancel").onclick=()=>dialog.close();
  dialog.onclose=()=>{
    if (dialog.open) return;
    file.value="";
    resetFile();
  };
  $("saveFile").onclick=()=>{
    try {
      const selection={run:runs.indexOf(run),base:runs.indexOf(base),id:current ? current.id : null};
      const archive=VeritasArchive.save(data,selection);
      const text=JSON.stringify(archive)+"\n";
      if (new TextEncoder().encode(text).length>limit) $("fileProgress").textContent=w.errors.large;
      saveLocal("veritas-private-"+archive.suite_sha256.slice(0,12)+".json",text,"application/json");
    } catch { error("error"); }
  };
  load.onclick=async()=>{
    const source=file.files && file.files[0];
    if (!source || load.disabled) return;
    if (source.size>limit) return error("large");
    const id=++ticket;
    load.disabled=true;
    $("fileError").hidden=true;
    $("fileProgress").textContent=w.working;
    let text;
    try {
      text=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(await source.arrayBuffer());
    } catch {
      if (ticket===id) error("json");
      return;
    }
    if (ticket!==id || !dialog.open) return;
    try {
      const versions=$("scopeData").getAttribute("data-versions").split(",");
      const {report,index,title,selection}=await VeritasArchive.open(text,suites,versions);
      if (ticket!==id || !dialog.open) return;
      if (report.source==="csv" && report.track!=="external" && report.cases.length<=5000) {
        const guide=$(report.track==="text" ? "textGuide" : "structuredGuide").textContent;
        try { localPackets.set(report,VeritasPacket.reader(report,guide)); }
        catch (e) { if (e.code!=="large") throw e; }
      }
      const root=title || w.opened;
      let name=root,n=1;
      while (suites.some(s=>s.title===name || s.title_en===name))
        name=Array.from(root).slice(0,52).join("")+" ("+(++n)+")";
      report.title=name;
      report.note=ui.cs.note;
      report.note_en=ui.en.note;
      scopeIndex[suites.length]=index;
      suites.push(report);
      dialog.close();
      language(lang);
      choose(report);
      run=runs[selection.run];
      base=runs[selection.base];
      current=cases.find(c=>c.id===selection.id) || cases.find(c=>!run.items[c.id].passed) || cases[0];
      setup();
      reset();
      focusSuite();
    } catch (e) {
      if (ticket===id && dialog.open) error(e.code);
    }
  };
})();

// Offline start links open a blank dialog once. A fragment can never supply data or a path.
if (typeof location !== "undefined") {
  const entry = /^#(csv|saved)-(cs|en)$/.exec(location.hash);
  if (entry) {
    language(entry[2]);
    $(entry[1] === "csv" ? "openBuilder" : "openFiles").onclick();
  }
}
