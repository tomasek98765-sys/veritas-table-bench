// Load only the language preference code with an isolated fake storage object.
const assert=require("node:assert/strict");
const L=WorldLocale;
for (const [region,code] of Object.entries({
  "cs-CZ":"cs","de-AT":"de","en-GB":"en","es-MX":"es","fr-CA":"fr",
  "pt-BR":"pt","ru-RU":"ru","zh-Hans-CN":"zh","ja-JP":"ja","hi-IN":"hi",
  "bn-BD":"bn","id-ID":"id","ar-EG":"ar","ur-PK":"ur","in-ID":"id"
})) assert.equal(L.browser({languages:["fi-FI",region,"pt-PT"]}),code);
const store=new Map([["another-app","unchanged"]]);
const win={
  navigator:{languages:["bad_tag",null,"sk-SK","de-CH","en-US"],language:"fr"},
  location:{hash:""},
  history:{replaceState(_,title,fragment){win.location.hash=fragment;}},
  localStorage:{
    getItem:k=>store.get(k),
    setItem:(k,v)=>store.set(k,v),
    removeItem:k=>store.delete(k)
  }
};
const key="veritas-table-bench.ui-language.v1";
assert.equal(L.initial(win),"de");
assert.equal(store.has(key),false);
assert.equal(L.choose(win,"ja"),"ja");
assert.equal(store.get(key),"ja");
assert.equal(L.initial(win),"ja");
// Links from each README override a stored language for this visit only.
for (const code of WorldData.codes) {
  win.location.hash="#"+code;
  assert.equal(L.initial(win),code);
  assert.equal(store.get(key),"ja");
}
win.location.hash="#hi";
assert.equal(L.initial(win),"hi");
assert.equal(store.get(key),"ja");
assert.equal(L.choose(win,"cs"),"cs");
assert.equal(L.initial(win),"cs");
assert.equal(L.choose(win,"auto"),"de");
assert.deepEqual([...store],[["another-app","unchanged"]]);
for (const bad of [null,"",{}, "en-GB", "constructor", "main", "ja%00", "__proto__","=table"]) {
  store.set(key,bad);
  win.location.hash="#"+bad;
  assert.equal(L.initial(win),"de");
  assert.throws(()=>L.choose(win,bad));
}
win.navigator={language:"bn-BD"};
assert.equal(L.initial(win),"bn");
win.navigator={languages:["pl-PL","csbad","fr;123"]};
assert.equal(L.initial(win),"en");
Object.defineProperty(win,"localStorage",{get(){throw new Error("blocked");}});
assert.equal(L.initial(win),"en");
assert.equal(L.choose(win,"ar"),"ar");
assert.equal(win.location.hash,"#ar");
assert.equal(L.initial(win),"ar");
assert.equal(L.choose(win,"auto"),"en");
assert.equal(L.initial(win),"en");
win.history.replaceState=()=>{throw new Error("opaque origin");};
assert.equal(L.choose(win,"zh"),"zh");
