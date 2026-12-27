// The quick test and the recording use the same raw-reply parser and scorer.
function checkSingle(data, output) {
  const {item,request}=data;
  const project={settings:{languages:[item.lang]},cases:[item],requests:[request]};
  return WorldCore.scoreReply(project,output).items[item.id];
}

// Keep the last accepted draft intact. Never truncate a model's first reply.
function replyField(id,draft,label,invalidate) {
  const limit=WorldData.limits.output;
  const tooLarge=s=>s.length>limit||(s.length*3>limit&&WorldCore.bytes(s)>limit);
  const warn=()=>displayError(WorldCore.Problem.size(limit));
  const field=textArea(id,draft.text,label,value=>{
    // Some mobile keyboards and paste operations do not supply a cancelable beforeinput.
    if (tooLarge(value)) {
      field.value=draft.text;
      warn();
      return;
    }
    draft.text=value;
    wrap();
    invalidate();
    if (S.warnings) {S.warnings=null; notice();}
  },4);
  function wrap() {
    // Avoid reflowing a multi-megabyte line on each edit or viewport change.
    const mode=draft.text.length>65536?"off":"soft";
    if (field.wrap!==mode) field.wrap=mode;
  }
  wrap();
  field.placeholder="JSON";
  field.addEventListener("beforeinput",event=>{
    if (!event.cancelable||event.inputType!=="insertFromPaste"||typeof event.data!=="string") return;
    const a=field.selectionStart,b=field.selectionEnd;
    if ((draft.text.length+event.data.length-(b-a))*3<=limit) return;
    const text=event.data.replace(/\r\n?/g,"\n");
    if (tooLarge(draft.text.slice(0,a)+text+draft.text.slice(b))) {
      event.preventDefault();
      warn();
    }
  });
  return field;
}
