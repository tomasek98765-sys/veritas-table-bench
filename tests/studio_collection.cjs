"use strict";
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const web=path.join(__dirname,"..","veritas","studio","web");
if(!global.crypto)global.crypto=require("node:crypto").webcrypto;
for(const name of ["contracts","tables","ledger","simulator","catalog"])
  require(path.join(web,name+".js"));
(async()=>{
  const F=VeritasFile, D=VeritasCatalog;
  const data=await F.unseal(F.parse(fs.readFileSync(path.join(web,"collection.json"),"utf8")));
  const pin=await D.manifest(data);
  const get=D.open(data,pin), proofs=[],readers=new Set();
  for(const domain of D.domains) for(let n=1;n<=D.size;n++){
    const item=await get(domain,n);
    const result=await D.verify(item);
    const reader=await (item.task.rules===F.TABLE?VeritasTable:VeritasLedger).reader(item.task);
    readers.add(reader.id);
    proofs.push(await F.digest(result));
    item.task.rows[0].id="BROKEN";
    if(n===1)assert.notEqual((await get(domain,n)).task.rows[0].id,"BROKEN");
  }
  await assert.rejects(get("reading",0));
  await assert.rejects(get("tools",1001));
  await assert.rejects(get("unknown",1));
  const copy=structuredClone(data);
  copy.blocks[0].gzip64=copy.blocks[1].gzip64;
  await assert.rejects(D.open(copy,pin)("reading",1));
  assert.equal(readers.size,5000);
  process.stdout.write(JSON.stringify({manifest:pin,keys:await F.digest(proofs),readers:readers.size})+"\n");
})().catch(err=>{console.error(err);process.exitCode=1;});
