// User-picked files stay in memory. All filenames below are generated locally.
const readerCopy = {
  cs: {
    own:"Můj běh", row:"Řádek", name:"Zadej samostatný název bez mezer na začátku a na konci.",
    exists:"Takový název už jeden běh má. Zvol jiný.",
    file:"Vyber soubor s odpověďmi.", size:"Odpovědi přesahují 16 MiB. Použij Python.",
    read:"Soubor nejde přečíst. Zkontroluj, zda je uložený jako UTF-8.",
    json:"Na každém řádku musí být jeden platný objekt JSON.",
    fields:"Každá odpověď musí mít právě pole id, status, value, unit a citations.",
    duplicateKey:"Jedno pole se v odpovědi opakuje.", id:"Chybné ID otázky.",
    status:"Zvol answer, conflict, unknown nebo abstain.",
    citations:"Citace musí být seznam různých textových ID řádků.",
    emptyCitations:"Pro unknown a abstain použij prázdné pole citations.",
    value:"Hodnota musí být desetinné číslo v uvozovkách, například „-2.50“.",
    unit:"Jednotka musí být neprázdný text.",
    nulls:"Hodnota a jednotka musí být null, pokud odpověď nemá status answer.",
    extra:"Toto ID do sady nepatří", duplicate:"Duplicitní ID", missing:"Počet chybějících odpovědí",
    failure:"Soubor se nepodařilo vyhodnotit. Zkontroluj ho příkazem veritas score.",
    track:{text:"Textové otázky",structured:"Včetně ID a názvu v poli query",external:"Externí vstup"}
  },
  en: {
    own:"My run", row:"Line", name:"Enter a printable name without surrounding spaces.",
    exists:"A run with that name already exists. Choose a different name.",
    file:"Select an answer file.", size:"The files exceed 16 MiB. Use the Python evaluator.",
    read:"Could not read the file. Check that the encoding is UTF-8.",
    json:"Each line must be one valid JSON object.",
    fields:"Each response must contain exactly id, status, value, unit and citations.",
    duplicateKey:"A field is repeated.", id:"Invalid case ID.",
    status:"Use answer, conflict, unknown or abstain.",
    citations:"Citations must be an array of distinct row ID strings.",
    emptyCitations:"Use an empty citations array for unknown and abstain.",
    value:"Enter a decimal string in quotes, for example “-2.50”.",
    unit:"The unit must be a nonempty string.",
    nulls:"Value and unit must be null for every status except answer.",
    extra:"Unexpected ID", duplicate:"Duplicate ID", missing:"Missing answers",
    failure:"Could not evaluate this file. Check it with veritas score.",
    track:{text:"Text questions",structured:"Includes the query field",external:"External input"}
  }
};

const localPackets = new WeakMap();
function packetBytes() {
  if (localPackets.has(data)) return localPackets.get(data);
  const values = $("packets").getAttribute("data-zips") || "";
  return values.split(",")[suites.indexOf(data)];
}

function saveLocal(name, content, type) {
  const link = el("a");
  link.href = URL.createObjectURL(new Blob([content],{type}));
  link.download = name;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(()=>URL.revokeObjectURL(link.href),30000);
}

function nameExists(name) {
  return runs.some(r=>r.name===name || r.name_en===name);
}

function readerError(code,line,detail,file) {
  const words = readerCopy[lang];
  const message = words[code] || words.failure;
  const prefix = (file ? file.name+" · " : "") + (line ? words.row+" "+line+" · " : "");
  $("readerStatus").textContent = prefix+message+(detail ? " · "+String(detail).slice(0,120) : "");
  $("readerStatus").hidden = false;
}

