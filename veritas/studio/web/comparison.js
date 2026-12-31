/* Pair complete, verified first attempts. Derived reports are never an input to pairing. */
"use strict";
globalThis.VeritasCompare=(()=>{
  const {TABLE,LEDGER,check,fields,eq,canonical,digest}=VeritasFile;
  const S=VeritasSession;
  const schema="veritas-comparison-v1", sides=["left","right"];
  function interval(x,n) {
    check(Number.isInteger(x)&&Number.isInteger(n)&&n>0&&x>=0&&x<=n);
    const z=1.959963984540054,p=x/n,scale=1+z*z/n;
    const mid=(p+z*z/(2*n))/scale;
    const half=z*Math.sqrt((p*(1-p)+z*z/(4*n))/n)/scale;
    return [mid-half,mid+half].map(v=>Math.max(0,Math.min(10000,Math.floor(v*10000+.5))));
  }
  function axis(a,b) {
    const changed=Object.keys(a).filter(k=>a[k]!==b[k]);
    if(!changed.length)return "repeat";
    if(eq(changed,["instruction"]))return "instruction";
    check(changed.every(k=>["model","revision"].includes(k)), "conditions");
    check(a.engine!=="llama-cpp"||a.revision!==b.revision,"model");
    return "model";
  }
  async function identity(c) {
    check(c.rules===TABLE||c.rules===LEDGER);
    const p=await (c.rules===TABLE?VeritasTable:VeritasLedger).reader(c);
    delete p.id;
    for(const k of ["rows","links"])if(p[k])p[k].sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0);
    for(const k of ["allow","exclude"])if(p[k])p[k].sort();
    return digest(p);
  }
  async function analyze(data,strings=VData.protocol) {
    canonical(data);
    fields(data,"schema cases");
    check(data.schema===schema&&Array.isArray(data.cases)&&data.cases.length>0&&data.cases.length<=256,"cases");
    const seen=new Set(),captures=new Set(),firsts={left:[],right:[]},attempts={left:[],right:[]};
    const configs={};
    const {length:total}=data.cases;
    let repeats,studio;
    for(const item of data.cases) {
      fields(item,"task left right");
      const key=await identity(item.task);
      check(!seen.has(key),"duplicate");seen.add(key);
      for(const side of sides){
        const seq=item[side];
        check(Array.isArray(seq)&&seq.length>0&&seq.length<=100,"attempts");
        if(!configs[side]){
          configs[side]=seq[0].config;
          check(seq[0].config.revision!==null,"revision");
          if(side==="left"){studio=seq[0].studio;repeats=seq.length;}
        }
        check(seq.length===repeats,"attempts");
        for(const [i,r] of seq.entries()) {
          const grade=await S.replay(item.task,r,strings);
          check(eq(configs[side],r.config)&&eq(item.left[0].controls,r.controls)&&r.studio===studio&&r.repeat===i+1,
            "conditions");
          check(r.reason!=="model_mismatch"&&r.turns.every(({output:o})=>o.model===r.config.model ||
            (o.model===null&&S.unavailable.includes(o.finish))),"identity");
          const hash=await digest(r);
          check(!captures.has(hash),"duplicate");
          captures.add(hash);
          if(!i)firsts[side].push(grade);
          attempts[side].push(grade);
        }
      }
    }
    const paired={both:0,left_only:0,right_only:0,neither:0,ungraded:0};
    for(let i=0;i<total;i++) {
      const x=firsts.left[i].status,y=firsts.right[i].status;
      if(![x,y].every(k=>["pass","fail"].includes(k)))paired.ungraded++;
      else if(x===y)paired[x==="pass"?"both":"neither"]++;
      else paired[x==="pass"?"left_only":"right_only"]++;
    }
    const result={schema:"veritas-comparison-summary-v1",axis:axis(configs.left,configs.right),total,repeats,paired};
    for(const side of sides){
      const summary=VeritasProject.summary(firsts[side]);
      const all=VeritasProject.summary(attempts[side]);
      summary.wilson95_bp=interval(summary.counts.pass,summary.total);
      summary.all_attempts={total:all.total,counts:all.counts};
      result[side]=summary;
    }
    result.difference=String(result.right.counts.pass-result.left.counts.pass);
    return result;
  }
  return Object.freeze({schema,analyze,interval,sides});
})();
