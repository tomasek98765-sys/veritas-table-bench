// Run the same offline CSV builder and ZIP writer without a DOM.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {webcrypto} = require("node:crypto");
const sandbox = vm.createContext({crypto:webcrypto,TextEncoder,TextDecoder});
for (const name of ["score","csv","packet","build"]) {
  const script=fs.readFileSync(path.join(__dirname,"..","veritas","assets",name+".js"),"utf8");
  vm.runInContext(script,sandbox,{filename:name+".js"});
}
const [csv,builder,packet] = vm.runInContext("[VeritasCSV,VeritasBuild,VeritasPacket]",sandbox);

async function run(input) {
  try {
    const {tables,guide,lang,track,version,encoding,delimiter,columns,decimalComma} = input;
    const rows = tables.map(text=>{
      const source = csv.parse(csv.decode(Buffer.from(text,"base64"),encoding),delimiter);
      return csv.select(source,columns || csv.fields,decimalComma);
    });
    const {report,index}=await builder.build(rows,lang,track,version);
    const zip=packet.reader(report,guide);
    return {report,index,zip:Buffer.from(zip).toString("base64")};
  } catch (e) {
    if (!e.code) throw e;
    return {error:e.code,row:e.row};
  }
}
async function main(){
  const output=[];
  for(const input of JSON.parse(fs.readFileSync(0,"utf8"))) output.push(await run(input));
  process.stdout.write(JSON.stringify(output));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
