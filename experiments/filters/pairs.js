/* Pure pairing and rendering inputs. A case refers to one table, language and selector.
   Orders use two prompts in one view. Filters use the same question in two views. */
"use strict";
const FilterPairs = (() => {
  const conditions = ["name_missing", "code_missing", "both_missing", "name_conflict", "code_conflict", "lookup", "control"];
  const contrasts = ["name", "code", "both", "control"];
  function pairKey(card, order) {
    return card.target || (order ? card.missing : card.anchor);
  }
  function pairs(data, order, lang, kind) {
    const byKey = new Map(), index = row => data.rows.findIndex(r => r.id === row);
    for (const card of data.cards) {
      if (card.lang !== lang || (order ? card.condition : card.contrast) !== kind) continue;
      const key = pairKey(card, order);
      if (!byKey.has(key)) byKey.set(key, {key});
      const pair = byKey.get(key);
      if (order) {
        pair.left = {card, prompt:card.name};
        pair.right = {card, prompt:card.code};
      } else {
        pair[card.second ? "right" : "left"] = {card, prompt:card.original};
      }
    }
    const result = Array.from(byKey.values()).sort((a,b) => index(a.key)-index(b.key));
    if (result.some(p => !p.left || !p.right)) throw Error("Incomplete comparison");
    return result;
  }
  function grade(pair, reader) {
    const a = !pair.left.prompt.replies[reader].error, b = !pair.right.prompt.replies[reader].error;
    return a ? (b ? "both" : "loss") : (b ? "gain" : "neither");
  }
  function count(list, reader) {
    const tally = {both:0,loss:0,gain:0,neither:0};
    for (const p of list) tally[grade(p, reader)]++;
    return {...tally, left:tally.both + tally.loss, right:tally.both + tally.gain, total:list.length};
  }
  function table(data, card) {
    return data.rows.filter(row => row.id !== card.missing);
  }
  function promptText(data, {card, prompt}) {
    // All keys in the wire format, including the row keys in the embedded JSON, are sorted.
    const q = {doc:card.doc, id:prompt.id, lang:card.lang, question:prompt.question};
    const packet = {document:card.doc, questions:[q], rows:table(data, card)};
    return data.intro[card.lang] + "\n" + JSON.stringify(packet) + "\n";
  }
  return {conditions, contrasts, pairKey, pairs, grade, count, table, promptText};
})();
if (typeof module !== "undefined" && module.exports) module.exports = FilterPairs;
