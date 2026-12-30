"use strict";
// Local projection only. The strict four-column parser stays the default.
const WorldColumns=(()=>{
  const C=WorldCore;
  const separators={comma:",",semicolon:";",tab:"\t"};
  const fail=(line=0)=>{throw new C.Problem("mapError",line);};

  function detect(lines,choice) {
    const sep=separators[choice];
    if (typeof sep!=="string") fail();
    // Single-line cells with RFC-style doubled quotes. Consume every character.
    const records=lines.map((line,i)=>{
      const cells=[];
      let field="", quoted=false, closed=false;
      for (let j=0;j<line.length;j++) {
        const ch=line[j];
        if (quoted) {
          if (ch!=='"') field+=ch;
          else if (line[j+1]==='"') { field+='"'; j++; }
          else { quoted=false; closed=true; }
        } else if (ch===sep) {
          if (cells.length>=127) fail(i+1);
          cells.push(field); field=""; closed=false;
        } else if (closed) fail(i+1);
        else if (ch==='"') {
          if (field) fail(i+1);
          quoted=true;
        } else field+=ch;
      }
      if (quoted) fail(i+1);
      cells.push(field);
      return cells;
    });
    const [header,...values]=records;
    if (header.length<3||header.some(h=>!VeritasScore.printable(h)||Array.from(h).length>160)||
        new Set(header.map(h=>VeritasCSV.key(h).normalize("NFC"))).size!==header.length) fail(1);
    values.forEach((v,i)=>{if(v.length!==header.length) fail(i+2);});
    return {header,values,separator:choice};
  }

  function columns(text,separator="auto") {
    const {csv,rows}=WorldData.limits;
    if (typeof text!=="string"||text.length>csv||C.bytes(text)>csv) throw C.Problem.size(csv);
    const lines=text.replace(/^\uFEFF/,"").split(/\r\n?|\n/,rows+3);
    if (lines.at(-1)==="") lines.pop();
    if (lines.length<3||lines.length>rows+1) throw new C.Problem("rowCount");
    if (separator!=="auto") return detect(lines,separator);
    const matches=[];
    for (const sep of Object.keys(separators)) {
      try { matches.push(detect(lines,sep)); }
      catch(e) { if (e.code!=="mapError") throw e; }
    }
    if (matches.length!==1) fail();
    return matches[0];
  }

  function mapped(source,fields,fixedUnit=null,comma=false,qualifier=null) {
    const {header,values}=source;
    if (fields.length!==(fixedUnit===null?4:3)||new Set(fields).size!==fields.length||
        fields.some(k=>!header.includes(k))) throw new C.Problem("mapSelect");
    const [a,b,c,d]=fields.map(k=>header.indexOf(k));
    if(qualifier!==null&&(!header.includes(qualifier)||fields.includes(qualifier)))
      throw new C.Problem("mapSelect");
    const extra=header.indexOf(qualifier);
    // No original header or unrelated field crosses this boundary.
    const rows=values.map((v,i)=>{
      if(extra>=0&&![v[b],v[extra]].every(VeritasScore.printable)) throw new C.Problem("field",i+2);
      const label=extra<0?v[b]:v[b]+" ("+v[extra]+")";
      return {id:v[a],label,value:v[c],unit:fixedUnit===null?v[d]:fixedUnit};
    });
    return C.csv(C.standard(rows),comma);
  }
  return Object.freeze({columns,mapped});
})();
