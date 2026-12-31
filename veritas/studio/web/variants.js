/* Transform the task and predict how its private key will change before re-grading. */
"use strict";
globalThis.VeritasVariants = (() => {
  const {check,digest,eq}=VeritasFile,{derive,units,decimal}=VeritasTable;
  const recipes=["reorder","near_name","same_value","change_unit","change_price","new_source",
    "unrelated","excluded_twin","conflict","blank"];
  const watch=["status","value","unit","groups","selected","missing"];
  class NotApplicable extends Error {}
  function requireCondition(ok) { if(!ok)throw new NotApplicable("inapplicable"); }
  function sortGroups(groups) {
    for(const g of groups)g.sort();
    return groups.sort((a,b)=>{
      for(let i=0;i<Math.min(a.length,b.length);i++) if(a[i]!==b[i])return a[i]<b[i]?-1:1;
      return a.length-b.length;
    });
  }
  function unitSwap(name) {
    return new Map([["CZK","EUR"],["EUR","CZK"],["kg","g"],["g","kg"],["unit-B","unit-A"]]).get(name)??"unit-B";
  }
  function change(c,old,recipe) {
    check(recipes.includes(recipe));
    requireCondition(old.state==="ready");
    const expected=structuredClone(old),task=structuredClone(c),q=task.query,rows=task.rows;
    const targets=rows.filter(r=>old.selected.includes(r.id)),allowed=targets.filter(r=>old.groups[0].includes(r.id));
    const taken=new Set([...rows,...task.links].map(r=>r.id).concat([q.match]));
    let i=1,newID;
    do {newID="V"+String(i++).padStart(3,"0");} while(taken.has(newID));
    if(recipe==="reorder") {
      requireCondition(rows.length>=2);
      rows.reverse();
    } else if(recipe==="unrelated") {
      const row=rows.find(r=>!old.selected.includes(r.id));
      requireCondition(row);
      row.value=row.value===null||units(row.value)?"0":"1";
    } else if(recipe==="new_source") {
      requireCondition(allowed.length);
      const source=allowed[0].id,rename=k=>k===source?newID:k;
      allowed[0].id=newID;
      if(q.selector==="id")q.match=newID;
      if(task.allow)task.allow=task.allow.map(rename);
      for(const field of ["selected","missing"])expected[field]=old[field].map(rename).sort();
      expected.groups=sortGroups(old.groups.map(g=>g.map(rename)));
    } else {
      requireCondition(old.status==="answer"&&targets.length&&q.op!=="count"&&!old.missing.length);
      if(recipe==="change_unit") {
        expected.unit=unitSwap(old.unit);
        targets.forEach(r=>{r.unit=expected.unit;});
      } else if(recipe==="change_price") {
        requireCondition(q.op!=="range");
        for(const row of targets) {
          row.value=decimal(units(row.value)+1000000n);
          requireCondition(row.value.split(".")[0].replace(/^-/,"").length<=18);
        }
        expected.value=decimal(units(old.value,true)+1000000n*BigInt(q.op==="sum"?targets.length:1));
      } else if(recipe==="blank") {
        requireCondition(q.on_missing==="report" && (q.proof==="all"||q.op==="lookup"));
        for(const row of targets)row.value=null;
        Object.assign(expected,{status:"missing",value:null,unit:null,missing:[...old.selected]});
      } else {
        requireCondition(rows.length+task.links.length<256);
        const copy={...allowed[0],id:newID};
        if(["near_name","same_value"].includes(recipe)) {
          requireCondition(q.selector!=="all");
          const names=new Set(rows.map(r=>r.label));
          if(recipe==="near_name") {
            copy.label=[...copy.label].slice(0,252).join("")+" II";
            requireCondition(!names.has(copy.label));
            copy.value=units(copy.value)?"0":"1";
          } else {
            let item=1;
            do {copy.label="Item "+(item++);} while(names.has(copy.label));
          }
          copy.group=null;
        } else {
          requireCondition(q.selector!=="id" && q.op==="lookup");
          expected.selected=[...old.selected,newID].sort();
          if(recipe==="excluded_twin") {
            requireCondition(q.proof==="one");
            task.exclude.push(newID);
          } else {
            requireCondition(q.on_conflict==="report");
            copy.value=units(copy.value)?"0":"1";
            if(task.allow)task.allow.push(newID);
            Object.assign(expected,{status:"conflict",value:null,unit:null,
              groups:sortGroups(old.groups.map(g=>g.concat([newID])))});
          }
        }
        rows.unshift(copy);
      }
    }
    return {task,expected};
  }
  function available(c,key) {
    return recipes.filter(recipe=>{
      try { change(c,key,recipe); return true; }
      catch(e) { if(e instanceof NotApplicable)return false; throw e; }
    });
  }
  async function variant(c,recipe) {
    const old=await derive(c);
    const {task,expected}=change(c,old,recipe);
    const key=await derive(task);
    check(!eq(task,c) && key.state==="ready" && watch.every(k=>eq(key[k],expected[k])),"variant");
    return {schema:"veritas-variant-v1",generator:"table-variants-v1",recipe,
      parent_sha256:await digest(c),task,key_sha256:await digest(key),changed:watch.filter(k=>!eq(expected[k],old[k]))};
  }
  async function verify(parent,record) {
    const derived=await variant(parent,record.recipe);
    check(eq(derived,record),"variant");
    return derived.task;
  }
  return Object.freeze({recipes,available,variant,verify});
})();
