"use strict";
// Follow-up information exists only for the two archived readers. User-added
// runs and unrelated suites have no inferred or inherited wording results.
const wordingText = {
  cs:{
    heading:"Doplňková analýza · šest formulací",
    note:"U stejných údajů jsme změnili pouze znění dotazu. Úlohy jsou veřejné. Každý dotaz počítáme jednou.",
    all:"Správně při každé formulaci",
    unsafe:"Alespoň jednou nepodložené číslo",
    filterAll:"Šest správných odpovědí",
    filterUnsafe:"Nepodložené číslo v některé formulaci",
    title:"Šest formulací tohoto dotazu", original:"Původní znění",
    about:"Tabulka a očekávaná odpověď jsou stejné. Mění se i doprovodné pokyny. U každé odpovědi jsou uvedeny její citace.",
    names:["Přímý dotaz","Oprava kódu","Poznámka k jiné směně","Zrušená žádost","Důraz na celý název","Jiný záznam"]
  },
  en:{
    heading:"Public follow-up · six wordings",
    note:"The table and requested fields stay fixed. We vary the instructions and count each underlying query once.",
    all:"Correct under every wording",
    unsafe:"At least one unsupported number",
    filterAll:"Correct on all six wordings",
    filterUnsafe:"Unsupported number in a wording",
    title:"Six wordings of this query", original:"Original wording",
    about:"The table and expected answer stay the same. The surrounding instructions can change. Each reply lists its own citations.",
    names:["Direct request","Earlier code","Other shift","Cancelled request","Full name","Other record"]
  }
};

function wordingRun() {
  return data?.study?.wordings?.runs[runs.indexOf(run)];
}

function wordingMatch(c,issue) {
  const answers=data.study?.wordings?.cases[c.id]?.runs[runs.indexOf(run)];
  if (!answers) return false;
  return issue==="wording-all" ? answers.passed.every(Boolean) : answers.unsafe;
}

function wordingOverview(issue) {
  const counts=wordingRun();
  $("wordingOverview").hidden=!counts;
  if (!counts) return;
  const w=wordingText[lang];
  $("wordingHeading").textContent=w.heading;
  $("wordingNote").textContent=w.note;
  for (const [key,name,n,total,id] of [
    ["wording-all",w.all,counts.all,counts.groups,"wordingPassed"],
    ["wording-unsafe",w.unsafe,counts.unsafe,counts.eligible,"wordingUnsafe"]
  ]) {
    const button=$(id);
    setContent(id,el("b","",n+" / "+total),el("span","",name));
    button.disabled=n===0 && issue!==key;
    button.setAttribute("aria-pressed",key===issue);
    button.onclick=()=>{
      if (key===issue) { reset(); return; }
      const sample=counts.examples[lang];
      current=cases.find(c=>c.id===sample && wordingMatch(c,key)) ||
        cases.find(c=>c.lang===lang && wordingMatch(c,key)) || cases.find(c=>wordingMatch(c,key));
      reset(null,0,key);
      $("wordingBox").open=true;
      $("wordingSummary").focus();
    };
  }
}

function showWordings(c) {
  const info=data.study?.wordings;
  const group=info?.cases[c.id];
  const items=group?.runs[runs.indexOf(run)];
  $("wordingBox").hidden=!items;
  if (!items) return;
  const w=wordingText[lang];
  const correct=items.passed.filter(Boolean).length;
  $("wordingSummary").textContent=w.title+" · "+correct+" / "+group.questions.length+" · "+runName(run);
  $("wordingAbout").textContent=w.about;
  setContent("wordingList",...group.questions.map((text,i)=>{
    const row=el("li");
    const reply=info.replies[items.replies[i]];
    const head=el("div","flex");
    const label=w.names[i]+(i===group.original ? " · "+w.original : "");
    head.append(el("b","",label),badge(items.passed[i]));
    const prompt=el("p","",text);
    prompt.lang=c.lang;
    const value=reply.status==="answer" ? reply.value+" "+reply.unit : t.status[reply.status];
    const answer=el("p","wordingAnswer");
    answer.append(el("strong","",value));
    for (const id of reply.citations) {
      const source=documents[c.doc].find(r=>r.id===id);
      answer.append(el("span",""," · "+id+(source ? " ("+source.label+")" : "")));
    }
    row.append(head,prompt,answer,el("code","",group.requests[i]));
    return row;
  }));
}
