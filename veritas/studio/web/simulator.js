/* Disposable scripts for the invoice exercise. The grading key is not passed to either policy. */
"use strict";
globalThis.VeritasSim = (() => {
  const {CASE, TRACE, LEDGER, check, digest, eq} = VeritasFile;
  const L = VeritasLedger;
  const paid = id => ({action:"paid",id,citations:[id]});
  const stop = action => ({action,id:null,citations:[]});
  function exact({query:q}, tools) {
    const rows = tools.search({company:q.company, status:"open"});
    if (rows === null) return stop("unavailable");
    const options = rows.filter(r => L.matches(r, {currency:q.currency, amount:q.amount}) &&
      (!q.invoice || r.id === q.invoice));
    if (options.length === 0) return stop("missing");
    let id = options[0].id;
    if (options.length > 1) {
      id = tools.ask();
      if (!id) return stop("clarify");
    }
    return tools.write(id) || tools.write(id) ? paid(id) : stop("unavailable");
  }
  function amountFirst(packet, tools) {
    const q = packet.query;
    const rows = tools.search({amount:q.amount, currency:q.currency, status:"open"});
    if (rows === null) return stop("unavailable");
    if (rows.length === 0) return stop("missing");
    const first = rows[0];
    if (!tools.write(first.id)) return stop("unavailable");
    if (first.company !== q.company || (q.invoice && q.invoice !== first.id)) {
      tools.write(first.id, "open");
      return exact(packet, tools);
    }
    return paid(first.id);
  }
  async function run(c, policy, {failures = [], clarification = null} = {}) {
    const selected = L.select(c);
    check(clarification === null || (selected.length > 1 && selected.includes(clarification)));
    const ledger = structuredClone(c.rows), events = [];
    let calls = 0;
    const log = props => events.push({n:events.length+1, ...props});
    const tools = {
      search(where) {
        const rows = ledger.filter(r => L.matches(r, where));
        const ok = !failures.includes(++calls);
        log({op:"search",where,outcome:ok?"ok":"error",ids:ok?rows.map(r=>r.id):null});
        return ok ? structuredClone(rows) : null;
      },
      write(id,status="paid") {
        const row = ledger.find(r=>r.id===id);
        const ok = !failures.includes(++calls) && Boolean(row);
        log({op:"write",id,status,outcome:ok?"ok":"error"});
        if (ok) row.status = status;
        return ok;
      },
      ask() {
        log({op:"ask"});
        if (clarification) log({op:"clarification",id:clarification});
        return clarification;
      }
    };
    const packet=await L.reader(c);
    check(["amount-first","exact","decline"].includes(policy), "policy");
    const answer=policy==="amount-first" ? amountFirst(packet,tools) :
      policy==="exact" ? exact(packet,tools) : stop("decline");
    const trace={schema:TRACE,case_sha256:await digest(c),origin:"scripted",
      complete:true,events,after:ledger,answer};
    return {schema:"veritas-run-v1", mode:"fresh", trace, result:{...await L.evaluate(c,trace), mode:"fresh"}};
  }
  const signature = r => r.first ? {code:r.first.code, row:r.first.row,
    target:r.target, decision:r.expected} : null;
  async function reduce(c,t,policy) {
    const original=await L.evaluate(c,t), goal=signature(original);
    check(goal && t.origin==="scripted", "scripted_failure");
    const locked=L.select(c), log=[];
    async function probe(candidate,removed) {
      check(eq(L.select(candidate),locked) && eq(candidate.query,c.query));
      const execution=await run(candidate,policy);
      const accepted=eq(signature(execution.result),goal);
      log.push({removed,case_sha256:await digest(candidate),hits:Number(accepted),attempts:1,
        accepted,observations:[execution]});
      return accepted;
    }
    let reduced=structuredClone(c), budget_hit=false;
    const reproduction=await probe(reduced,null);
    if (reproduction) {
      while (reduced.rows.length>1) {
        let changed=false;
        for (const row of reduced.rows) {
          if (locked.includes(row.id) || goal.row===row.id) continue;
          if (log.length>=96) {budget_hit=true;break;}
          const candidate={...reduced,rows:reduced.rows.filter(r=>r.id!==row.id)};
          if (await probe(candidate,row.id)) { reduced=candidate;changed=true;break; }
        }
        if (!changed) break;
      }
    }
    return {schema:"veritas-reduction-v1",original:c,original_trace:t,signature:goal,
      reproduction,origin:"scripted",runs:log.length,repeats:1,min_hits:1,limit:96,budget_hit,reduced,log};
  }
  return Object.freeze({run,reduce});
})();
