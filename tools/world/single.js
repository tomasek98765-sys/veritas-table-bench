// The quick test and the recording use the same raw-reply parser and scorer.
function checkSingle(data, output) {
  const {item,request}=data;
  if (output.length>WorldData.limits.output) throw new WorldCore.Problem("size");
  const project={settings:{languages:[item.lang]},cases:[item],requests:[request]};
  // Keep the entire first reply opaque, including any fences, extra lines or wrong ID.
  const answers=WorldCore.jsonl([{id:request.id,prompt_sha256:request.prompt_sha256,
    outcome:"response",output}]);
  return WorldCore.score(project,{answers}).items[item.id];
}
