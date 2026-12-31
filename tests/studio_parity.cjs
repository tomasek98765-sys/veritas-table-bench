"use strict";
const fs = require("node:fs");
const path = require("node:path");
if (!global.crypto) global.crypto = require("node:crypto").webcrypto;
const root = path.join(__dirname, "..", "veritas", "studio", "web");
require(path.join(root, "contracts.js"));
require(path.join(root, "ledger.js"));
const F = VeritasFile, L = VeritasLedger;
async function score(row) {
  try {
    if (typeof row === "string") return F.parse(row);
    const c = await F.unseal(row.case, F.CASE), t = await F.unseal(row.trace, F.TRACE);
    const report = await L.evaluate(c, t);
    return {report: await F.seal(report), reader:await L.reader(c)};
  } catch (e) {
    return {invalid:true};
  }
}
(async () => {
  for (const row of JSON.parse(fs.readFileSync(0, "utf8"))) {
    process.stdout.write(JSON.stringify(await score(row)) + "\n");
  }
})().catch(err => {console.error(err); process.exitCode = 1;});
