"use strict";
const fs=require("node:fs"),path=require("node:path");
if (!global.crypto) global.crypto=require("node:crypto").webcrypto;
for(const name of ["contracts","tables","sources"])require(path.join(__dirname,"..","veritas","studio","web",name+".js"));
async function test(x) {
  if(Object.hasOwn(x,"csv")) {
    const s=VeritasSource.parseCSV(x.csv,x.sep);
    return {sheet:s,rows:VeritasSource.project(s,x.mapping,x.options)};
  }
  const task=await VeritasFile.unseal(VeritasFile.parse(x.task)),key=await VeritasTable.derive(task);
  const reader=key.state==="ready"?await VeritasTable.reader(task):null;
  const valid=reader?VeritasTable.solution(key,key.groups.length-1):null;
  const results=[];
  for(const a of x.answers){
    const r=await VeritasTable.response(task,a,"recorded");
    results.push(await VeritasTable.score(task,r));
  }
  return {key,reader,valid,results};
}
(async()=>{
  for(const x of JSON.parse(fs.readFileSync(0,"utf8"))){
    let out;
    try {out=await test(x);} catch(e) {if(!x.invalid)throw e; out=null;}
    process.stdout.write(JSON.stringify(out)+"\n");
  }
})().catch(err=>{console.error(err);process.exitCode=1;});
