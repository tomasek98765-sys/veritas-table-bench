/* Private development pilot. The only score inputs are the original three first trials. */
"use strict";
globalThis.VeritasBenchmark=(()=>{
  const {el,btn,t,code,icon,saveJSON,save,menu,register,select,render}=Studio;
  const {digest,check,TABLE}=VeritasFile;
  const R=VeritasReview, D=VeritasCompare, p=VData.pilot;
  const arms=["small","large","reminder"], cases=p.tasks;
  const domains=[...new Set(cases.map(row=>row.item.domain))];
  const example=cases.findIndex(row=>row.item.task.id==="cite-04");
  const studies={};
  let index=example, analysis;
  for(const [axis,other] of [["model","large"],["instruction","reminder"]]){
    const data={schema:D.schema,cases:cases.map(({item,runs})=>({
      task:item.task,left:[runs.small],right:[runs[other]]
    }))};
    studies[axis]=data;
    R.add(axis,data);
  }
  async function stats(){
    check(await digest(p)===VData.pilot_sha256);
    const [model,instruction]=await Promise.all(Object.values(studies).map(R.verified));
    check(model.axis==="model"&&instruction.axis==="instruction"&&
          model.repeats===1&&instruction.repeats===1&&model.total===30&&domains.length===5&&example!==-1);
    const numeric=[];
    for(const [i,{item}] of cases.entries()){
      if(item.task.rules===TABLE&&(await VeritasTable.derive(item.task)).status==="answer")numeric.push(i);
    }
    const rows=[model.left,model.right,instruction.right];
    return rows.map((s,i)=>{
      const trials=cases.map(row=>row.runs[arms[i]]);
      const invalid=trials.filter(v=>v.reason==="invalid_reply").length;
      const correct=numeric.filter(j=>{
        const r=trials[j].result;
        return r.value_ok&&r.unit_ok;
      });
      const bad=correct.filter(j=>{
        const r=trials[j].result;
        return r.citations_ok===false;
      });
      const pass=rows=>rows.filter(j=>s.rows[j].status==="pass").length;
      const groups=domains.map(d=>{
        const ids=cases.map((_,j)=>j).filter(j=>cases[j].item.domain===d);
        return [pass(ids),ids.length];
      });
      return {pass:s.counts.pass,n:s.total,wilson:s.wilson95_bp,invalid,correct:correct.length,bad:bad.length,numeric:numeric.length,groups};
    });
  }
  function downloads(){
    return [
      ["pilot-save",t("bench_capture"),()=>saveJSON("Veritas-pilot.json",p)],
      ["pilot-credit",t("bench_attribution"),()=>save("CREDIT.txt",p.credit,"text/plain;charset=utf-8")]
    ];
  }
  const short=i=>String(i+1);
  const label=i=>el("bdi",{dir:"ltr"},i===1?"Qwen2.5 · 1.5B":"Qwen2.5 · 0.5B");
  const hint=i=>t(i===2?"bench_reminder":"compare_base");
  const frac=(v,n)=>el("bdi",{dir:"ltr"},v+" / "+n);
  const number=point=>(point/100).toLocaleString(code(),{maximumFractionDigits:1})+"%";
  function overview(result){
    const cards=result.map(({pass,n,wilson},i)=>el("div",{class:"pilot-card"},
      el("div",{class:"score-model"},el("strong",{},short(i)),label(i),el("span",{},hint(i))),
      el("div",{class:"score-value",id:"pilot-"+arms[i]},el("strong",{},frac(pass,n)),t("pass")),
      el("progress",{value:pass,max:n,"aria-label":t("pass")+" · "+short(i)}),
      el("p",{class:"caption"},t("compare_interval")+" · ",el("bdi",{},wilson.map(number).join(" – ")))));
    return el("section",{class:"panel pilot-scores"},
      el("div",{class:"panel-head"},el("h2",{},icon("bars"),t("bench_scale")),
        menu("exports",t("export"),downloads(),t("bench_credit"))),
      el("div",{class:"pilot-cards"},cards),el("p",{class:"pilot-caption"},t("bench_limits")));
  }
  function breakdown(result){
    const rows=domains.map((d,i)=>[t("bench_"+d),...result.map(v=>frac(...v.groups[i]))]);
    rows.push([t("bench_good_value"),...result.map(v=>frac(v.correct,v.numeric))]);
    rows.push([el("div",{},t("bench_wrong_source"),el("p",{class:"caption"},t("bench_numeric"))),
      ...result.map(v=>frac(v.bad,v.numeric))]);
    rows.push([t("bench_invalid"),...result.map(v=>frac(v.invalid,v.n))]);
    return el("section",{class:"panel pilot-domains"},
      el("table",{},el("thead",{},el("tr",{},el("th",{scope:"col"},t("bench_domain")),
        arms.map((_,i)=>el("th",{scope:"col"},short(i),el("span",{class:"sr"}," · ",label(i),hint(i)))))),
        el("tbody",{},rows.map(([name,...counts],j)=>el("tr",{class:j>=domains.length?"diagnostic":""},
          el("th",{scope:"row"},name),counts.map(v=>el("td",{},v)))))),
      el("p",{class:"pilot-caption"},t("bench_explain")));
  }
  function explore(){
    const options=cases.map(({item},i)=>[String(i),item.task.id+" · "+t("bench_"+item.domain)]);
    return el("div",{class:"explore-work"},
      el("section",{class:"panel explore-panel"},
        el("h2",{},icon("compare"),t("bench_drill")),
        select("pilot-case",options,String(index),v=>{index=Number(v);render("pilot-case");},t("report_case")),
        ["model","instruction"].map((key,i)=>btn("pilot-"+key,"button subtle",
          [el("bdi",{dir:"ltr"},"1 / "+(i?"3":"2"))," · "+t("compare_title_"+key)],()=>R.show(key,index),"next")),
        el("p",{class:"caption"},t("bench_check"))),
      el("div",{class:"panel pilot-note"},
        el("span",{class:"caption"},t("bench_source")),
        el("details",{class:"audit-more"},el("summary",{},t("bench_method")),
          el("pre",{tabindex:"0",dir:"ltr"},"plan.json · SHA-256\n"+p.plan_sha256+"\n\npilot.json · content SHA-256\n"+VData.pilot_sha256+"\n\n"+p.credit))));
  }
  async function page(){
    analysis??=stats();
    const result=await analysis;
    const id=cases[example].item.task.id;
    return [el("div",{class:"pilot-work"},
      el("section",{class:"panel pilot-lead"},
        el("div",{},el("span",{class:"overline"},t("bench_dev")),
          el("h1",{},t("bench_title")),el("p",{},t("bench_example"))),
        el("div",{class:"pilot-start"},
          btn("pilot-example","button primary",t("bench_open",{id}),()=>R.show("model",example),"next"),
          el("p",{class:"caption"},t("bench_episodes",{n:cases.length,runs:cases.length*arms.length})))),
      overview(result),el("div",{class:"pilot-layout"},breakdown(result),explore()))];
  }
  register("benchmark",{icon:"bars",render:()=>VeritasLibrary.view(page),foot:()=>t("bench_foot")});
  return Object.freeze({downloads});
})();
