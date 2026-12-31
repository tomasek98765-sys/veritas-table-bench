"use strict";
// Keep the destination fixed. Reconstruct only registered, public selectors.
// This function is not included in the offline edition.
globalThis.VeritasShortcut = (search, hash, valid) => {
  if(typeof search!=="string"||search.length>1024) return "";
  const raw=new URLSearchParams(search);
  const primary=["evidence","replay","models","guide","try"].filter(key=>raw.has(key));
  if(primary.length!==1) return "";
  function selected(key) {
    const values=raw.getAll(key);
    return values.length===1 && valid[key].includes(values[0]) ? values[0] : "";
  }
  const key=primary[0],value=selected(key);
  if(!value) return "";
  const out=new URLSearchParams([[key,value]]);
  function copy(...keys) {
    for(const k of keys) {
      const field=selected(k);
      if(field) out.set(k,field);
    }
  }
  if(key==="evidence") copy("view");
  if(key==="replay") copy("model");
  if(key==="models") copy("study");
  if(key==="guide") {
    if(["anchor","places"].includes(value)) copy("table","reader","set","case");
    if(value==="relay") copy("set","case");
    if(["matched","constrained"].includes(value)) copy("case");
  }
  const lang=typeof hash==="string"&&hash.startsWith("#")&&valid.languages.includes(hash.slice(1))?hash:"";
  return "classic.html?"+out.toString()+lang;
};
