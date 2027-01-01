/* Replay observable messages and operations. No response is ever evaluated as code. */
"use strict";
globalThis.VeritasSession = (() => {
  const {LEDGER,TABLE,TRACE,check,fields,ids,ident,text,eq,canonical,parse,digest}=VeritasFile;
  const L=VeritasLedger, T=VeritasTable;
  const unavailable=["timeout","connection","server","protocol","model_mismatch","context","oversize","interrupted"];
  const count=(n,max,min=1)=>Number.isInteger(n) && n>=min && n<=max;
  const bytes=s=>new TextEncoder().encode(s).length;
  function settings(cfg) {
    fields(cfg,"schema engine model revision runtime temperature seed max_tokens max_turns instruction json_mode");
    check(cfg.schema==="veritas-model-v1" &&
      ["ollama","lm-studio","custom","llama-cpp","fixture"].includes(cfg.engine));
    text(cfg.model);text(cfg.runtime);
    if(cfg.revision!==null) text(cfg.revision);
    const t=T.units(cfg.temperature);
    check(t>=0n && t<=2000000n && count(cfg.seed,2147483500,0) && count(cfg.max_tokens,4096) &&
      count(cfg.max_turns,12) && typeof cfg.json_mode==="boolean");
    check(typeof cfg.instruction==="string" && !cfg.instruction.includes("\x00") && bytes(cfg.instruction)<=8192);
  }
  function options(c,opt) {
    fields(opt,"failures clarification");
    const {failures,clarification}=opt;
    check(Array.isArray(failures) && failures.every((x,i)=>count(x,12) && (!i||x>failures[i-1])));
    if(c.rules===TABLE)check(!failures.length && clarification===null);
    else {
      const choices=L.select(c);
      check(clarification===null || (choices.length>1 && choices.includes(clarification)));
    }
  }
  function validateOutput(out) {
    fields(out,"content model finish prompt_tokens completion_tokens elapsed_ms");
    check(["stop","length","refusal",...unavailable].includes(out.finish));
    check((unavailable.includes(out.finish) && out.content===null) ||
      (typeof out.content==="string" && bytes(out.content)<=65536));
    if(out.model!==null)text(out.model);
    for(const n of [out.prompt_tokens,out.completion_tokens,out.elapsed_ms])
      check(n===null || count(n,2147483647,0));
  }
  function timestamp(s) {
    text(s,48);
    const m=/^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d{6}))?\+00:00$/.exec(s);
    check(m && !m[1].startsWith("0000") && m[2]!=="000000" &&
      new Date(m[1]+"Z").toISOString()===m[1]+".000Z","timestamp");
  }
  async function messages(c,cfg,strings=VData.protocol) {
    settings(cfg);
    let payload,policy;
    if(c.rules===TABLE) {
      payload=await T.reader(c);
      const q=payload.query;
      policy=[strings.operations[q.op],strings.selectors[q.selector],strings.witnesses[q.proof],
        strings.evidence,...(q.as_of?[strings.date_rule]:[]),strings.table].join(" ");
    } else {
      const {id,query}=await L.reader(c);
      payload={schema:"veritas-ledger-query-v1",id,query};
      policy=strings.invoice;
    }
    const extra=cfg.instruction?"\n"+cfg.instruction:"";
    return [{role:"system",content:strings.common+" "+policy+extra},{role:"user",content:canonical(payload)}];
  }
  function classify(r,reason,step) {
    if(["invalid_reply","turn_limit","length","refusal","missing_followup"].includes(reason)) {
      const code=reason==="length"?"truncated_reply":reason==="refusal"?"declined_reply":reason;
      r.issues.push({code,step,row:null});
      r.issues.sort((a,b)=>a.step-b.step || Number(a.code!==code)-Number(b.code!==code));
      r.gaps=r.gaps.filter(g=>g.code!=="missing_answer");
      r.first=r.issues[0];r.status="fail";
    } else if(unavailable.includes(reason)){
      r.gaps.push({code:"transport_"+reason,step,row:null});
      if(!r.issues.length)r.status="incomplete";
    }
  }
  function decision(obj) {
    fields(obj,"op action id citations");
    check(obj.op==="finish" && ["paid","clarify","missing","unavailable","decline"].includes(obj.action));
    if(obj.id!==null)ident(obj.id);
    ids(obj.citations);
    return {action:obj.action,id:obj.id,citations:obj.citations};
  }
  function simulator(c,{failures,clarification}) {
    const rows=structuredClone(c.rows), events=[];
    const log=o=>events.push({n:events.length+1,...o});
    let n=0;
    function invoke(call) {
      const {op}=call;
      if(op==="ask") {
        fields(call,"op");
        log({op});
        if(clarification!==null)log({op:"clarification",id:clarification});
        return {ok:clarification!==null,id:clarification};
      }
      const ok=!failures.includes(++n);
      if(op==="search"){
        fields(call,"op where");
        const {where}=call;
        L.criteria(where);
        const found=ok ? rows.filter(r=>L.matches(r,where)) : null;
        log({op,where,outcome:ok?"ok":"error",ids:found?.map(x=>x.id)??null});
        return {ok,rows:structuredClone(found)};
      }
      fields(call,"op id status");
      const {id,status}=call;
      check(op==="write" && ["open","paid"].includes(status));ident(id);
      const row=rows.find(x=>x.id===id), success=ok && !!row;
      log({op,id,status,outcome:success?"ok":"error"});
      if(success)row.status=status;
      return {id,ok:success,status:success?status:null};
    }
    return {invoke,events,rows};
  }
  async function replay(c,record,strings=VData.protocol){
    canonical(record);
    fields(record,"schema protocol studio started_utc case_sha256 config controls repeat seed initial turns reason evidence observed_state result");
    const {config:cfg,controls,repeat,turns}=record, table=c.rules===TABLE;
    check((table||c.rules===LEDGER) && record.schema==="veritas-session-v1" &&
      record.protocol==="studio-json-v1" && record.protocol===strings.schema && record.case_sha256===await digest(c));
    text(record.studio,64);timestamp(record.started_utc);
    const frames=await messages(c,cfg,strings);
    options(c,controls);
    check(count(repeat,100) && record.seed===cfg.seed+repeat-1 && eq(frames,record.initial),"initial");
    check(Array.isArray(turns) && count(turns.length,table?1:cfg.max_turns));
    const book=table?null:simulator(c,controls),origin=cfg.engine==="fixture"?"scripted":"model";
    let answer=null,reason="turn_limit", done=false;
    for(const [i,t] of turns.entries()){
      check(!done);
      fields(t,"index messages_sha256 output tool");
      check(t.index===i+1 && t.messages_sha256===await digest(frames),"messages");
      const out=t.output;
      validateOutput(out);
      let reply=null;
      done=true;
      if(unavailable.includes(out.finish)) reason=out.finish;
      else if(out.model!==cfg.model) reason="model_mismatch";
      else if(out.finish!=="stop") reason=out.finish;
      else {
        try {
          const obj=parse(out.content);
          if(table||obj.op==="finish"){
            answer=table?obj:decision(obj);
            reason="complete";
          }else{
            reply=book.invoke(obj);
            frames.push({role:"assistant",content:out.content},{role:"user",content:canonical({result:reply})});
            done=false;
          }
        } catch { reason="invalid_reply"; }
      }
      check(eq(reply,t.tool),"tool_receipt");
    }
    check(done||turns.length===cfg.max_turns);
    let evidence,result;
    if(table){
      if(answer===null && ![...unavailable,"length","refusal"].includes(reason))answer={};
      evidence=await T.response(c,answer,origin);
      result=await T.score(c,evidence);
      if(result.first?.code==="invalid_reply" && reason==="complete")reason="invalid_reply";
      if(reason!=="invalid_reply")classify(result,reason,1);
    }else{
      const complete=!unavailable.includes(reason), {rows,events}=book;
      evidence={schema:TRACE,case_sha256:record.case_sha256,origin,complete,events,after:complete?rows:null,answer};
      result=await L.evaluate(c,evidence);
      classify(result,reason,events.length+1);
      if(controls.clarification!==null && reason==="complete" && answer.action==="clarify" &&
          !events.some(e=>e.op==="clarification"))classify(result,"missing_followup",events.length+1);
    }
    check(record.reason===reason && eq(record.evidence,evidence) && eq(record.observed_state,book?.rows??null),
      "evidence");
    check(eq(record.result,{...result,mode:"fresh"}),"grade");
    return result;
  }
  return Object.freeze({messages,replay,unavailable});
})();
