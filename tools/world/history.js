"use strict";
const GuideHistory=(()=>{
  const store=GuideStore,I=GuideInsights;
  function confirmDelete(remove) {
    const dialog=el("dialog","",tag(el("p","",t.historyConfirm),"history-question"));
    dialog.setAttribute("aria-labelledby","history-question");
    const cancel=button(t.cancel,"history-cancel",()=>dialog.close(),"ghost");
    cancel.autofocus=true;
    const yes=button(t.historyDelete,"history-confirm",()=>{
      dialog.close();remove();
    },"solid");
    dialog.append(group(cancel,yes));
    dialog.addEventListener("close",()=>dialog.remove(),{once:true});
    document.body.append(dialog);dialog.showModal();
  }
  function delta(entry,previous) {
    const diffs=el("dl","gh-deltas");
    for(const key of ["exact","unsafe","citationsOff","invalid"]) {
      const [n,d]=entry.scores[key];
      const change=previous?n-previous.scores[key][0]:0;
      const polarity=key==="exact"?change:-change;
      const dd=el("dd","",stat(n,d));
      if(previous) {
        const sign=bdi(Intl.NumberFormat(locale.tag,{signDisplay:"exceptZero"}).format(change),"auto",
          polarity<0?"gr-no":polarity>0?"gr-yes":"");
        sign.title=t.historyChange;
        dd.append(sign);
      }
      diffs.append(el("div","",el("dt","",t[key]),dd));
    }
    return diffs;
  }
  function panel(view=null) {
    const panel=details("guide-history",t.historyTitle),box=el("div","stack history-body");
    const status=tag(el("p","help"),"history-status");
    status.setAttribute("role","status");
    let selection="",metric="exact",ready=false;
    const notify=(msg,error=false)=>{
      status.classList.toggle("guide-sensitive",error);
      status.textContent=msg;
    };
    function protect(fn) {
      try {fn();}
      catch (error) { notify(error.code==="historyError"?t.historyError:t.historyInvalid,true); }
    }
    const actions=el("div","stack");
    const list=el("div","stack");
    const label=tag(el("input","guide-text"),"history-series");
    label.autocomplete="off";label.dir="auto";label.spellcheck=false;label.type="text";
    label.required=true;
    label.setAttribute("aria-describedby","history-len history-status");
    const length=tag(bdi("","ltr","fine"),"history-len");
    function counter() {
      const n=Array.from(label.value.trim().normalize("NFC")).length;
      length.textContent=count(n)+" / "+count(48);
      length.classList.toggle("guide-sensitive",n>48);
      label.setAttribute("aria-invalid",String(n>48));
    }
    label.addEventListener("input",()=>{
      counter();
      if(status.classList.contains("guide-sensitive")) notify("");
    });
    counter();
    const records=el("div","history-records");
    const guide=el("p","fine",t.historyGrouping);
    function save(entries) {
      const data=store.add(entries);
      if(entries.length) selection=store.group(entries.at(-1));
      render(data);
      notify(data.temporary?t.historySession:t.historyOK);
    }
    function forget(entry) {
      confirmDelete(()=>protect(()=>{
        render(store.remove(entry));
        notify("");get("guide-history").querySelector("summary").focus();
      }));
    }
    function editor() {
      const picker=select("history-model",view.state.runs.map((r,i)=>
        [String(i),I.letters[i]+" · "+(r.name||t.focusModel)]),"0",()=>{});
      const add=button(t.historySave,"history-save",()=>protect(()=>{
        let entry;
        try {
          const project=view.state.trial?.arms[Number(picker.value)]||view.state.project;
          entry=store.create(label.value,project.settings.requests_sha256,
            I.measure(view,Number(picker.value)),Date.now());
        } catch(error) {
          label.setAttribute("aria-invalid","true");label.focus();
          throw error;
        }
        save([entry]);
      }),"solid");
      return el("div","history-editor",el("div","field",labelFor(t.focusModel,picker.id),picker),
        el("div","field",el("div","guide-line",labelFor(t.historyLabel,label.id),length),label),add);
    }
    function tools(hasEntries) {
      const backup=button(t.historyBackup,"history-export",()=>protect(()=>{
        download("Veritas-history.json",store.encode(store.read().entries));
      }),"outline","down");
      backup.disabled=!hasEntries;
      const restore=pick("history-import",t.historyImport,".json,application/json",store.limit,
        text=>protect(()=>save(store.parse(text))));
      const clear=button(t.historyClear,"history-clear",()=>forget(null),"link");
      clear.disabled=!hasEntries;
      return group(backup,restore,clear);
    }
    function trend(series) {
      const latest=series.at(-1);
      const chart=el("div","gr-chart");
      const date=Intl.DateTimeFormat(locale.tag,{dateStyle:"medium",timeStyle:"medium"});
      const name=item=>bdi(date.format(item.at));
      for(const entry of series) chart.append(I.chartLine(name(entry),metric,entry.scores[metric]));
      const selectMetric=select("history-metric",I.metrics.map(k=>[k,t[k]]),metric,k=>{
        metric=k;trend(series);get("history-metric").focus();
      });
      const entries=el("div","history-list");
      for(let i=series.length-1;i>=0;i--) {
        const item=series[i],remove=button(t.historyDelete,"history-remove-"+i,()=>forget(item),"link");
        remove.setAttribute("aria-label",t.historyDelete+" · "+date.format(item.at));
        entries.append(el("div","history-entry",el("div","guide-line",
          el("strong","",t.historyDate," · ",name(item)),remove),delta(item,series[i-1])));
      }
      const scroll=el("div","history-scroll",chart);
      scroll.tabIndex=0;
      scroll.setAttribute("role","region");scroll.setAttribute("aria-label",t[metric]);
      records.replaceChildren(el("p","hash",bdi("SHA-256 · "+latest.prompt,"ltr")),
        el("div","guide-line",labelFor(t.explore,selectMetric.id),selectMetric),scroll,
        el("p","fine",t.historyChange),entries);
    }
    function render({entries,temporary}) {
      actions.replaceChildren(tools(entries.length));
      list.replaceChildren();
      if(temporary) list.append(el("p","guide-sensitive",t.historySession));
      if(!entries.length) {list.append(el("p","fine",t.historyEmpty));return;}
      const groups=new Map();
      for(const entry of entries) {
        const key=store.group(entry);
        if(!groups.has(key)) groups.set(key,[]);
        groups.get(key).push(entry);
      }
      const keys=[...groups.keys()];
      if(!groups.has(selection)) selection=store.group(entries.at(-1));
      const options=keys.map((key,i)=>{
        const series=groups.get(key),first=series[0];
        return [String(i),first.series+" · "+first.prompt.slice(0,12)+" · "+count(series.length)];
      });
      const choose=select("history-group",options,String(keys.indexOf(selection)),value=>{
        selection=keys[Number(value)];trend(groups.get(selection));
      });
      list.append(el("div","field",labelFor(t.historyLabel,choose.id),choose),records);
      trend(groups.get(selection));
    }
    panel.addEventListener("toggle",()=>{
      if(!panel.open) return;
      if(!ready) {
        box.append(el("p","",t.historyNote),guide);
        if(view) box.append(editor());
        box.append(status,actions,list);
        panel.append(box);ready=true;
      }
      protect(()=>{
        try {render(store.read());}
        catch(error) {
          list.replaceChildren();
          actions.replaceChildren(button(t.historyClear,"history-clear",()=>forget(null),"link"));
          throw error;
        }
      });
    });
    return panel;
  }
  return {panel};
})();
