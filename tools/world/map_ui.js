"use strict";
// A short-lived CSV draft. Project and report code can only receive the four-field projection.
const MapUI=(()=>{
  let draft=null;
  function open(text,comma,accept) {
    draft={text,comma,accept,separator:"auto",source:null,fields:[],constant:false,unit:"",preview:null};
    if (text) {
      try { detect(); } catch { /* Leave the separator and original input editable. */ }
    }
    paint("heading");
  }
  function detect() {
    const d=draft;
    const source=WorldColumns.columns(d.text,d.separator);
    d.source=source;
    d.fields=["id","label","value","unit"].map((k,i)=>{
      const labels=[k,["ID",t.label,t.value,t.unit][i]];
      return source.header.find(h=>labels.some(v=>h.toLowerCase()===v.toLowerCase()))||"";
    });
    d.constant=source.header.length===3;
    d.qualifier="";
    d.preview=null;
  }
  function close() { draft=null; }
  function screen(main) {
    const d=draft;
    const back=button(t.back,"map-back",()=>{close();paint("heading");},"link","back");
    const box=el("div","stack");
    const invalidate=()=>{
      d.preview=null;
      box.replaceChildren();
    };
    const reset=()=>{
      d.source=null;
      invalidate();
      mapping.replaceChildren();
    };
    const input=textArea("map-text",d.text,t.tableInput,text=>{d.text=text;reset();},6);
    const upload=pick("map-file",t.loadTable,".csv,.tsv,.txt,text/csv,text/tab-separated-values",
      limits.csv,text=>{d.text=text;input.value=text;reset();detect();paint("map-0");});
    const separator=select("map-separator",[["auto",t.autoSeparator],["comma",","],["semicolon",";"],
      ["tab",t.tabSeparator]],d.separator,x=>{d.separator=x;reset();});
    const choose=button(t.mapOpen,"map-read",()=>{reset();detect();paint("map-0");},"outline","table");
    const mapping=el("div","stack map-slots");
    const entry=el("section","panel inside stack",group(labelFor(t.tableInput,input.id),upload),input,
      el("div","field",labelFor(t.separator,separator.id),separator),group(choose));
    if(!d.text) {
      // Only this built-in example selects a qualifier automatically.
      const example=button(t.example+" · "+t.qualifier,"map-example",()=>{
        if(d.text) return;
        d.text="id,label,region,value,unit\n01,Delta,R1,25,kg\n02,Delta,R2,25,kg\n03,Sigma,R1,37,kg\n04,Sigma,R2,48,kg\n";
        d.separator="auto";d.comma=false;
        detect();d.qualifier="region";paint("map-qualifier");
      },"link","table");
      input.addEventListener("input",()=>{example.hidden=!!d.text;});
      entry.append(example);
    }
    if (d.source) {
      const fields=el("div","guide-grid");
      const labels=["ID",t.label,t.value,t.unit];
      const options=[["",t.chooseOne],...d.source.header.map((h,i)=>[h,count(i+1)+" · "+h])];
      for (let i=0;i<4;i++) {
        const id="map-"+i;
        let control;
        if (i===3&&d.constant) {
          control=tag(el("input","guide-text"),id);
          control.type="text";control.dir="auto";control.value=d.unit;control.autocomplete="off";
          control.addEventListener("input",()=>{d.unit=control.value;invalidate();});
        } else {
          control=select(id,options,d.fields[i],value=>{d.fields[i]=value;invalidate();});
          control.dir="auto";
        }
        fields.append(el("div","field",labelFor(labels[i],id),control));
      }
      const constant=check("map-constant",t.constantUnit,d.constant,yes=>{
        d.constant=yes;invalidate();paint("map-constant",true);
      });
      const detail=select("map-qualifier",[["",t.noQualifier],...options.slice(1)],d.qualifier,
        value=>{d.qualifier=value;invalidate();});
      detail.dir="auto";
      detail.setAttribute("aria-describedby","map-qualifier-note");
      const qualifier=el("div","field",labelFor(t.qualifier,detail.id),detail,
        tag(el("p","help",t.qualifierNote),"map-qualifier-note"));
      const comma=check("map-comma",t.comma,d.comma,yes=>{d.comma=yes;invalidate();});
      const preview=button(t.mapPreview,"map-preview",()=>{
        invalidate();
        d.preview=WorldColumns.mapped(d.source,d.fields.slice(0,d.constant?3:4),d.constant?d.unit:null,d.comma,
          d.qualifier||null);
        paint("map-ready");
      },"solid","arrow");
      mapping.append(el("section","panel inside stack",fields,constant,qualifier,comma,group(preview)));
    }
    if (d.preview) {
      const h=tag(el("h2","",t.ready),"map-ready");
      h.tabIndex=-1;
      const apply=button(t.mapApply,"map-apply",()=>{
        const rows=d.preview, accept=d.accept;
        close();
        accept(rows);
      },"solid","check");
      box.append(el("section","panel inside stack",h,table(d.preview),group(apply)));
    }
    main.append(back,heading(t.mapOpen,t.mapLead),el("div","guide-grid",entry,mapping),box);
  }
  return {active:()=>draft!==null,open,screen,close};
})();
