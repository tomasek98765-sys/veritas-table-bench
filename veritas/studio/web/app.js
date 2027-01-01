"use strict";
globalThis.Studio = (() => {
  const {check,parse,canonical,seal,unseal,MAX_BYTES} = VeritasFile;
  const {locale,labels,version} = VData;
  const pages = new Map(), byId = id => document.getElementById(id);
  const preferred = navigator.language.toLowerCase().split("-")[0];
  const initial = (location.hash.slice(1)||document.body.dataset.start||"").split("/");
  let lang = Object.hasOwn(locale,initial[0]) ? initial[0] :
    Object.hasOwn(locale,preferred) ? preferred : "en";
  let section = initial[1] || "agent", timer, serial=0;
  const code = () => lang;
  const t = (id,args={}) => {
    const phrase = Object.hasOwn(labels[lang],id) ? labels[lang][id] : undefined;
    if (typeof phrase !== "string") throw new Error("Missing UI label " + id);
    const translated=["ar","ur"].includes(lang)?phrase.replaceAll("1.x","\u20661.x\u2069"):phrase;
    return translated.replace(/\{(\w+)\}/g, (all,name)=> Object.hasOwn(args,name) ? String(args[name]) : all);
  };
  function el(tag, props={}, ...children) {
    const e=document.createElement(tag);
    for (const [k,v] of Object.entries(props)) {
      if (v === null || v === undefined || v === false) continue;
      if (k.startsWith("on") && typeof v === "function") e.addEventListener(k.slice(2), v);
      else if (k==="class") e.className=v;
      else e.setAttribute(k,v===true ? "" : v);
    }
    for (const node of children.flat(Infinity)) {
      if (node!==null && node!==undefined && node!==false) e.append(node);
    }
    return e;
  }
  function quantity(value,unit) {
    return el("bdi",{dir:"ltr"},el("bdi",{dir:"ltr"},value)," ",el("bdi",{},unit));
  }
  // Only a unique proof admits an unambiguous list of missing and surplus rows.
  function proofDiff(key,answer,result) {
    if(result.citations_ok!==false||key?.groups.length!==1)return null;
    const need=new Set(key.groups[0]),given=new Set(answer.citations);
    const line=(label,ids)=>ids.length?el("div",{class:"ev-diff"},t(label),
      ids.map(id=>el("bdi",{class:"ref",dir:"ltr"},id))):null;
    return [line("ev_missing",[...need].filter(id=>!given.has(id))),
      line("ev_extra",[...given].filter(id=>!need.has(id)))];
  }
  function icon(id) {
    const ns="http://www.w3.org/2000/svg";
    const e=document.createElementNS(ns,"svg"), u=document.createElementNS(ns,"use");
    e.setAttribute("class","icon i-"+id);
    e.setAttribute("viewBox",id==="mark"?"0 0 32 32":"0 0 24 24");
    e.setAttribute("aria-hidden","true"); e.setAttribute("focusable","false");
    u.setAttribute("href","#i-"+id);e.append(u);
    return e;
  }
  function btn(id,cls,label,action,symbol,opts={}) {
    return el("button",{type:"button",class:cls,id,onclick:action,...opts},symbol?icon(symbol):null,
      label ? el("span",{},label):null);
  }
  function badge(status,label) {
    return el("span",{class:"badge "+status},icon(status==="pass"?"good":status==="fail"?"bad":"warning"),label);
  }
  function select(id,options,current,action,label) {
    return el("select",{id,"aria-label":label,onchange:e=>action(e.target.value)},
      options.map(([key,title])=>el("option",{value:key,selected:key===current},title)));
  }
  function flash(message,bad=false) {
    const live=byId("notice");
    clearTimeout(timer);
    live.className=bad?"error":"";
    live.textContent=message;
    timer=setTimeout(()=>{live.textContent="";},5500);
  }
  function error(e) {
    flash(t(e?.message==="crypto"?"crypto":"invalid"),true);
  }
  function save(name,bytes,mime="application/json") {
    const a=el("a",{download:name,href:URL.createObjectURL(new Blob([bytes],{type:mime}))});
    document.body.append(a);
    a.click(); a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),30000); flash(t("saved"));
  }
  async function saveJSON(name,content) {
    try {
      const raw=canonical(await seal(content))+"\n";
      check(new TextEncoder().encode(raw).length<=MAX_BYTES);
      save(name,raw);
    } catch (e) {error(e);}
  }
  async function read(file) {
    check(file && file.size<=MAX_BYTES,"size");
    const raw=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(await file.arrayBuffer());
    return unseal(parse(raw));
  }
  function loadButton(id,onImport,label=t("open_project")) {
    const picker=el("input",{type:"file",accept:".json,application/json",hidden:true,id:id+"-file",
      onchange:async()=>{
        try {if(picker.files[0]) await onImport(await read(picker.files[0]));}
        catch(e){error(e);}
        finally {picker.value="";}
      }});
    return el("div",{class:"loader"},picker,btn(id,"button subtle",label,()=>picker.click(),"open",{"aria-label":label,title:label}));
  }
  function menu(id,title,items,helper) {
    const box=el("details",{class:"menu",id},
      el("summary",{class:"button subtle","aria-label":title,title},icon("save"),el("span",{},title),icon("down")));
    box.append(el("div",{class:"menu-pop"},items.map(item=>{
      if(!item) return null;
      if(typeof item==="string") return el("strong",{class:"subhead"},item);
      return btn(item[0],"option",item[1],async()=>{
        box.open=false;box.querySelector("summary").focus();
        try {await item[2]();} catch(e){error(e);}
      },item[3] || "save");
    }),helper?el("p",{class:"caption"},helper):null));
    return box;
  }
  function header() {
    document.documentElement.lang=lang;
    document.documentElement.dir=["ar","ur"].includes(lang)?"rtl":"ltr";
    byId("skip").textContent=t("skip");
    byId("header").replaceChildren(
      el("div",{class:"brand"},icon("mark"),el("span",{},"Veritas",el("em",{}," Studio")),el("span",{class:"version"},"2.0")),
      el("nav",{"aria-label":t("navigation")},[...pages.entries()].map(([key,page])=>
        btn("nav-"+key,"tab",t("nav_"+key),()=>go(key),page.icon,{"aria-current":key===section?"page":null}))),
      el("div",{class:"settings"},
        el("span",{class:"local"},icon("lock"),t("local")),
        btn("legacy-open","",el("bdi",{dir:"ltr"},"1.x"),()=>VeritasRecovery.dialog(),"open",{"aria-label":t("old_title"),title:t("old_title")}),
        el("label",{class:"locale"},icon("globe"),select("language",Object.entries(locale),lang,newCode=>{
          lang=newCode;
          render("language");
        },t("language")))));
    byId("foot").replaceChildren(el("span",{},"Veritas Studio · "+version+" · "+t("preview")),
      el("span",{},pages.get(section).foot ? pages.get(section).foot() : t("foot")),
      btn("feedback-open","inline",t("feedback"),()=>VeritasFeedback.open(section),"message",
        {"aria-haspopup":"dialog"}));
    document.title="Veritas Studio · "+t("nav_"+section);
  }
  async function render(focusId="",keepScroll=true,patch=null) {
    const token=++serial;
    const visible=byId("main"), page=pages.get(section);
    if(!page) return;
    try {
      const body=await page.render();
      if(token!==serial) return;
      if(patch?.(visible,body))return;
      header();
      visible.replaceChildren(...body);
      if(focusId && byId(focusId)) byId(focusId).focus({preventScroll:keepScroll});
      if(!keepScroll) window.scrollTo(0,0);
    } catch(e) {error(e);throw e;}
  }
  async function go(sectionName) {
    check(pages.has(sectionName));
    section=sectionName;
    await render("main",false);
  }
  document.addEventListener("keydown",ev=>{
    if(ev.key==="Escape") for(const item of document.querySelectorAll("details.menu[open]")) {
      item.open=false;item.querySelector("summary").focus();
    }
  });
  document.addEventListener("click",ev=>{
    for(const item of document.querySelectorAll("details.menu[open]")) if(!item.contains(ev.target)) item.open=false;
  });
  function register(id,page) {pages.set(id,page);}
  async function start() {
    if(!pages.has(section)) section="agent";
    await render();
  }
  return Object.freeze({byId,el,btn,badge,icon,quantity,proofDiff,select,menu,loadButton,flash,error,
    t,code,save,saveJSON,read,register,go,render,start,initial});
})();
