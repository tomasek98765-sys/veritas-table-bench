"use strict";
// A reader sees one complete document and only public question fields.
// The plan contains no keys, pair IDs, verdicts or submitted answers.
const VeritasPrompts = (()=>{
  const end="]}\n";
  class ChatError extends Error {
    constructor(code,detail="") {
      super(code);
      this.code=code;
      this.detail=detail;
    }
  }

  function plan(data,intro,limit=8,maxBytes=24576) {
    if (data.source!=="csv" || !["text","structured"].includes(data.track))
      throw new ChatError("track");
    if (!Number.isSafeInteger(limit) || limit<=0 || !Number.isSafeInteger(maxBytes) || maxBytes<=0)
      throw new ChatError("limit");
    const enc=new TextEncoder(), size=text=>enc.encode(text).length;
    const docs=new Map();
    for (const c of data.cases) {
      const {id,doc,lang,question}=c;
      const item={id,doc,lang,question};
      if (data.track==="structured") item.query={id:c.query.id,label:c.query.label};
      if (!docs.has(doc)) docs.set(doc,[]);
      docs.get(doc).push(item);
    }
    const groups=[];
    for (const doc of Array.from(docs.keys()).sort()) {
      const rows=data.documents[doc].map(({id,label,value,unit})=>({id,label,value,unit}));
      const prefix=intro+"\n"+JSON.stringify({document:doc,rows}).slice(0,-1)+',"questions":[';
      const fixed=size(prefix)+size(end);
      let group,used=fixed;
      for (const item of docs.get(doc)) {
        const text=JSON.stringify(item), bytes=size(text);
        if (fixed+bytes>maxBytes) throw new ChatError("oversize",doc+" · "+item.id+" · "+(fixed+bytes)+" B");
        if (!group || group.items.length>=limit || used+1+bytes>maxBytes) {
          group={doc,prefix,items:[]};
          groups.push(group);
          used=fixed;
        }
        used+=bytes+(group.items.length ? 1 : 0);
        group.items.push({id:item.id,text});
      }
    }
    return groups;
  }

  function next(groups,answered) {
    for (let i=0;i<groups.length;i++) {
      const group=groups[i], missing=group.items.filter(q=>!answered.has(q.id));
      if (missing.length) return {index:i,doc:group.doc,cases:missing,
        text:group.prefix+missing.map(q=>q.text).join(",")+end};
    }
    return null;
  }

  function paste(value,questions) {
    const text=value.trim();
    const fenced=/^\x60\x60\x60(?:jsonl|ndjson|json)?[ \t]*\r?\n([\s\S]*?)\r?\n\x60\x60\x60$/i.exec(text);
    return VeritasScore.responses(questions,fenced ? fenced[1] : text);
  }

  function accept(session,received) {
    if (!received.size) throw new ChatError("empty");
    const enc=new TextEncoder();
    let bytes=0;
    for (const [id,row] of received) {
      if (session.answers.has(id)) throw new ChatError("duplicate",id);
      bytes+=enc.encode(JSON.stringify(row)).length+1;
    }
    // The exported JSONL must also fit when reopened as a single file.
    if (session.bytes+bytes>16*1024*1024) throw new ChatError("size");
    session.history.push({ids:Array.from(received.keys()),bytes});
    session.bytes+=bytes;
    for (const [id,row] of received) session.answers.set(id,row);
  }

  function undo(session) {
    const last=session.history.pop();
    if (!last) return;
    for (const id of last.ids) session.answers.delete(id);
    session.bytes-=last.bytes;
  }

  function lines(cases,answered) {
    return cases.filter(c=>answered.has(c.id)).map(c=>JSON.stringify(answered.get(c.id))+"\n").join("");
  }

  return Object.freeze({plan,next,paste,accept,undo,lines});
})();
