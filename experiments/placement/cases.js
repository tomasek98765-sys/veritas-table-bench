"use strict";
// This file has no DOM dependency. The Node tests replay every displayed comparison.
const beroun = (() => {
  function organize(data) {
    const addresses = new Map(), paired = new Map(), pilot = new Map();
    for (const doc of data.order) {
      const area = data.tables[doc];
      for (const row of area) {
        const [place, year, col] = row.label.split(" · ");
        const group = col === "muži / men" ? "men" : "women";
        if (addresses.has(row.id)) throw new Error("Repeated local cell");
        addresses.set(row.id, {...row, doc, place, year, group});
      }
    }
    const cells = [...addresses.values()].sort((a,b) => data.order.indexOf(a.doc) - data.order.indexOf(b.doc)
      || Number(a.year) - Number(b.year) || Number(a.group === "women") - Number(b.group === "women"));
    for (const [id, q] of Object.entries(data.cells.records)) {
      const key = [q.target,q.lang,q.status,q.axis].join("/");
      if (pilot.has(key)) throw new Error("Repeated pilot case");
      pilot.set(key,{...q,id});
    }
    for (const [id,q] of Object.entries(data.move.records)) {
      const key = [q.target,q.lang,q.status,q.note].join("/");
      const pair = paired.get(key) || {};
      if (pair[q.side]) throw new Error("Repeated position");
      pair[q.side] = {...q,id};
      paired.set(key,pair);
    }
    const groups = {both:[],window_only:[],gru_only:[],neither:[],split:[]};
    for (const pair of paired.values()) for (const q of [pair.before,pair.after]) {
      const w = verdict(q,"window").passed, g = verdict(q,"gru").passed;
      groups[w ? (g ? "both":"window_only") : (g ? "gru_only":"neither")].push(q);
      if (w !== g) groups.split.push(q);
    }
    return {addresses,cells,pilot,paired,groups};
  }
  function prompt(data,q) {
    const questions = [{doc:q.doc,id:q.id,lang:q.lang,question:q.text}];
    const rows = data.tables[q.doc].map(({id,label,unit,value})=>({id,label,unit,value}));
    return data.instructions[q.lang]+"\n"+JSON.stringify({document:q.doc,questions,rows})+"\n";
  }
  function options(index,mode,lang,status,treatment) {
    const map = mode === "move" ? index.paired : index.pilot;
    return index.cells.map(c => map.get([c.id,lang,status,treatment].join("/")));
  }
  function verdict(q,reader) {
    const [raw,passed] = q.answers[reader], p = JSON.parse(raw);
    const repeated = new Set(p.citations).size !== p.citations.length;
    return {raw,p,passed,repeated};
  }
  function score(items,mode,reader) {
    const passed = key => items.filter(x => verdict(key ? x[key] : x, reader).passed).length;
    if (mode === "cells") return {direct:passed(null),n:items.length};
    const both = items.filter(x => verdict(x.before,reader).passed && verdict(x.after,reader).passed).length;
    const before = passed("before"), after = passed("after");
    return {before,after,both,beforeOnly:before-both,afterOnly:after-both,neither:items.length-before-after+both,n:items.length};
  }
  function next(items,mode,reader,pos) {
    for(let n=1;n<items.length;n++) {
      const i = (pos+n)%items.length, c = items[i];
      if(mode === "cells" ? !verdict(c,reader).passed :
        verdict(c.before,reader).passed !== verdict(c.after,reader).passed) return i;
    }
    return -1;
  }
  function choice(index,target,id) {
    const answer = index.addresses.get(target), cited = index.addresses.get(id);
    if (!answer || !cited || answer.doc !== cited.doc) throw new Error("Choose a cell from this table");
    const year = answer.year === cited.year, group = answer.group === cited.group;
    return {right:target === id, matches:answer.value === cited.value,
      difference:year ? (group ? "same" : "column") : (group ? "year" : "both")};
  }
  return {organize,options,verdict,score,next,choice,prompt};
})();
if (typeof module !== "undefined" && module.exports) module.exports = beroun;
