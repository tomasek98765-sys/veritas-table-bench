"use strict";
const fs=require("node:fs"),path=require("node:path");
if(!global.crypto)global.crypto=require("node:crypto").webcrypto;
for(const name of ["contracts","tables","ledger","variants","project","sessions","comparison"])
  require(path.join(__dirname,"..","veritas","studio","web",name+".js"));
(async()=>{
  const {protocol,items}=JSON.parse(fs.readFileSync(0,"utf8"));
  for(const item of items){
    let result;
    try {
      if(item.pair)result=await VeritasCompare.analyze(item.pair,protocol);
      else if(item.initial) result=await VeritasSession.messages(item.task,item.cfg,protocol);
      else result=await VeritasSession.replay(item.task,item.record,protocol);
    } catch(e) {if(!item.invalid)throw e; result=null;}
    process.stdout.write(JSON.stringify(result)+"\n");
  }
})().catch(err=>{console.error(err);process.exitCode=1;});
