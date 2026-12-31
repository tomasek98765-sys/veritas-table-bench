/* User-selected columns are the only ones that reach a case or reader packet. */
"use strict";
globalThis.VeritasSource = (() => {
  const {check,text,fields,ids,MAX_BYTES}=VeritasFile;
  const FIELDS=["id","label","value","unit","group"], LINKS=["id","key","label"], SEPARATORS=[",",";","\t"];
  function sheet(lines,separator) {
    const rows=[];
    for(const line of lines) {
      const row=[];
      let i=0;
      do {
        check(row.length<128,"columns");
        let s="";
        if(line[i]==='"') {
          i++;
          for(;;) {
            const j=line.indexOf('"',i);
            check(j>=i,"quotes");
            s+=line.slice(i,j);i=j+1;
            if(line[i]!=='"') break;
            s+='"';i++;
          }
          check(i===line.length || line[i]===separator,"quotes");
        } else {
          const j=line.indexOf(separator,i);
          s=line.slice(i,j<0?line.length:j);
          check(!s.includes('"'),"quotes");
          i+=s.length;
        }
        check(s.length<=16384 && [...s].length<=8192,"size");
        row.push(s);
        i++;
      } while(i<=line.length);
      check(row.length>=2 && (!rows.length || row.length===rows[0].length),"columns");
      rows.push(row);
    }
    const headers=rows.shift();
    headers.forEach(x=>text(x,128));
    check(new Set(headers).size===headers.length,"columns");
    return {headers,records:rows,separator};
  }
  function parseCSV(raw,separator=null) {
    check(typeof raw==="string" && raw.length<=MAX_BYTES && new TextEncoder().encode(raw).length<=MAX_BYTES &&
      !/[\u0000\ud800-\udfff]/u.test(raw),"size");
    const lines=raw.replace(/^\uFEFF/,"").replace(/\r\n?/g,"\n").replace(/\n$/,"").split("\n");
    check(lines.length>=2 && lines.length<=257 && lines.every(Boolean),"rows");
    if(separator!==null) {
      check(SEPARATORS.includes(separator));
      return sheet(lines,separator);
    }
    const options=[];
    for(const sep of SEPARATORS) {
      try { options.push(sheet(lines,sep)); } catch {}
    }
    check(options.length===1,"delimiter");
    return options[0];
  }
  function defaultMapping(table,links=false) {
    const names=table.headers, keys=links?LINKS:FIELDS;
    const chosen=Object.fromEntries(keys.map(k=>[k,names.find(s=>/^[\x20-\x7e]+$/.test(s)&&s.toLowerCase()===k)??null]));
    const available=names.filter(s=>!Object.values(chosen).includes(s));
    const essential=links?["key","label"]:["label","value"];
    for(const k of essential) if(!chosen[k] && available.length)chosen[k]=available.shift();
    if(!essential.every(k=>chosen[k])) {
      keys.forEach(k=>{chosen[k]=null;});
      essential.forEach((k,i)=>{chosen[k]=names[i];});
    }
    return chosen;
  }
  function project(table,mapping=null,{fixed_unit=null,comma=false,links=false}={}) {
    const m=mapping??defaultMapping(table,links), names=table.headers;
    fields(m,(links?LINKS:FIELDS).join(" "));
    const used=Object.values(m).filter(s=>s!==null);
    check(used.every(s=>names.includes(s))&&new Set(used).size===used.length,"mapping");
    check(m.label && m[links?"key":"value"],"mapping");
    if(links) check(!comma && fixed_unit===null);
    else {
      check(typeof comma==="boolean");
      if(m.unit===null) text(fixed_unit,64);
      else check(fixed_unit===null);
    }
    const indices=Object.entries(m).filter(([,s])=>s!==null).map(([k,s])=>[k,names.indexOf(s)]);
    const result=table.records.map((r,i)=>{
      const data=Object.fromEntries(indices.map(([k,index])=>[k,r[index]]));
      const id=data.id??(links?"m":"r")+String(i+2),label=text(data.label);
      if(links) return {id,key:text(data.key),label};
      let value=data.value||null;
      if(value!==null) {
        check(!comma||!value.includes("."),"number");
        if(comma)value=value.replaceAll(",",".");
        VeritasTable.units(value);
      }
      const unit=text(data.unit??fixed_unit,64), group=data.group||null;
      if(group!==null)text(group);
      return {id,label,value,unit,group};
    });
    ids(result.map(r=>r.id));
    return result;
  }
  return Object.freeze({FIELDS,LINKS,SEPARATORS,parseCSV,defaultMapping,project});
})();
