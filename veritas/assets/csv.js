"use strict";
// Explicit CSV/TSV input for the local builder. No data leaves this page.
const VeritasCSV = (() => {
  const fields = ["id","label","value","unit"];
  const delimiters = {comma:",",semicolon:";",tab:"\t"};
  class Problem extends Error {
    constructor(code, row=0, detail="") {
      super(code);
      this.code = code;
      this.row = row;
      this.detail = detail;
    }
  }

  // Group labels like Python's casefold, independent of the interface locale.
  // Fold each character separately to avoid context-dependent final sigma.
  function key(text) {
    return Array.from(text,ch=>ch==="ı" ? ch : ch==="ẞ" ? "ss" : ch.toUpperCase().toLowerCase())
      .join("").replace(/ +/g," ");
  }

  function decode(buffer,encoding) {
    const bytes = new Uint8Array(buffer);
    if (encoding==="cp1250" && bytes.some(b=>[129,131,136,144,152].includes(b)))
      throw new Problem("encoding");
    try {
      return new TextDecoder(encoding==="cp1250" ? "windows-1250" : "utf-8",{fatal:true}).decode(bytes);
    } catch { throw new Problem("encoding"); }
  }

  function parse(text,delimiter) {
    const sep = delimiters[delimiter];
    if (typeof sep!=="string") throw new Problem("separator");
    const rows = [];
    let row = [], field = "", quoted = false, closed = false, cells = 0;
    function finishField() {
      if (++cells>120000 || row.length>=256) throw new Problem("large");
      row.push(field);
      field = "";
      closed = false;
    }
    function finishRow() {
      finishField();
      // Check the header first. With the wrong separator, quotes in a later
      // field would otherwise obscure the actionable error.
      if (!rows.length && row.length<4) throw new Problem("separator",1);
      rows.push(row);
      row = [];
      if (rows.length>1667) throw new Problem("large");
    }
    for (let i=0;i<text.length;i++) {
      const c = text[i];
      if (quoted) {
        if (c!=='"') field+=c;
        else if (text[i+1]==='"') { field+='"'; i++; }
        else { quoted=false; closed=true; }
      } else if (c===sep) {
        finishField();
      } else if (c==="\n" || c==="\r") {
        if (c==="\r" && text[i+1]==="\n") i++;
        finishRow();
      } else if (closed) {
        throw new Problem("quotes",rows.length+1);
      } else if (c==='"') {
        if (field) throw new Problem("quotes",rows.length+1);
        quoted=true;
      } else field+=c;
    }
    if (quoted) throw new Problem("quotes",rows.length+1);
    if (row.length || field || closed) finishRow();
    const [header,...values] = rows;
    if (!header || !header.every(VeritasScore.printable) ||
        header.some(name=>name.length>256) || new Set(header).size!==header.length)
      throw new Problem("header",1);
    if (values.length<2) throw new Problem("short");
    values.forEach((v,i)=>{
      if (v.length!==header.length) throw new Problem("width",i+2,header.length);
    });
    return {header,values};
  }

  function select(source,columns,decimalComma) {
    if (!columns || columns.length!==4 || new Set(columns).size!==4 || columns.includes(""))
      throw new Problem("mapping");
    const positions = columns.map(name=>source.header.indexOf(name));
    if (positions.includes(-1)) throw new Problem("absent",1,columns[positions.indexOf(-1)]);
    const ids = new Map(), labels = new Map();
    return source.values.map((row,i)=>{
      const number = i+2;
      const cells = positions.map(p=>row[p]);
      if (!cells.every(VeritasScore.printable)) throw new Problem("field",number);
      if (cells.some(cell=>cell.length>4096)) throw new Problem("large",number);
      const [id,label,raw,unit] = cells;
      if (/["„“”]/u.test(label)) throw new Problem("label",number);
      const normalized = key(label);
      if (ids.has(id)) throw new Problem("duplicateId",number,ids.get(id));
      if (labels.has(normalized)) throw new Problem("duplicateLabel",number,labels.get(normalized));
      if (decimalComma && raw.includes(".")) throw new Problem("comma",number);
      const value = decimalComma ? raw.replace(/,/g,".") : raw;
      if (!/^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?$/.test(value)) throw new Problem("decimal",number);
      ids.set(id,number);
      labels.set(normalized,number);
      return {id,label,value,unit};
    });
  }

  function standard(rows) {
    const field = text => /[",\r\n]/.test(text) ? '"'+text.replace(/"/g,'""')+'"' : text;
    return fields.join(",")+"\n"+rows.map(row=>fields.map(k=>field(row[k])).join(",")+"\n").join("");
  }

  function docName(total,i) {
    return total===1 ? "custom" : "table-"+String(i+1).padStart(2,"0");
  }

  return Object.freeze({fields,Problem,key,decode,parse,select,standard,docName});
})();
