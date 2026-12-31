/* Staged local import. The live task survives all errors and cancellation. */
"use strict";
globalThis.VeritasCSV = (() => {
  const {check,MAX_BYTES}=VeritasFile;
  const {parseCSV,defaultMapping,project,FIELDS,LINKS}=VeritasSource;
  const {el,btn,select,t,icon,byId,render,flash}=Studio;
  const demoText="id,label,value,unit,group,notes\nP1,Aloe,490,CZK,A,Archived\nP2,Aloe,490,CZK,A,Current\nK8,Aloe XL,690,CZK,B,\nH7,Mint,,CZK,B,";
  const demoMap="id,key,label\nLA,A,North\nLB,B,South";
  let draft;
  const blank=()=>({text:"",sep:"",sheet:null,mapping:null,unit:"",comma:false,error:""});
  const sectionName=i=>i?"table_links":"csv_data";
  const field=(id,label,node)=>el("label",{class:"field",for:id},el("span",{},label),node);
  const title=(label,symbol)=>el("div",{class:"panel-head"},el("h2",{},icon(symbol),label));
  const open=()=>{draft=[blank()];};
  const close=()=>{draft=null;};
  const active=()=>Boolean(draft);
  function invalid(problem) {
    return el("div",{class:"validation",role:"alert"},icon("warning"),el("span",{},t(problem)));
  }
  function rawInput(i) {
    const s=draft[i],id="csv-"+i;
    const detect=async focus=>{
      s.sheet=null;s.mapping=null;s.error="";
      try {
        s.sheet=parseCSV(s.text,s.sep||null);
        s.mapping=defaultMapping(s.sheet,Boolean(i));
      } catch {s.error="csv_error";}
      await render(focus);
    };
    const picker=el("input",{id:id+"-file",type:"file",hidden:true,accept:".csv,.tsv,text/csv,text/tab-separated-values",
      onchange:async()=>{
        const f=picker.files[0];
        if(!f)return;
        try {
          check(f.size<=MAX_BYTES);
          const content=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(await f.arrayBuffer());
          if(draft?.[i]!==s)return;
          s.text=content;
          await detect(id+"-pick");
        } catch {flash(t("csv_limit"),true);}
        finally {picker.value="";}
      }});
    const area=el("textarea",{id,rows:5,dir:"auto",class:"csv-area",spellcheck:"false",autocomplete:"off",
      "aria-label":t(sectionName(i)),oninput:e=>{
        s.text=e.target.value;s.sheet=null;s.mapping=null;s.error="";
        byId(id+"-mapping")?.replaceChildren();
        byId(id+"-problem")?.replaceChildren();
        preview();
      }},s.text);
    return el("section",{class:"panel"},
      el("div",{class:"panel-head"},el("h2",{},icon("table"),t(sectionName(i))),
        el("div",{class:"tools"},picker,
          btn(id+"-pick","button subtle",t("csv_file"),()=>picker.click(),"open"),
          btn(id+"-sample","button subtle",t("csv_sample"),async()=>{
            s.text=i?demoMap:demoText;s.sep="";
            await detect(id+"-sample");
          }))),
      el("div",{class:"panel-body"},area,
        el("div",{class:"csv-controls"},
          field(id+"-sep",t("csv_delimiter"),select(id+"-sep",
            [["",t("csv_auto")],[",",","],[";",";"],["\t","Tab"]],s.sep,v=>{s.sep=v;detect(id+"-sep");},t("csv_delimiter"))),
          btn(id+"-parse","button subtle",t("csv_parse"),()=>detect(id+"-parse"),"next")),
        el("div",{id:id+"-problem"},s.error?invalid(s.error):null),
        el("div",{id:id+"-mapping"},s.sheet?mappings(i):null)));
  }
  function mappings(i) {
    const s=draft[i],id="csv-"+i,keys=i?LINKS:FIELDS;
    const choose=(k,value)=>{
      s.mapping[k]=value||null;
      render(id+"-"+k);
    };
    return el("div",{class:"mapping"},
      el("h3",{},t("csv_mappings")),
      el("div",{class:"columns"},keys.map(k=>{
        const values=s.sheet.headers.map(v=>[v,v]);
        if(k==="id")values.unshift(["",t("csv_generate")]);
        if(k==="group")values.unshift(["",t("csv_skip")]);
        if(k==="unit")values.unshift(["",t("csv_fixed")]);
        return field(id+"-"+k,t("col_"+k),select(id+"-"+k,values,s.mapping[k]??"",v=>choose(k,v),t("col_"+k)));
      }),
      !i && s.mapping.unit===null ? field(id+"-constant",t("csv_fixed"),
        el("input",{id:id+"-constant",type:"text",value:s.unit,dir:"auto",autocomplete:"off",maxlength:128,
          oninput:e=>{s.unit=e.target.value;preview();}})):null),
      !i && el("label",{class:"check-row"},el("input",{type:"checkbox",id:"csv-comma",checked:s.comma,
        onchange:e=>{s.comma=e.target.checked;preview();}}),t("csv_comma")));
  }
  function readProjection() {
    check(draft.every(s=>s.sheet));
    const s=draft[0],links=draft[1]?project(draft[1].sheet,draft[1].mapping,{links:true}):[];
    const rows=project(s.sheet,s.mapping,{fixed_unit:s.mapping.unit===null?s.unit:null,comma:s.comma});
    const selector=links.length?"join":"label",match=links.length?links[0].label:rows[0].label;
    const c={schema:VeritasFile.CASE,rules:VeritasFile.TABLE,id:"task",rows,links,exclude:[],allow:null,
      query:{op:"lookup",selector,match,proof:"one",on_conflict:"block",on_missing:"block"}};
    VeritasTable.validate(c);
    return c;
  }
  function grid(rows,keys) {
    return el("div",{class:"table-wrap preview-table",tabindex:0,role:"region","aria-label":t("csv_preview")},
      el("table",{},el("thead",{},el("tr",{},keys.map(k=>el("th",{scope:"col"},t("col_"+k))))),
        el("tbody",{},rows.map(r=>el("tr",{},keys.map(k=>el("td",{},el("bdi",{},r[k]??"—"))))))));
  }
  function panel() {
    const box=el("div",{id:"csv-preview"});
    if(!draft.every(s=>s.sheet))return box;
    try {
      const c=readProjection();
      box.append(el("section",{class:"panel"},title(t("csv_preview"),"good"),
        grid(c.rows,FIELDS),c.links.length?grid(c.links,LINKS):null,
        el("div",{class:"panel-bottom"},icon("lock"),t("csv_confirm"))));
    } catch {box.append(invalid("csv_mapping_error"));}
    return box;
  }
  function preview() {
    if(!byId("csv-preview"))return;
    byId("csv-preview").replaceWith(panel());
    byId("csv-apply").disabled=!document.querySelector("#csv-preview table");
  }
  function page(apply,cancel) {
    const previewBox=panel();
    return [el("div",{class:"bar"},el("h1",{},t("csv_heading")),
      btn("csv-cancel","button subtle",t("csv_cancel"),cancel,"back")),
      el("div",{class:"csv-work"},el("p",{class:"task-note"},t("csv_details")),
        rawInput(0),el("label",{class:"check-row"},el("input",{type:"checkbox",id:"csv-bridge",
          checked:draft.length>1,onchange:e=>{
            if(e.target.checked)draft.push(blank());else draft.pop();
            render("csv-bridge");
          }}),t("csv_bridge")),draft[1]?rawInput(1):null,
        previewBox,el("div",{class:"tools"},
          btn("csv-apply","button primary",t("csv_apply"),()=>{
            try {apply(readProjection());} catch {flash(t("csv_mapping_error"),true);}
          },"good",{disabled:!previewBox.querySelector("table")}),
          btn("csv-back","button subtle",t("csv_cancel"),cancel)))];
  }
  return Object.freeze({page,open,close,active});
})();
