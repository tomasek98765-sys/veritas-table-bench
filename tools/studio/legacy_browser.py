"""Exercise the 1.x recovery dialog against private synthetic workspaces and interrupted tests."""
from __future__ import annotations

from hashlib import sha256
import json

from playwright.sync_api import expect, sync_playwright

from .fixture import build, launch

from tests.test_studio_legacy import examples
from veritas.studio import legacy
from .browser import layout, require, visit

WIDTHS = (320, 360, 390, 540, 768, 940, 960, 1024, 1152, 1280, 1440)


def choose(page, data):
    page.locator("#old-file").set_input_files(dict(name="secret.json", mimeType="application/json", buffer=data))


def main():
    html, inputs = build(), list(examples())
    with sync_playwright() as pw:
        browser = launch(pw)
        for width in WIDTHS:
            with visit(browser,html,("en" if width==1280 else "cs")+"/agent",width=width) as page:
                def activate(key):
                    b=page.locator("#"+key)
                    if width<660:
                        b.tap()
                    else:
                        b.press("Enter")
                activate("legacy-open")
                expect(page.locator("#old-select")).to_be_focused(timeout=7500)
                layout(page,"recovery")
                choose(page,inputs[0])
                page.locator("#old-edit").wait_for()
                layout(page, "verified")
                if width not in (320,1280):
                    continue
                page.keyboard.press("Escape")
                expect(page.locator("#legacy-open")).to_be_focused(timeout=7500)
                activate("legacy-open")
                for i in (0, 1, 2, 3, 4, 5, 6, 7, -1):
                    raw = inputs[i]
                    files = legacy.recover(raw)
                    choose(page,raw)
                    page.locator("#old-original").wait_for()
                    require("PRIVATE_NAME" not in page.locator("#recovery").inner_text(), "hidden names")
                    require("Lunet" not in page.locator("#recovery").inner_text(), "hidden rows")
                    require(page.locator(".recover-card pre").text_content()==sha256(raw).hexdigest(),
                            "wrong document identity")
                    require(bool(page.locator("#old-draft").count()) == ("studio.json" in files), "draft eligibility")
                    layout(page,"case "+str(i))
                    if width==1280 or i in (0,-1):
                        for button,filename in (("original","original.json"),("draft","studio.json"),
                                                ("receipt","recovery.json")):
                            if filename not in files:
                                continue
                            # Pace separate user-initiated downloads. A synthetic burst of 26
                            # keystrokes may be coalesced or declined by a browser.
                            page.wait_for_timeout(225)
                            with page.expect_download() as delivery:
                                activate("old-"+button)
                            require(delivery.value.path().read_bytes()==files[filename], ("bytes",filename,i))
                for bad in (b"{}",inputs[0][:-1],inputs[3].replace(b"PRIVATE_NAME",b"NEW_NAME")):
                    choose(page,bad)
                    page.locator("#recovery .recover-error").wait_for()
                    require(not page.locator("#old-original").count(), "no stale downloads")
                choose(page,inputs[3])
                activate("old-edit")
                page.locator("#facts [data-row='071']").wait_for()
                require(page.locator("#key-value").inner_text()=="-3.5 °C","decimal or ID lost")
                require(not page.locator("#table-verdict").count(),"inherited score")
                page.locator("#answer-value").fill("123")
                activate("legacy-open")
                choose(page,inputs[0])
                page.locator("#old-original").wait_for()
                require(not page.locator("#old-edit").count(),"overwrite guard")
                activate("old-close")
                require(page.locator("#answer-value").input_value()=="123","lost manual draft")
                require(not page.evaluate("()=>localStorage.length+sessionStorage.length"),"unexpected storage")
        print(json.dumps(dict(browser=browser.version, sha256=sha256(html).hexdigest(), widths=WIDTHS,
                              samples=9,invalid=3,original_bytes=True,receipt_parity=True,draft_parity=True,
                              requests=0, touch=True, keyboard=True, overwrites=0)))
        browser.close()


if __name__=="__main__":
    main()
