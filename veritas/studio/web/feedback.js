/* A local draft. The public destination never receives any fields from Studio. */
"use strict";
globalThis.VeritasFeedback = (() => {
  const {btn,el,icon,t,code}=Studio;
  const forum="https://discuss.huggingface.co/t/right-number-wrong-row-would-your-table-qa-metric-catch-it/194910";
  function open(section) {
    const context=["Veritas Studio "+VData.version, code(), t("nav_"+section)].join(" · ");
    const count=el("span",{id:"feedback-count",dir:"ltr"});
    const note=el("textarea",{id:"feedback-note",dir:"auto",maxlength:240,rows:2,
      spellcheck:"false",autocomplete:"off","aria-describedby":"feedback-count feedback-privacy"});
    const draft=el("textarea",{id:"feedback-preview",readonly:true,rows:4,dir:"auto",spellcheck:"false"});
    const status=el("p",{id:"feedback-status",role:"status"});
    const copy=btn("feedback-copy","button primary",t("feedback_copy"),copyText,"copy");
    let topic="",pending=false;
    const chips=["stuck","result","bug","wording","idea"].map(key=>
      btn("feedback-"+key,"feedback-chip",t("feedback_"+key),()=>{
        topic=topic===key?"":key;
        for(const chip of chips)chip.setAttribute("aria-pressed",String(chip.id==="feedback-"+topic));
        refresh();
      },null,{"aria-pressed":"false"}));
    function refresh() {
      const detail=note.value.trim();
      count.textContent=note.value.length+" / "+note.maxLength;
      draft.value=[context,topic && t("feedback_"+topic),detail].filter(Boolean).join("\n");
      status.textContent="";
      copy.disabled=pending || !(topic || detail);
    }
    async function copyText() {
      if(pending)return;
      const text=draft.value;
      pending=true;
      copy.setAttribute("aria-busy","true");
      try {
        await navigator.clipboard.writeText(text);
        if(modal.open && draft.value===text)status.textContent=t("feedback_copied");
      } catch {
        if(modal.open && draft.value===text) {
          draft.focus({preventScroll:true});
          draft.select();
          status.textContent=t("feedback_manual");
        }
      } finally {
        pending=false;
        copy.removeAttribute("aria-busy");
        copy.disabled=!(topic || note.value.trim());
        if(modal.open && status.textContent) {
          actions.scrollIntoView({block:"nearest"});
          status.scrollIntoView({block:"nearest"});
        }
      }
    }
    note.addEventListener("input",refresh);
    const actions=el("div",{class:"feedback-actions"},copy,
      el("a",{href:forum,target:"_blank",rel:"noopener noreferrer",referrerpolicy:"no-referrer"},
        t("feedback_forum"),icon("external")));
    const modal=el("dialog",{id:"feedback","aria-labelledby":"feedback-title",onclose:()=>modal.remove()},
      el("div",{class:"panel-head"},
        el("h2",{id:"feedback-title"},icon("message"),t("feedback")),
        btn("feedback-close","icon-button",null,()=>modal.close(),"bad",{"aria-label":t("old_close")})),
      el("div",{class:"feedback-body"},
        el("p",{id:"feedback-prompt"},t("feedback_prompt")),
        el("div",{class:"feedback-choices",role:"group","aria-labelledby":"feedback-prompt"},chips),
        el("div",{class:"field"},el("span",{class:"feedback-meta"},
          el("label",{for:note.id},t("feedback_note")),count),note),
        el("p",{id:"feedback-privacy",class:"caption"},icon("lock")," ",t("feedback_privacy")),
        el("div",{class:"field feedback-draft"},el("span",{},
          el("label",{for:draft.id},t("feedback_preview"))),draft,status),
        actions));
    refresh();
    document.body.append(modal);
    modal.showModal();
    chips[0].focus();
  }
  return Object.freeze({open});
})();
