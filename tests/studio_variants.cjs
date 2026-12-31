"use strict";
const fs=require("node:fs"),path=require("node:path");
if (!global.crypto) global.crypto=require("node:crypto").webcrypto;
for(const name of ["contracts","tables","variants"])require(path.join(__dirname,"..","veritas","studio","web",name+".js"));
(async()=>{
  for(const c of JSON.parse(fs.readFileSync(0,"utf8"))){
    const key=await VeritasTable.derive(c);
    const recipes=VeritasVariants.available(c,key);
    const proofs={};
    for(const recipe of recipes) {
      const record=await VeritasVariants.variant(c,recipe);
      await VeritasVariants.verify(c,record);
      proofs[recipe]=await VeritasFile.digest(record);
    }
    process.stdout.write(JSON.stringify(proofs)+"\n");
  }
})().catch(err=>{console.error(err);process.exitCode=1;});
