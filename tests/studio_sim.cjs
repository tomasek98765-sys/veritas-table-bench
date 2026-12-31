"use strict";
const fs = require("node:fs");
const path = require("node:path");
if (!global.crypto) global.crypto=require("node:crypto").webcrypto;
for (const name of ["contracts","ledger","simulator"])
  require(path.join(__dirname, "..", "veritas", "studio", "web", name+".js"));
(async () => {
  const cases=JSON.parse(fs.readFileSync(0,"utf8"));
  for (const x of cases) {
    const run=x.trace ? await VeritasSim.reduce(x.task,x.trace,x.policy) :
        await VeritasSim.run(x.task,x.policy,x.options);
    process.stdout.write(JSON.stringify(run)+"\n");
  }
})().catch(err=>{console.error(err);process.exitCode=1;});
