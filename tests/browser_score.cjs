// Load only the checked-in evaluator. JSON fixtures arrive through stdin as data.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const code = fs.readFileSync(path.join(__dirname,"..","veritas","assets","score.js"),"utf8");
const {score,aggregate} = vm.runInNewContext(code+"\nVeritasScore");
const {cases,files,reports} = JSON.parse(fs.readFileSync(0,"utf8"));
if(reports){
  process.stdout.write(JSON.stringify(reports.map(aggregate)));
  return;
}
const results = files.map(file => {
  try {
    return score(cases,file,"Reader");
  } catch (e) {
    if (!e.code) throw e;
    return {error:e.code,line:e.line};
  }
});
process.stdout.write(JSON.stringify(results));