let readerTicket = 0;
function invalidateRead() {
  // A changed file or name invalidates the displayed error and any pending read.
  readerTicket++;
  $("readerSubmit").disabled = false;
  $("readerStatus").hidden = true;
  $("readerStatus").textContent = "";
}
$("readerName").oninput = $("readerFile").onchange = invalidateRead;
$("openReader").onclick = () => {
  invalidateRead();
  const words = readerCopy[lang], name = words.own;
  let index = 1;
  while (nameExists(name+" "+index)) index++;
  $("readerName").value = name+" "+index;
  $("readerFile").value = "";
  $("packetDownload").hidden = !packetBytes();
  $("chatOpen").hidden = data.source!=="csv" || !["text","structured"].includes(data.track);
  const scope = label(data,"title") || t.suite+" "+(suites.indexOf(data)+1);
  $("readerScope").textContent = [scope,t.ui.questionsTitle+" "+cases.length,words.track[data.track],
    data.source && data.source.toUpperCase()].filter(Boolean).join(" · ");
  $("reader").showModal();
};
$("readerClose").onclick = $("readerCancel").onclick = () => $("reader").close();
$("reader").onclose = () => {
  invalidateRead();
  $("readerFile").value = "";
};
$("packetDownload").onclick = () => {
  const zip = packetBytes();
  if (!zip) return;
  const bytes = typeof zip==="string" ? Uint8Array.from(atob(zip),c=>c.charCodeAt(0)) : zip;
  saveLocal("veritas-"+data.suite_sha256.slice(0,12)+"-"+data.track+".zip",bytes,"application/zip");
};
$("predictionDownload").onclick = () => {
  const text = cases.map(c=>JSON.stringify(run.items[c.id].prediction)).join("\n")+"\n";
  const tag = data.suite_sha256 ? data.suite_sha256.slice(0,12) : String(suites.indexOf(data)+1);
  saveLocal("veritas-"+tag+"-run-"+(runs.indexOf(run)+1)+".jsonl",text,"application/x-ndjson");
};
$("summaryDownload").onclick = () => {
  const text = JSON.stringify(VeritasScore.aggregate(data),null,2)+"\n";
  saveLocal("veritas-summary.json",text,"application/json");
};
$("languageDownload").onclick = () => {
  const text = JSON.stringify(VeritasLanguages.aggregate(data,aligned),null,2)+"\n";
  saveLocal("veritas-languages.json",text,"application/json");
};
$("readerSubmit").onclick = async () => {
  const name = $("readerName").value;
  if (!VeritasScore.printable(name)) return readerError("name");
  if (nameExists(name)) return readerError("exists");
  const files = Array.from($("readerFile").files);
  if (!files.length) return readerError("file");
  if (files.reduce((total,file)=>total+file.size,0)>16*1024*1024) return readerError("size");
  $("readerStatus").hidden = true;
  $("readerSubmit").disabled = true;
  const ticket = ++readerTicket;
  const parts = [];
  try {
    const decoder = new TextDecoder("utf-8",{fatal:true,ignoreBOM:true});
    for (const file of files) {
      parts.push(decoder.decode(await file.arrayBuffer()));
      if (ticket!==readerTicket || !$("reader").open) return;
    }
  } catch {
    if (ticket===readerTicket) {
      $("readerSubmit").disabled = false;
      readerError("read",0,"",files[parts.length]);
    }
    return;
  }
  if (ticket!==readerTicket || !$("reader").open) return;
  $("readerSubmit").disabled = false;
  let fresh;
  try {
    fresh = VeritasScore.score(cases,parts,name);
  } catch (error) {
    readerError(error.code,error.line,error.detail,files[error.part]);
    return;
  }
  addRun(fresh);
};

function addRun(fresh) {
  runs.push(fresh);
  run = fresh;
  current = cases.find(c=>newUnsafe(run.items[c.id],c)) ||
    cases.find(c=>!run.items[c.id].passed) || cases[0];
  expanded = false;
  rowsStart = 0;
  if ($("reader").open) $("reader").close();
  $("showList").setAttribute("aria-expanded",false);
  setup();
  reset();
  $("report").lastChild.focus();
}
