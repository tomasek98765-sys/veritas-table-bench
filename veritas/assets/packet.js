"use strict";
// Store the reader packet uncompressed. Only generated ASCII paths enter the ZIP.
const VeritasPacket = (() => {
  const crcTable = Uint32Array.from({length:256},(_,n)=>{
    for (let i=0;i<8;i++) n = (n&1) ? (n>>>1)^0xedb88320 : n>>>1;
    return n;
  });

  function checksum(bytes) {
    let n=0xffffffff;
    for (const byte of bytes) n = (n>>>8)^crcTable[(n^byte)&255];
    return (n^0xffffffff)>>>0;
  }

  function pack(files) {
    const enc = new TextEncoder();
    const entries = files.map(([path,text])=>({name:enc.encode(path),bytes:enc.encode(text)}));
    const size = entries.reduce((sum,e)=>sum+76+2*e.name.length+e.bytes.length,22);
    if (size>8*1024*1024) throw new VeritasCSV.Problem("large");
    const result = new Uint8Array(size);
    const view = new DataView(result.buffer);
    let at = 0;
    const u16 = n=>{view.setUint16(at,n,true);at+=2;};
    const u32 = n=>{view.setUint32(at,n,true);at+=4;};
    const write = bytes=>{result.set(bytes,at);at+=bytes.length;};
    const header = e=>{
      u16(20); u16(0); u16(0); u16(0); u16(33); // Stored, 1980-01-01 at midnight.
      u32(e.crc); u32(e.bytes.length); u32(e.bytes.length); u16(e.name.length); u16(0);
    };
    for (const e of entries) {
      e.offset = at;
      e.crc = checksum(e.bytes);
      u32(0x04034b50); header(e); write(e.name); write(e.bytes);
    }
    const start = at;
    for (const e of entries) {
      u32(0x02014b50); u16(20); header(e); u16(0); u16(0); u16(0);
      u32(0x01800000); u32(e.offset); write(e.name);
    }
    const length = at-start;
    u32(0x06054b50); u16(0); u16(0); u16(entries.length); u16(entries.length);
    u32(length); u32(start); u16(0);
    return result;
  }

  function reader(data,guide) {
    const names = new Set();
    const questions = data.cases.map(c=>{
      const {id,doc,lang,question} = c;
      if (!/^[a-z0-9][a-z0-9-]*$/.test(doc) || doc.length>180) throw new VeritasCSV.Problem("document");
      names.add(doc);
      const item = {id,doc,lang,question};
      if (data.track==="structured") item.query = {id:c.query.id,label:c.query.label};
      return JSON.stringify(item)+"\n";
    });
    const files = [["TASK.txt",guide],["questions.jsonl",questions.join("")]];
    for (const doc of Array.from(names).sort())
      files.push(["documents/"+doc+".csv",VeritasCSV.standard(data.documents[doc])]);
    return pack(files);
  }
  return Object.freeze({reader});
})();
