"use strict";
const fs=require("node:fs"),path=require("node:path");
const root=path.join(__dirname,"..","veritas","studio","web");
const {values,crypto}=JSON.parse(fs.readFileSync(0,"utf8"));
Object.defineProperty(globalThis,"crypto",{configurable:true,value:crypto?require("node:crypto").webcrypto:undefined});
globalThis.Studio={};
for(const name of ["classic","contracts","tables","variants","project","legacy"])require(path.join(root,name+".js"));
(async()=>{
  const results=[];
  for(const s of values){
    try{results.push(await VeritasRecovery.inspect(s));}
    catch{results.push(null);}
  }
  process.stdout.write(JSON.stringify(results));
})().catch(err=>{console.error(err);process.exitCode=1;});
