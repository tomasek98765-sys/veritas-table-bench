"use strict";
// Data from the CSV dialog is kept separate from the loaded suite until the
// complete report and its reader packet are ready to display.
(() => {
  const words = {
    cs:{
      ui:{
        builderTitle:"Vytvoř test z CSV", csvLabel:"Vyber jednu nebo více tabulek",
        buildNotice:"Soubory zůstanou v tomto prohlížeči. Po obnovení stránky se přidané sady i odpovědi ztratí. Původní soubory si ponech.",
        csvSample:"Vyzkoušet vzor", csvLimit:"Až 20 souborů, celkem 2 MiB a 5 000 otázek. Všechny soubory musí používat stejný formát.",
        delimiterLabel:"Oddělovač sloupců", sepComma:"Čárka", sepSemi:"Středník", sepTab:"Tabulátor",
        encodingLabel:"Kódování", decimalLabel:"Desetinná čísla", mapTitle:"Vyber čtyři sloupce",
        idColumn:"ID", labelColumn:"Název", valueColumn:"Hodnota", unitColumn:"Jednotka",
        mappingNote:"Ostatní sloupce se do sady ani do zadání nepřenesou. Zkontroluj výběr u všech souborů.",
        previewTitle:"Náhled vybraných dat", suiteLabel:"Název sady", buildLangLabel:"Jazyk otázek",
        buildPaired:"CS + EN · párovat vše",
        trackLabel:"Zadání", buildText:"Otázka a tabulka", buildStructured:"Navíc ID a název",
        buildSubmit:"Vytvořit sadu", buildCancel:"Zrušit"
      },
      own:"Moje sada", close:"Zavřít tvorbu sady", row:"Řádek", choose:"Vyber sloupec",
      rows:"Řádky", questions:"Otázky", sources:"Tabulky", up:"Přesunout výš", down:"Přesunout níž",
      paired:"Dvojice CS / EN",shared:"Shodné kódy a názvy i u chybějících údajů.",
      loading:"Načítám tabulky…", creating:"Připravuji otázky a zadání…",
      sampleName:"Vzorový ceník bez vlastního souboru", note:"Místní sada z CSV. Pravidla čtou přesnou šablonu otázky. Přes tlačítko Vlastní odpovědi stáhneš zadání a vyhodnotíš další běh.",
      structured:"Místní sada z CSV. Pravidla využívají zadané ID a název. Zadání včetně obou údajů najdeš pod tlačítkem Vlastní odpovědi.",
      errors:{
        encoding:"Soubor se nepodařilo přečíst. Zkontroluj kódování.",
        separator:"Nenašel jsem čtyři sloupce. Zkontroluj oddělovač.",
        header:"První řádek musí obsahovat různé neprázdné názvy sloupců bez krajních mezer.",
        quotes:"Chybné uvozovky. Uvnitř uzavřeného pole zdvoj uvozovky.",
        short:"Každá tabulka musí mít alespoň dva datové řádky.",
        width:"Počet sloupců se liší od záhlaví. Očekávám",
        mapping:"Vyber čtyři různé sloupce.",
        absent:"V této tabulce chybí vybraný sloupec",
        field:"Vybraná pole musí být vyplněná a bez krajních mezer nebo řídicích znaků.",
        label:"Název v tabulce nemůže obsahovat dvojité uvozovky.",
        duplicateId:"Stejné ID už má řádek", duplicateLabel:"Stejný název už má řádek",
        comma:"Hodnota obsahuje tečku. Zkontroluj desetinný oddělovač.",
        decimal:"Neplatná hodnota. Zkontroluj desetinný oddělovač, vynech oddělovače tisíců i nuly před číslem.",
        large:"Sada překračuje limity prohlížeče. Zmenši soubor, zvol jeden jazyk nebo použij Python.",
        name:"Zadej jedinečný název bez krajních mezer.", crypto:"V tomto prohlížeči není dostupný výpočet SHA-256. Použij Python.",
        failure:"Sadu se nepodařilo připravit. Zkontroluj vstup příkazem veritas build."
      }
    },
    en:{
      ui:{
        builderTitle:"Build a test from CSV", csvLabel:"Choose one or more tables",
        buildNotice:"Your files stay in this browser. Reloading clears added suites and answers. Keep your original files.",
        csvSample:"Try an example", csvLimit:"Up to 20 files, 2 MiB in total and 5,000 questions. Use the same format for every file.",
        delimiterLabel:"Column separator", sepComma:"Comma", sepSemi:"Semicolon", sepTab:"Tab",
        encodingLabel:"Encoding", decimalLabel:"Decimals", mapTitle:"Select four columns",
        idColumn:"ID", labelColumn:"Label", valueColumn:"Value", unitColumn:"Unit",
        mappingNote:"All other columns are left out of the suite and task packet. Check each file before continuing.",
        previewTitle:"Selected data preview", suiteLabel:"Suite name", buildLangLabel:"Question language",
        buildPaired:"CS + EN · pair all",
        trackLabel:"Task", buildText:"Question and table", buildStructured:"Include ID and label",
        buildSubmit:"Create suite", buildCancel:"Cancel"
      },
      own:"My suite", close:"Close CSV builder", row:"Row", choose:"Choose column",
      rows:"Rows", questions:"Questions", sources:"Tables", up:"Move up", down:"Move down",
      paired:"CS / EN pairs",shared:"Both languages use the same missing IDs and labels.",
      loading:"Reading tables…", creating:"Preparing questions and task packet…",
      sampleName:"Built-in example price list", note:"Local CSV suite. The rules parse the fixed question template. Choose Test your answers to download the task or score another run.",
      structured:"Local CSV suite. The rules use the supplied ID and label. Choose Test your answers to get the task with both fields included.",
      errors:{
        encoding:"Cannot read the file. Check its encoding.",
        separator:"Fewer than four columns found. Check the separator.",
        header:"Use distinct, nonempty column names with no surrounding spaces in the first row.",
        quotes:"Invalid CSV quoting. Escape a quotation mark inside a quoted field by doubling it.",
        short:"Each table needs at least two data rows.",
        width:"This record has a different width from the header. Expected columns",
        mapping:"Select four different columns.", absent:"Selected column missing from this table",
        field:"Selected fields must be nonempty and free of surrounding spaces or control characters.",
        label:"Labels cannot contain double quotation marks.",
        duplicateId:"ID repeats row", duplicateLabel:"Label repeats row",
        comma:"A value contains a dot. Check the decimal separator.",
        decimal:"Invalid value. Check the decimal separator, leading zeros and thousands separators.",
        large:"This suite exceeds the browser limits. Use a smaller file, select one language or use Python.",
        name:"Enter a unique suite name without surrounding spaces.", crypto:"This browser cannot compute SHA-256 here. Use Python.",
        failure:"Could not create the suite. Check the input with veritas build."
      }
    }
  };
  const maps = ["mapId","mapLabel","mapValue","mapUnit"];
  const csv = VeritasCSV, dialog = $("builder");
  let w, sources=[], parsed=[], tables=[], generation=0;

  function fail(error,file) {
    const parts = [file && file.name, error.row && w.row+" "+error.row, w.errors[error.code] || w.errors.failure,error.detail];
    $("buildStatus").textContent=parts.filter(Boolean).join(" · ");
    $("buildStatus").hidden=false;
    $("buildSubmit").disabled=true;
    $("buildCount").textContent="";
  }

  function discard() {
    generation++;
    tables=[];
    $("buildStatus").hidden=true;
    $("buildStatus").textContent="";
    $("csvPreview").hidden=true;
    $("buildCount").textContent="";
    $("buildSubmit").disabled=true;
  }

  function validate() {
    discard();
    if (!parsed.length) return;
    let at = 0;
    try {
      const columns = maps.map(id=>$(id).value);
      const selected = parsed.map((source,i)=>{
        at=i;
        return csv.select(source,columns,$("csvDecimal").value==="comma");
      });
      const total = selected.reduce((n,rows)=>n+rows.length,0);
      const paired=$("buildLang").value==="paired";
      const count = total*($("buildLang").value==="both" || paired ? 6 : 3);
      if (count>5000) throw new csv.Problem("large");
      const heads = [w.ui.idColumn,w.ui.labelColumn,w.ui.valueColumn,w.ui.unitColumn];
      setContent("previewHead",...heads.map(title=>el("th","",title)));
      const preview=[];
      selected.forEach((rows,i)=>{
        if (selected.length>1) {
          const tr=el("tr"), th=el("th","",csv.docName(selected.length,i)+" · "+w.rows+" "+rows.length);
          th.colSpan=4;
          tr.append(th);
          preview.push(tr);
        }
        for (const row of rows.slice(0,selected.length>1 ? 1 : 3)) {
          const tr=el("tr");
          for (const field of csv.fields) tr.append(el("td","",row[field]));
          preview.push(tr);
        }
      });
      setContent("previewRows",...preview);
      $("csvPreview").hidden=false;
      const name=$("suiteName").value;
      if (!VeritasScore.printable(name) || suites.some(s=>s.title===name || s.title_en===name))
        return fail(new csv.Problem("name"));
      const counts=[w.sources+" "+selected.length,w.rows+" "+total,w.questions+" "+count];
      if (paired) counts.push(w.paired+" "+count/2+". "+w.shared);
      $("buildCount").textContent=counts.join(" · ");
      tables=selected;
      $("buildSubmit").disabled=false;
    } catch (error) { fail(error,sources[at]); }
  }

  function fileList() {
    setContent("csvFiles",...sources.map((file,i)=>{
      const row = el("div");
      row.append(el("span","",csv.docName(sources.length,i)+" · "+file.name));
      for (const step of [-1,1]) {
        const to = i+step;
        if (to<0 || to>=sources.length) continue;
        const move = el("button","icon border",step===1 ? "↓" : "↑");
        move.setAttribute("aria-label",(step===1 ? w.down : w.up)+" · "+file.name);
        move.onclick=()=>{
          [sources[i],sources[to]]=[sources[to],sources[i]];
          return read(true);
        };
        row.append(move);
      }
      return row;
    }));
  }

  async function read(keepMapping=false) {
    const previous = keepMapping && parsed.length ? maps.map(id=>$(id).value) : null;
    discard();
    parsed=[];
    $("csvMapping").hidden=true;
    setContent("csvFiles");
    if (!sources.length) return;
    if (sources.length>20 || sources.reduce((n,f)=>n+f.size,0)>2*1024*1024)
      return fail(new csv.Problem("large"));
    fileList();
    const ticket=generation, next=[];
    $("buildCount").textContent=w.loading;
    for (const file of sources) {
      try {
        const buffer=await file.arrayBuffer();
        if (ticket!==generation || !dialog.open) return;
        next.push(csv.parse(csv.decode(buffer,$("csvEncoding").value),$("csvSep").value));
      } catch (error) {
        if (ticket===generation) fail(error,file);
        return;
      }
    }
    parsed=next;
    const {header}=parsed[0];
    const choices=[["",w.choose],...header.map(s=>[s,s])];
    const defaults=[csv.fields,["Kód","Název","Cena","Měna"]].find(set=>set.every(h=>header.includes(h)));
    const selected=previous || defaults || [];
    maps.forEach((id,i)=>options(id,choices,header.includes(selected[i]) ? selected[i] : ""));
    $("csvMapping").hidden=false;
    validate();
  }

  function clear() {
    discard();
    $("csvFile").value="";
    $("suiteName").value="";
    sources=[];
    parsed=[];
    setContent("csvFiles");
    setContent("previewRows");
    for (const id of maps) setContent(id);
    $("csvMapping").hidden=true;
  }

  $("openBuilder").onclick=()=>{
    clear();
    w=words[lang];
    for (const [id,label] of Object.entries(w.ui)) $(id).textContent=label;
    $("builderClose").setAttribute("aria-label",w.close);
    let n=1;
    while (suites.some(s=>s.title===w.own+" "+n || s.title_en===w.own+" "+n)) n++;
    $("suiteName").value=w.own+" "+n;
    $("csvSep").value="comma";
    $("csvDecimal").value="dot";
    $("csvEncoding").value="utf-8";
    $("buildLang").value="both";
    $("buildTrack").value="text";
    dialog.showModal();
    dialog.scrollTop=0;
  };
  $("buildCancel").onclick=$("builderClose").onclick=()=>dialog.close();
  dialog.onclose=()=>{if (!dialog.open) clear();};
  $("csvFile").onchange=()=>{
    sources=Array.from($("csvFile").files);
    return read();
  };
  $("csvSample").onclick=()=>{
    $("csvFile").value="";
    $("csvSep").value="semicolon";
    $("csvDecimal").value="comma";
    $("csvEncoding").value="utf-8";
    const text='Kód;Název;Měna;Cena;Poznámka\n001;Start;Kč;490,00;A\n002;Plus;Kč;690,00;B\n003;Start Mini;Kč;349,50;C\n';
    const bytes=new TextEncoder().encode(text);
    sources=[{name:w.sampleName,size:bytes.length,arrayBuffer:async()=>bytes.buffer}];
    return read();
  };
  for (const id of ["csvSep","csvEncoding"]) $(id).onchange=()=>read();
  const edited=()=>{if (parsed.length) validate();};
  for (const id of ["csvDecimal","buildLang","buildTrack",...maps]) $(id).onchange=edited;
  $("suiteName").oninput=edited;
  $("buildSubmit").onclick=async()=>{
    if (!tables.length || $("buildSubmit").disabled) return;
    const ticket=++generation, name=$("suiteName").value;
    const track=$("buildTrack").value, questionLang=$("buildLang").value;
    $("buildSubmit").disabled=true;
    $("buildCount").textContent=w.creating;
    try {
      const {report,index}=await VeritasBuild.build(tables,questionLang,track,suites[0].version);
      if (ticket!==generation || !dialog.open) return;
      const guide=$(track==="text" ? "textGuide" : "structuredGuide").textContent;
      const zip=VeritasPacket.reader(report,guide);
      report.title=name;
      const note=track==="text" ? "note" : "structured";
      report.note=words.cs[note];
      report.note_en=words.en[note];
      localPackets.set(report,zip);
      scopeIndex[suites.length]=index;
      suites.push(report);
      dialog.close();
      language(lang);
      choose(report);
      focusSuite();
    } catch (error) {
      if (ticket===generation && dialog.open) fail(error);
    }
  };
})();
