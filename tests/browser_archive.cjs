// Feed saved Python reports through the exact browser verification and save logic.
const {webcrypto}=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const context=vm.createContext({crypto:webcrypto,TextEncoder,TextDecoder});
for (const name of ["score","csv","build","archive"]) {
  const script=fs.readFileSync(path.join(__dirname,"..","veritas","assets",name+".js"),"utf8");
  vm.runInContext(script,context,{filename:name+".js"});
}
const archive=vm.runInContext("VeritasArchive",context);
async function main(){
  const {versions,available,files}=JSON.parse(fs.readFileSync(0,"utf8"));
  const out=[];
  for(const text of files){
    try {
      const {report,selection,title,index}=await archive.open(text,available,versions);
      report.title=title;
      out.push({report:archive.save(report,selection),index});
    } catch (e) {
      if(!e.code) throw e;
      out.push({error:e.code});
    }
  }
  process.stdout.write(JSON.stringify(out));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
