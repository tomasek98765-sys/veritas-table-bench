// Appended directly to the same core used by the standalone page.
const assert=require("node:assert/strict");
const fs=require("node:fs");
const nodeCrypto=require("node:crypto");
const offline=process.argv.includes("--offline");
if (offline) assert.notEqual(WorldIntegrity,globalThis.crypto);
const hash=s=>nodeCrypto.createHash("sha256").update(s).digest("hex");
(async()=>{
  const C=WorldCore;
  for (const n of [0,1,55,56,63,64,65,16383,16384,16385,32768,200000]) {
    const bytes=new TextEncoder().encode("a".repeat(n));
    const actual=Buffer.from(await WorldIntegrity.subtle.digest("SHA-256",bytes)).toString("hex");
    assert.equal(actual,hash(bytes),"integrity check "+n);
  }
  assert.equal(C.csv("id;label;value;unit\nA;ماء;−١٢٫٥;kg\nB;সাদা;৯.९;kg")[0].value,"-12.5");
  const matrix=JSON.parse(fs.readFileSync("matrix.json","utf8"));
  for (const [i,m] of matrix.entries()) {
    const p=await C.build(C.csv(m.csv,m.comma),m.codes,m.prompts,m.track);
    assert.equal(hash(C.jsonl(p.requests)),m.packet,"packet "+i);
    assert.equal(p.settings.requests_sha256,m.packet);
    assert.equal(hash(C.canonical(C.report(p,m.sources))),m.report,"report "+i);
    const saved=await C.save(p,m.sources);
    assert.equal(saved,m.workspace,"saved "+i);
    const {project,sources}=await C.restore(m.workspace);
    assert.deepEqual(sources,m.sources);
    assert.deepEqual(project,p);
  }
  const p=await C.build(C.csv(C.sample),["ja","de"]);
  const saved=await C.save(p,C.practice());
  for (const value of [saved+"\n",saved.slice(0,-1),saved.replace("K-17","K-77"),"[]",
    saved.replace('"project":','"project":null,"project":')]) await assert.rejects(C.restore(value));
  for (const v of ["",C.sample+"\n",C.sample.replace("Bříza","DUB"),C.sample.replace("K-22","K-45"),
    C.sample.replace("Dub","Dub\u202e"),C.sample.replace("K-17","A B"),C.sample.replace("12.4","-00.3"),
    C.sample.replace("Dub","「dub」"),C.sample.replace("Dub","x".repeat(161))]) assert.throws(()=>C.csv(v));
  for (const codes of [[],["de","de"],["bad"]]) await assert.rejects(C.build(C.csv(C.sample),codes));
  const ok=C.jsonl(C.rules(p,"both"));
  for (const s of [ok+"\n","",ok+ok,ok.replace('"id":','"id":null,"id":'),
    ok.replace('"w-','"z-')," \n"+ok]) assert.throws(()=>C.score(p,{answers:s}));
  const raw=C.jsonl(p.requests.map(r=>({id:r.id,prompt_sha256:r.prompt_sha256,
    outcome:"timeout",output:null})));
  for (const s of [raw.replace("timeout","response"),raw.replace("timeout","unsupported"),
    raw.replace('"id":','"id":"x","id":'),raw.replace('"prompt_sha256":"','"prompt_sha256":"bad')])
    assert.throws(()=>C.score(p,{answers:s}));
  console.log(matrix.length+" cases passed");
})().catch(err=>{console.error(err);process.exitCode=1;});
