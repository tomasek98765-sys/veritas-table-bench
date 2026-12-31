"""Exercise the actual generated app with an isolated, secure-origin Chromium fixture."""
from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from .fixture import build, launch

from veritas.studio import evaluate, reader, unseal
from veritas.studio.contracts import loads
from veritas.studio.examples import EXAMPLES, sample
from veritas.studio.reports import share
from veritas.studio.webpage import LOCALES

URL = "https://veritas.invalid/"


def require(ok, label):
    if not ok:
        raise AssertionError(label)


def layout(page,label):
    problems=page.evaluate("""() => {
       const W = document.documentElement.clientWidth;
       const errors = [];
       if(document.documentElement.scrollWidth>W+1)errors.push(["overflow",W,document.documentElement.scrollWidth]);
       for(const el of document.querySelectorAll("button,select,summary,input,textarea")) {
          const r=el.getBoundingClientRect();
          if(!r.width || !r.height || el.closest(".table-wrap,.menu-pop")) continue;
          if(r.left< -1 || r.right>W+1)errors.push(["offscreen",el.id,r.left,r.right,W]);
          if (el.matches("button,select") && (r.height<24 || r.width<24))errors.push(["size",el.id,r.width,r.height]);
          if (el.matches("button") && (el.scrollWidth>el.clientWidth+1 || el.scrollHeight>el.clientHeight+1))
             errors.push(["clipped",el.id,el.scrollWidth,el.clientWidth]);
       }
       return errors;
    }""")
    require(not problems,(label,problems[:5]))


@contextmanager
def visit(browser,html,fragment,*,width=1280,height=860):
    mobile=width<=660
    context=browser.new_context(offline=True,locale="en-US",is_mobile=mobile,has_touch=mobile,
        viewport={"width":width,"height":height},service_workers="block",reduced_motion="reduce")
    page=context.new_page()
    page.set_default_timeout(7500)
    errors=[]
    page.on("pageerror",lambda e: errors.append(str(e)[:128]))
    page.on("console",lambda msg:errors.append(msg.text[:150]) if msg.type=="error" else None)
    sent=[]
    def intercept(route):
        if route.request.url==URL and route.request.resource_type=="document" and not sent:
            sent.append("page")
            route.fulfill(status=200,content_type="text/html; charset=utf-8",body=html)
        else:
            errors.append("unexpected request "+route.request.resource_type)
            route.abort()
    context.route("**/*",intercept)
    try:
        page.goto(URL+"#"+fragment)
        page.locator("main h1").first.wait_for()
        layout(page,fragment)
        yield page
        require(sent==["page"] and not errors,errors)
    finally:
        context.close()


def download(page,key):
    # Model separate choices in the export menu. Chromium can drop the 11th
    # download in a one-second burst. Still require every event and its bytes.
    page.wait_for_timeout(200)
    page.locator("#exports summary").click()
    with page.expect_download() as waiting:
        page.locator("#"+key).click()
    return waiting.value.path().read_bytes()


def upload(page,data):
    page.locator("#import-file").set_input_files(dict(name="input.json",mimeType="application/json",buffer=data))


def agent(browser,html):
    records=[]
    for width in (320,360,390,540,768,820,960,1024,1280,1440):
        with visit(browser,html,"cs/agent/rollback",width=width) as page:
            require(page.locator("tr.forbidden").get_attribute("data-invoice")=="F-182",width)
            require(page.locator("#invoices tbody tr").count()==4,width)
            if width not in (360,1280):
                continue
            def activate(name):
                e=page.locator("#"+name)
                if width<660:
                    e.tap()
                else:
                    e.press("Enter")
            for name in ("after","before","step"):
                activate("view-"+name)
                page.locator("#view-"+name+"[aria-pressed=true]").wait_for()
                expected=0 if name!="step" else 1
                require(page.locator("tr.forbidden").count()==expected,name)
            activate("next")
            page.locator('#event-3[aria-current="step"]').wait_for()
            require(page.locator("tr.forbidden .open").count()==1,"reversal")
            activate("previous")
            page.locator('#event-2[aria-current="step"]').wait_for()
            c,t=sample("rollback")
            files={name:download(page,name) for name in ("share","save-project","save-case","save-trace","save-reader")}
            require(json.loads(files["share"])==share([evaluate(c,t)]),"summary")
            require(unseal(loads(files["save-case"]))==c and unseal(loads(files["save-trace"]))==t,"capture")
            require(unseal(loads(files["save-reader"]))==reader(c),"reader")
            require(not any(raw in files["share"] for raw in (b"ALFA", b"BETA", b"F-182", b"12500")),"redaction")
            activate("rerun")
            page.locator("#finding.pass").wait_for()
            require(page.locator("tr.allowed").get_attribute("data-invoice")=="F-184","corrected")
            activate("rerun")
            page.locator("#finding.fail").wait_for()
            activate("reduce")
            expect(page.locator("#invoices tbody tr")).to_have_count(2, timeout=7500)
            reduced=unseal(loads(download(page,"save-reduction")))
            require(len(reduced["reduced"]["rows"])==2 and reduced["runs"]==3 and reduced["reproduction"],"reduction")
            activate("rerun")
            page.locator("#reduce").wait_for()
            for name,(_,expected,_,__,___) in EXAMPLES.items():
                body=page.locator("#finding").element_handle()
                page.locator("#scenario").select_option(name)
                body.wait_for_element_state("hidden")
                require(body.evaluate("el => !el.isConnected"), "previous finding still attached")
                page.locator("#finding."+expected).wait_for()
                layout(page,(width,name))
            upload(page,files["save-project"])
            page.locator("#scenario option[value=custom]").wait_for(state="attached")
            page.locator("#finding.fail").wait_for()
            upload(page,files["save-project"].replace(b'ALFA',b'BETA'))
            page.locator("#notice.error").wait_for()
            require(page.locator("#scenario").input_value()=="custom","restore on error")
            require(unseal(loads(download(page,"save-case")))==c,"stable on invalid input")
            for language in LOCALES:
                page.locator("#language").select_option(language)
                page.locator("html[lang="+language+"]").wait_for()
                layout(page,(width,language))
                require(page.locator("#scenario").input_value()=="custom","retained task")
            records.append(dict(width=width,scenarios=len(EXAMPLES),languages=len(LOCALES),downloads=7))
    return records


def main():
    html=build()
    with sync_playwright() as pw:
        browser=launch(pw)
        try:
            proof=agent(browser,html)
            print(json.dumps(dict(browser=browser.version,sha256=sha256(html).hexdigest(),
                                  widths=10,agent=proof,external_requests=0),indent=2))
        finally:
            browser.close()


if __name__=="__main__":
    main()
