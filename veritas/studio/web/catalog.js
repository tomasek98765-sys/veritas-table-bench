/* Read the bundled development collection in small, verified blocks. */
"use strict";
globalThis.VeritasCatalog=(()=>{
  const {check,fields,parse,digest,MAX_BYTES,TABLE,LEDGER,eq}=VeritasFile;
  const domains=["reading","evidence","missing-conflict","calculation","tools"];
  const prefixes=["read","cite","gap","calc","act"],size=1000,chunk=100;
  const name=(domain,n)=>{
    const i=domains.indexOf(domain);
    check(i>=0&&Number.isInteger(n)&&n>=1&&n<=size);
    return prefixes[i]+"-"+String(n).padStart(n<=6?2:4,"0");
  };
  async function manifest(d){
    fields(d,"schema release exposure block_size blocks credit");
    const {schema,release,exposure,block_size,blocks,credit}=d;
    check(schema==="veritas-development-v1"&&release==="municipalities-invoices-v1"&&exposure==="development"
          &&block_size===chunk&&Array.isArray(blocks)&&blocks.length===domains.length*size/chunk&&typeof credit==="string");
    const hashes=blocks.map((b,i)=>{
      fields(b,"domain start count sha256 gzip64");
      check(b.domain===domains[Math.floor(i*chunk/size)]&&b.start===i*chunk%size+1&&b.count===chunk);
      return b.sha256;
    });
    return digest({schema,release,exposure,block_size,domains,hashes,credit});
  }
  async function decode(b){
    check(typeof DecompressionStream==="function","compression");
    const raw=Uint8Array.from(atob(b.gzip64),v=>v.charCodeAt(0));
    const stream=new Blob([raw]).stream().pipeThrough(new DecompressionStream("gzip")).getReader();
    const text=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true});
    let source="", bytes=0;
    try {
      while(true) {
        const {value,done}=await stream.read();
        if(done)break;
        bytes+=value.length;
        check(bytes<=MAX_BYTES);
        source+=text.decode(value,{stream:true});
      }
    } finally {stream.releaseLock();}
    const obj=parse(source+text.decode());
    fields(obj,"schema items");
    check(obj.schema==="veritas-development-block-v1"&&Array.isArray(obj.items)&&obj.items.length===chunk);
    check(await digest(obj)===b.sha256);
    for(const [i,v] of obj.items.entries()){
      fields(v,"domain task controls sources");
      check(v.domain===b.domain&&v.task.id===name(b.domain,b.start+i));
    }
    return obj.items;
  }
  async function verify(item){
    const c=item.task;
    check(c.rules===(item.domain==="tools"?LEDGER:TABLE));
    if(c.rules===TABLE){
      check(eq(item.controls,{failures:[],clarification:null}));
      const k=await VeritasTable.derive(c);
      check(k.state==="ready");
      const {status,value,unit,groups}=k;
      return {status,value,unit,groups};
    }
    const matches=VeritasLedger.select(c);
    const target=matches.length===1?matches[0]:item.controls.clarification;
    const status=target?"paid":matches.length?"clarify":"missing";
    const run=await VeritasSim.run(c,"exact",item.controls);
    check(run.result.status==="pass"&&run.result.expected===status&&run.result.target===target);
    return {status,target,matches};
  }
  function open(asset,pin){
    const cache=new Map();
    let identity;
    return async (domain,n)=>{
      const id=name(domain,n);
      identity??=manifest(asset);
      check(await identity===pin);
      const index=domains.indexOf(domain)*size+n-1, part=Math.floor(index/chunk);
      if(!cache.has(part)){
        if(cache.size>=4)cache.delete(cache.keys().next().value);
        cache.set(part,decode(asset.blocks[part]));
      }
      const item=structuredClone((await cache.get(part))[index%chunk]);
      check(item.task.id===id);
      return item;
    };
  }
  return Object.freeze({domains:Object.freeze(domains),size,name,manifest,decode,open,verify});
})();
