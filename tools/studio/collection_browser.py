"""Exercise the fixed development set without writing into the editable workspaces."""
from __future__ import annotations

from hashlib import sha256
import json

from playwright.sync_api import sync_playwright

from .fixture import build, launch

from veritas.studio import catalog as cat, catalog_cli, ledger, reports, runner
from veritas.studio.contracts import loads, unseal
from .browser import download, layout, require, visit

WIDTHS = (320, 360, 390, 540, 768, 940, 960, 1024, 1152, 1280, 1440)
CASES = ("cite-0100", "read-0014", "gap-0148", "gap-0940", "gap-1000", "calc-0774", "calc-0800",
         "cite-06", "act-0890", "act-0808", "act-01", "act-1000")


def wait_id(page, case):
    page.wait_for_function("v=>document.querySelector('#catalog-case-id')?.textContent===v", arg=case)


def select(page, case):
    d, n = cat.locate(case)
    if page.locator("#catalog-domain").input_value() != d:
        page.locator("#catalog-domain").select_option(d)
        wait_id(page, cat.case_name(d, 1))
    value = page.locator("#catalog-number")
    value.fill(str(n))
    if page.viewport_size["width"] < 660:
        page.locator("#catalog-go").tap()
    else:
        value.press("Enter")
    wait_id(page, case)


def check_exports(page, case):
    files = catalog_cli.export(case)
    for name, path in (("catalog-case", "operator/case.json"), ("catalog-messages", "reader/messages.json"),
                       ("catalog-operator", "operator/assignment.json"), ("catalog-credit", "CREDIT.txt")):
        if path == "CREDIT.txt" and case.startswith("act"):
            continue
        require(download(page, name) == files[path], (case, name, "different reader/operator inputs"))


def audit_table(page, case, activate):
    task = cat.get(case)
    key = cat.answer(task)
    require(page.locator("#facts tbody tr").count() == len(task["task"]["rows"]), case)
    require(page.locator(".check-cell").count()==0 and page.locator("#private-key").count()==0, "fixed rules")
    require(page.locator(".source-notes dd").count() == len(task["sources"]), "source coverage")
    if case == "cite-0100":
        for name, text in (("value","59"),("unit","people"),("ids","R3")):
            page.locator("#answer-"+name).fill(text)
        activate("answer-grade")
        page.locator("#table-verdict.fail").wait_for()
        r = json.loads(download(page, "share"))["rows"][0]
        require(r["origin"]=="manual" and r["value_ok"] and r["unit_ok"]
                and not r["citations_ok"] and r["first"]=="excluded_citation", "wrong reason")
        raw = download(page, "share-html")
        require(b"R3" not in raw and b"548901" not in raw and b"people" not in raw, "redaction")
    activate("reveal-key")
    page.locator("#private-key").wait_for()
    if key["status"]=="answer":
        require(key["value"] in page.locator("#key-value").inner_text(),case)
    for i, ids in enumerate(key["groups"]):
        if i:
            activate("proof-next")
            page.wait_for_function("ids=>JSON.stringify([...document.querySelectorAll('#key-ids bdi')].map(e=>e.textContent))===JSON.stringify(ids)",arg=ids)
        require(page.locator("#key-ids bdi").all_text_contents()==ids, (case,"proof"))
    activate("answer-reference")
    page.locator("#table-verdict.pass").wait_for()
    row = json.loads(download(page, "share"))["rows"][-1]
    require(row["origin"]=="scripted" and row["status"]=="pass", "scripted provenance")
    layout(page, case)


def audit_tools(page, case, activate):
    item = cat.get(case)
    c = item["task"]
    for i, policy in enumerate((runner.amount_first, runner.exact)):
        expected = runner.run(c, policy, **item["controls"])
        if i:
            activate("rerun")
            page.locator(".practice-actions #rerun .i-back").wait_for()
        trace = unseal(loads(download(page, "save-trace")))
        require(trace == expected["trace"], (case, "trace", i))
        grade = ledger.evaluate(c, trace)
        require(json.loads(download(page, "share")) == reports.share([dict(grade,mode="fresh")]), (case,"grade",i))
        layout(page, case)
    activate("rerun")
    page.locator(".practice-actions #rerun .i-play").wait_for()
    require(unseal(loads(download(page, "save-trace"))) ==
            runner.run(c,runner.amount_first,**item["controls"])["trace"], "restored initial simulation")


def main():
    html = build()
    with sync_playwright() as pw:
        browser = launch(pw)
        for width in WIDTHS:
            fragment = ("en" if width==1280 else "cs")+"/benchmark/cite-0100"
            with visit(browser,html,fragment,width=width) as page:
                wait_id(page,"cite-0100")
                page.locator("#exports summary").click()
                layout(page,"catalog dropdown")
                require(page.locator(".practice-exports .menu-pop").evaluate(
                    "e=>e.getBoundingClientRect().left>=0 && e.getBoundingClientRect().right<=document.documentElement.clientWidth"),"menu overflow")
                page.keyboard.press("Escape")
                if width not in (320, 1280):
                    continue

                def activate(key):
                    b=page.locator("#"+key)
                    if width < 660:
                        b.tap()
                    else:
                        b.press("Enter")
                for case in CASES:
                    select(page,case)
                    layout(page,case)
                    if width==1280 or case in ("cite-0100","act-0808"):
                        check_exports(page,case)
                    if case.startswith("act"):
                        audit_tools(page,case,activate)
                    else:
                        audit_table(page,case,activate)
                require(page.locator("#catalog-next").is_disabled(), "end boundary")
                activate("catalog-back")
                wait_id(page,"act-0999")
                activate("catalog-next")
                wait_id(page,"act-1000")
                activate("catalog-pilot")
                page.locator("#pilot-small").wait_for()
                activate("catalog-open")
                wait_id(page,"act-1000")
                select(page,"cite-0100")
                require(len(json.loads(download(page,"share"))["rows"])==2,"history lost")
                activate("nav-agent")
                page.locator("#invoices .forbidden[data-invoice='F-182']").wait_for()
                activate("nav-studio")
                page.locator("#facts [data-row='P1']").wait_for()
                page.locator("#answer-value").fill("123")
                activate("nav-benchmark")
                wait_id(page,"cite-0100")
                require(page.locator("#answer-value").input_value()=="59","workspaces mixed")
                activate("nav-studio")
                page.locator("#answer-value").wait_for()
                require(page.locator("#answer-value").input_value()=="123","edited draft lost")
        print(json.dumps(dict(browser=browser.version, sha256=sha256(html).hexdigest(),
                              collection=cat.COLLECTION, widths=WIDTHS, samples=CASES,
                              requests=0, touch=True, keyboard=True, reader_export_parity=True)))
        browser.close()


if __name__ == "__main__":
    main()
