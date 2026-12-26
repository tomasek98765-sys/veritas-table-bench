// Only a deliberate menu selection may write a two-letter code. The workspace,
// imported replies, table and browser language list never enter persistent storage.
const WorldLocale=(()=>{
  const key="veritas-table-bench.ui-language.v1";
  const valid=code=>WorldData.codes.includes(code);
  const automatic="auto";

  function browser(nav) {
    // Intl canonicalizes regional preferences and legacy tags such as in-ID.
    // Fall through unsupported choices in the user's own order.
    let preferences=[];
    try { if (Array.isArray(nav.languages)) preferences=nav.languages.slice(); } catch {}
    try { if (nav.language) preferences.push(nav.language); } catch {}
    for (const tag of preferences) {
      if (typeof tag!=="string") continue;
      try {
        const locale=new Intl.Locale(tag);
        if (valid(locale.language)) return locale.language;
      } catch {
        if (typeof Intl.Locale!=="function" && /^[a-z]{2}(?:-[a-z0-9]{1,8})*$/i.test(tag)) {
          const code=tag.slice(0,2).toLowerCase();
          if (valid(code)) return code;
        }
      }
    }
    return "en";
  }

  function initial(win) {
    const link=win.location.hash.slice(1);
    if (valid(link)) return link;
    try {
      const saved=win.localStorage.getItem(key);
      if (valid(saved)) return saved;
    } catch { /* Some local files and private windows disallow storage. */ }
    return browser(win.navigator);
  }

  function choose(win, choice) {
    if (choice!==automatic && !valid(choice)) throw new TypeError("Unsupported language");
    let stored=false;
    try {
      if (choice===automatic) win.localStorage.removeItem(key);
      else win.localStorage.setItem(key,choice);
      stored=true;
    } catch { /* In-memory switching is always available. */ }
    // A previous shortcut must not undo the new choice on reload. If storage
    // is unavailable, the fragment can carry a manual choice on this page.
    if (!stored || valid(win.location.hash.slice(1))) {
      const fragment=choice===automatic || stored ? "#" : "#"+choice;
      try { win.history.replaceState(null,"",fragment); } catch { /* Opaque origin. */ }
    }
    return choice===automatic ? browser(win.navigator) : choice;
  }
  return Object.freeze({browser,initial,choose,automatic});
})();
