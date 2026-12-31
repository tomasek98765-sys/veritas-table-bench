// Only the hosted edition can navigate to the preserved 1.9 application.
(() => {
  const prior=VeritasShortcut(location.search,location.hash,SiteData.options);
  if(prior && ["https:","http:"].includes(location.protocol)) {
    const target=new URL(prior,location.href);
    if(target.origin===location.origin) {
      location.replace(target.href);
      return;
    }
  }
  const {el,code}=Studio;
  function link(id,href,title) {
    return el("a",{id,href,target:"_blank",rel:"noopener noreferrer"},title);
  }
  const bar=el("nav",{id:"editions",class:"wrap","aria-label":"Veritas"});
  const repo="https://github.com/tomasek98765-sys/veritas-table-bench";
  document.getElementById("foot").after(bar);
  function refresh() {
    const current=code();
    if(bar.lang===current) return;
    bar.lang=current;
    const [download,first]=SiteData.links[current];
    bar.replaceChildren(
      link("site-download",repo+"/releases/latest",download),
      link("site-classic","classic.html#"+current,first),
      link("site-source",repo,el("bdi",{dir:"ltr"},"GitHub")));
  }
  new MutationObserver(refresh).observe(document.documentElement,{attributes:true,attributeFilter:["lang"]});
  Studio.start().then(refresh);
})();
