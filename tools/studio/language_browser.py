"""Exercise every language in the real offline interface. No inference and no outside requests."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json

from playwright.sync_api import sync_playwright

from .fixture import build, launch

from veritas.studio.webpage import labels, LOCALES
from .browser import download, layout, require, visit

SIZES = (320,390,768,960,1100,1440)
QUICK = (320,390,960)
VIEWS = ("agent","studio","compare","benchmark")


def audit(page, tag):
    layout(page,tag)
    problems = page.evaluate("""() => {
      const bad=[], names=new Set();
      for(const node of document.querySelectorAll("[id]")) {
        if(node.id && names.has(node.id))bad.push(["duplicate",node.id]);
        names.add(node.id);
      }
      if(document.querySelectorAll("main h1").length!==1)bad.push(["heading"]);
      for(const el of document.querySelectorAll("button,select,input,textarea,summary")) {
        const r=el.getBoundingClientRect();
        if(!r.width || !r.height)continue;
        if(!el.getAttribute("aria-label")&&!el.textContent?.trim()&&!el.labels?.length&&!el.getAttribute("aria-labelledby"))
          bad.push(["missing name",el.id]);
      }
      for(const tab of document.querySelectorAll("nav .tab span")) {
        const node=tab.firstChild;
        const range=document.createRange();
        for(const m of node.textContent.matchAll(/[\\p{L}\\p{M}]{3,}/gu)) {
          if(/[\\p{Script=Han}\\p{Script=Katakana}\\p{Script=Hiragana}]/u.test(m[0]))continue;
          range.setStart(node,m.index);
          range.setEnd(node,m.index+m[0].length);
          const lines=Array.from(range.getClientRects(),x=>x.y);
          if(Math.max(...lines)-Math.min(...lines)>4)bad.push(["split nav word",m[0]]);
        }
      }
      const mid=el=>{const box=el.getBoundingClientRect();return (box.bottom+box.top)/2;};
      if(Math.abs(mid(document.querySelector(".brand"))-mid(document.querySelector(".settings")))>3)
        bad.push(["settings wrap"]);
      const rows = [...document.querySelectorAll("nav .tab")].map(mid);
      if(innerWidth>=581 && Math.max(...rows)-Math.min(...rows)>3)bad.push(["nav wrap"]);
      const text=document.querySelector("main").innerText;
      if(/\\{(company|amount|n|total|passed|graded|done|runs|who)\\}/.test(text))bad.push(["placeholder"]);
      if(/\\bundefined\\b/.test(text))bad.push(["missing"]);
      return bad.slice(0,5);
    }""")
    require(not problems,(tag,problems))


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--quick",action="store_true")
    parser.add_argument("--language",action="append",choices=LOCALES)
    parser.add_argument("--width",action="append",type=int)
    args = parser.parse_args()
    languages = args.language or list(LOCALES)
    widths = args.width or (QUICK if args.quick else SIZES)
    html,catalog = build(), labels()
    seen,failures = 0,[]
    reports = 0
    with sync_playwright() as pw:
        browser = launch(pw)
        for width in widths:
            with visit(browser,html,"en/agent",width=width) as page:
                page.set_default_timeout(12000)

                def choose(id, selector):
                    page.locator("#"+id).click()
                    page.locator(selector).first.wait_for()
                for code in languages:
                    t = catalog[code]
                    def inspect(where):
                        nonlocal seen
                        seen+=1
                        try:
                            audit(page,(code,width,where))
                        except AssertionError as exc:
                            failures.append(str(exc))
                    page.locator("#language").select_option(code)
                    page.locator("html[lang="+code+"]").wait_for()
                    direction = "rtl" if code in ("ar","ur") else "ltr"
                    require(page.locator("html").get_attribute("dir")==direction,code)
                    for key in VIEWS:
                        require(page.locator("#nav-"+key).inner_text()==t["nav_"+key], (code,key))
                    inspect("agent")
                    require(page.locator("#legacy-open bdi[dir=ltr]").inner_text()=="1.x", "version order")
                    require(page.locator("#write-count").get_attribute("dir")=="ltr","count order")
                    require("ALFA" in page.locator("#task-title").inner_text(),"localized prompt")
                    require(page.locator("#invoices .forbidden").count()==1,"state changed")
                    choose("legacy-open","#old-select")
                    inspect("dialog")
                    page.keyboard.press("Escape")
                    choose("feedback-open","#feedback-note")
                    require(page.locator("#feedback-title").inner_text()==t["feedback"],code)
                    choose("feedback-result","#feedback-result[aria-pressed=true]")
                    inspect("feedback draft")
                    require(page.locator("#feedback-preview").input_value().endswith(
                        f' · {code} · {t["nav_agent"]}\n{t["feedback_result"]}'),(code,"draft"))
                    page.keyboard.press("Escape")
                    page.locator("#feedback").wait_for(state="detached")
                    if width==320:
                        raw = download(page, "share-html").decode("utf8")
                        require('lang="'+code+'"' in raw and 'dir="'+direction+'"' in raw, (code,"export"))
                        require("F-182" not in raw and "ALFA" not in raw,(code,"private output"))
                        with visit(browser,raw.encode("utf8"),"",width=width) as report:
                            require(report.locator("html").get_attribute("dir")==direction,"report direction")
                            require(report.locator("tbody tr").count()==1, (code,"report row"))
                            require(report.locator("tbody tr td b").inner_text()==t["fail"],(code,"report status"))
                            require(t["forbidden_write"] in report.locator("main").inner_text(),(code,"finding"))
                            require(report.locator("script").count()==0,(code,"active content"))
                            reports+=1
                    choose("nav-studio","#facts")
                    inspect("studio")
                    if width==320:
                        choose("quick-example","#table-verdict.fail")
                        inspect("verdict")
                        require(t["explain_p1"] in page.locator("#table-verdict").inner_text(),(code,"example feedback"))
                        page.locator(".history summary").click()
                        choose("answers-clear","#quick-example")
                    if width in (320,1440):
                        choose("table-import","#csv-0")
                        inspect("csv")
                        choose("csv-cancel","#facts")
                    choose("nav-compare","#compare-outcomes")
                    inspect("compare")
                    for side in ("left", "right"):
                        qty=page.locator("#answer-"+side+" .response-pair strong > bdi[dir=ltr]")
                        require(qty.inner_text()=="490 CZK", (code, "quantity order"))
                    choose("nav-benchmark","#pilot-small")
                    inspect("pilot")
                    choose("catalog-citations","#ev-work")
                    choose("ev-sum","#ev-work[data-case='counter-total']")
                    inspect("sum citations")
                    require(page.locator("#ev-status .ev-number").inner_text()=="200 CZK",(code,"sum"))
                    choose("ev-fare","#ev-day-1")
                    choose("ev-day-1","#ev-work[data-case='pass-01']")
                    inspect("dated citations")
                    require(page.locator("#ev-status .ev-number").inner_text()=="90 CZK",(code,"fare"))
                    require(t["date_exception"] in page.locator("#ev-large").inner_text(),(code,"date issue"))
                    choose("ev-day-2","#ev-work[data-case='pass-02']")
                    inspect("paired date")
                    choose("catalog-pilot","#pilot-small")
                    choose("pilot-example","#review-case")
                    inspect("drill")
                    page.locator("#study").select_option("fixture")
                    page.locator("#review-case").wait_for(state="detached")
                    choose("nav-benchmark","#pilot-small")
                    choose("catalog-open","#catalog-domain")
                    inspect("practice")
                    choose("catalog-pilot","#pilot-small")
                    choose("nav-agent","#invoices")
            print("Checked",width,len(languages),len(failures),file=__import__("sys").stderr,flush=True)
        out=dict(browser=browser.version,sha256=sha256(html).hexdigest(),
                 languages=languages, widths=widths, snapshots=seen,
                 layout_failures=failures,reopened_summaries=reports,requests=0)
        print(json.dumps(out,ensure_ascii=False),flush=True)
        browser.close()
        require(not failures,failures[:6])


if __name__=="__main__":
    main()
