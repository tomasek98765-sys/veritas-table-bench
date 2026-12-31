/* Build print and share documents exclusively from projections of verified results. */
"use strict";
globalThis.VeritasShare=(()=>{
  const {byId,t,el,save,code}=Studio;
  const registry=new WeakMap();
  const status=["pass","fail","incomplete","blocked"];
  const caption=d=>t("report_grade",{passed:d.counts.pass,total:d.total,graded:d.scored});
  const first=r=>r.first?t(r.first)+" · "+t("at",{n:r.step}):"—";
  const style=`body{margin:4vw auto;max-width:62rem;padding:1rem;font:16px/1.5 system-ui;color:#172a2d}
h1{line-height:1.2}small,b{color:#086756}.fail{color:#a43422}.incomplete,.blocked{color:#824d0a}
table{width:100%;border-collapse:collapse;text-align:start}thead{background:#e8f4ef}
th,td{text-align:start;overflow-wrap:anywhere;padding:.6rem;border-bottom:1px solid #cad7d6}
@media print{body{margin:0;padding:0;font-size:10pt}tr{break-inside:avoid}td,th{padding:.35rem}}`;
  function sheet(report) {
    const out=el("article",{class:"safe-sheet",lang:code(),dir:document.documentElement.dir},
      el("small",{},"Veritas Studio · "+t("report_title")));
    if(!report){
      out.append(el("p",{},t("report_empty")));
      return out;
    }
    const pair=report.schema==="veritas-comparison-summary-v1", row=pair?report.left.rows[0]:report.rows[0];
    const verdict=r=>el("td",{},el("b",{class:r.status},t(r.status)),el("br"),first(r));
    const cols=pair?[t("report_case"),"A","B"]:[t("report_case"),t("report_origin"),t("status"),t("first")];
    const body=el("tbody");
    out.append(el("h1",{},pair?t("compare_title_"+report.axis):caption(report)));
    if(pair) {
      out.append(el("p",{},t(row.origin)+" · "+t("replay")+" · "+t("compare_total")),
        el("p",{},el("b",{},"A · "),caption(report.left),el("br"),el("b",{},"B · "),caption(report.right)),
        el("p",{},Object.entries(report.paired).map(([k,n])=>t("compare_"+k)+" "+n).join(" · ")));
      for(const [i,left] of report.left.rows.entries()){
        body.append(el("tr",{},el("th",{scope:"row"},i+1),verdict(left),verdict(report.right.rows[i])));
      }
    } else {
      out.append(el("p",{},status.map(k=>t(k)+" "+report.counts[k]).join(" · ")));
      for(const r of report.rows)body.append(el("tr",{},el("th",{scope:"row"},r.index),
        el("td",{},t(r.origin)+" · "+t(r.mode)),el("td",{},el("b",{class:r.status},t(r.status))),
        el("td",{},first(r))));
    }
    out.append(el("table",{},el("thead",{},el("tr",{},cols.map(label=>el("th",{scope:"col"},label)))),body),
      el("p",{},t("report_hidden")));
    return out;
  }
  function html(report) {
    const root=el("html",{lang:code(),dir:document.documentElement.dir},el("head",{},
      el("meta",{charset:"utf-8"}),el("meta",{name:"viewport",content:"width=device-width, initial-scale=1"}),
      el("meta",{"http-equiv":"Content-Security-Policy",content:"default-src 'none'; style-src 'unsafe-inline'"}),
      el("title",{},"Veritas Studio · "+t("report_title")),el("style",{},style)),
      el("body",{},el("main",{},sheet(report))));
    save("Veritas-report.html","<!doctype html>\n"+root.outerHTML+"\n","text/html;charset=utf-8");
  }
  function download(report) {
    save("Veritas-summary.json",JSON.stringify(report,null,2)+"\n");
  }
  function menu(report,items,help) {
    const pub=report?[
      ["share",t("share")+" · JSON",()=>download(report)],
      ["share-html",t("report_html"),()=>html(report)],
      ["share-print",t("report_print"),()=>window.print()]
    ]:[];
    const box=Studio.menu("exports",t("export"),[...pub,...items],help);
    registry.set(box,report);
    return box;
  }
  function clear(){byId("safe-print")?.remove();}
  window.addEventListener("beforeprint",()=>{
    clear();
    document.body.append(el("div",{id:"safe-print"},sheet(registry.get(byId("exports")))));
  });
  window.addEventListener("afterprint",clear);
  return Object.freeze({menu,caption,download});
})();
