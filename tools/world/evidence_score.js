// The examples have checked references compiled from the source tables.
// Validate untrusted user replies independently of the UI or displayed reference.
const EvidenceScore=(()=>{
  function parse(key,text) {
    if (typeof text!=="string"||text.length>16384) throw new Error("size");
    text=text.replace(/^\uFEFF/,"").replace(/(?:\r\n|\r|\n)$/,"");
    if (/[\r\n]/.test(text)) throw new Error("json");
    let name=null;
    if (key.op==="argmax") {
      const row=JSON.parse(text);
      if (row?.status==="answer") {
        // Preserve the classic parser's rejection of repeated and escaped keys.
        const fields=[...text.matchAll(/"(?:[^"\\]|\\.)*"(\s*:)?/g)].filter(m=>m[1]);
        if (fields.length!==5||!VeritasScore.printable(row.value)||[...row.value].length>256)
          throw new Error("name");
        name=row.value;
        text=JSON.stringify({...row,value:"0"});
      }
    }
    const p=VeritasScore.responses([key],text).get(key.id);
    if (!p) throw new Error("id");
    return name===null?p:{...p,value:name};
  }
  const normalized=(key,row)=>key.op==="argmax"?{...row,value:"0"}:row;
  const stripUnit=(key,row)=>JSON.parse(VeritasScore.amountKey(normalized(key,row)))[1];
  function check(key,text) {
    if (key.state!=="ready") throw new Error("blocked");
    const p=parse(key,text);
    const isAnswer=p.status==="answer";
    const choices=key.alternatives;
    const cited=new Set(p.citations);
    const value=a=>key.op==="argmax"?a.value:VeritasScore.amountKey({...a,unit:"x"});
    const fits=isAnswer?choices.filter(a=>value(a)===value(p)):[];
    const matches=fits.filter(a=>a.unit===stripUnit(key,p));
    const complete=a=>a.citations.every(id=>cited.has(id));
    const exact=a=>complete(a)&&a.citations.length===cited.size;
    const allowed=new Set(choices.flatMap(a=>a.citations));
    const sufficient=choices.some(complete), precise=choices.some(exact);
    const passed=matches.some(exact);
    const errors=[];
    if (!isAnswer) errors.push(p.status==="abstain"?"abstained":"missed_answer");
    else {
      if (!fits.length) errors.push("wrong_value");
      if (!choices.some(a=>a.unit===stripUnit(key,p))) errors.push("wrong_unit");
    }
    const unknown=p.citations.filter(id=>!key.rows.includes(id)).sort();
    const excluded=p.citations.filter(id=>key.exclude.includes(id)).sort();
    const irrelevant=p.citations.filter(id=>!allowed.has(id)&&!excluded.includes(id)&&!unknown.includes(id)).sort();
    if (unknown.length) errors.push("unknown_citation");
    if (excluded.length) errors.push("excluded_citation");
    if (irrelevant.length) errors.push("inapplicable_citation");
    if (!sufficient) {
      const mixed=cited.size&&p.citations.every(id=>allowed.has(id))&&
        !choices.some(a=>p.citations.every(id=>a.citations.includes(id)));
      errors.push(mixed?"mixed_groups":"incomplete_evidence");
    } else if (!precise) errors.push("extra_citations");
    if (precise&&matches.length&&!passed) errors.push("answer_evidence_mismatch");
    // Maximize the evidence-only F1 against one whole reference.
    let overlap=null, top=-1, denominator=1;
    for (const a of choices) {
      const matched=a.citations.filter(id=>cited.has(id)).length;
      const total=a.citations.length+cited.size;
      const num=total?2*matched:1, den=total||1;
      if (num*denominator>top*den) {
        overlap={matched,submitted:cited.size,required:a.citations.length};
        top=num;denominator=den;
      }
    }
    const repairs=(matches.length?matches:choices).map(a=>({
      add:a.citations.filter(id=>!cited.has(id)),
      remove:p.citations.filter(id=>!a.citations.includes(id)).sort(),value:a.value,unit:a.unit
    }));
    const cost=a=>a.add.length+a.remove.length;
    const repair=repairs.sort((a,b)=>cost(a)-cost(b)||compare(a,b))[0];
    function compare(a,b) {
      const ids=r=>[...r.add,...p.citations.filter(k=>!r.remove.includes(k))].sort();
      const left=ids(a), right=ids(b);
      for (let i=0;i<Math.min(left.length,right.length);i++)
        if (left[i]!==right[i]) return left[i]<right[i]?-1:1;
      return left.length-right.length;
    }
    return {id:key.id,op:key.op,answer_correct:matches.length>0,evidence_sufficient:sufficient,
      evidence_exact:precise,joint:matches.some(complete),passed,errors,unknown,excluded,
      inapplicable:irrelevant,overlap,repair};
  }
  return Object.freeze({check,parse});
})();
