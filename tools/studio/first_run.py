"""Scripted smoke test of the participant card, never a usability measurement."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from .fixture import build, launch

from .browser import require, visit
from veritas.studio.webpage import labels


def tab_to(page, selector, *, backward=False):
    key = "Shift+Tab" if backward else "Tab"
    for count in range(1, 50):
        page.keyboard.press(key)
        if page.evaluate("s=>document.activeElement?.matches(s)", selector):
            focus = page.evaluate("""() => {
              const el=document.activeElement, r=el.getBoundingClientRect();
              const style=getComputedStyle(el);
              return r.width>0 && r.height>0 && r.bottom>0 && r.top<innerHeight &&
                style.outlineStyle!=="none" && parseFloat(style.outlineWidth)>=2;
            }""")
            require(focus, (selector, "keyboard focus is not visible"))
            return count
    raise AssertionError("keyboard route unreachable: " + selector)


def exercise(browser, html, code, words, width, touch):
    with visit(browser, html, code, width=width, height=740) as page:
        require(page.locator("#nav-agent").get_attribute("aria-current") == "page", "unexpected start")
        path = []

        def activate(selector, back=False):
            if touch:
                page.locator(selector).tap()
            else:
                path.append(tab_to(page, selector, backward=back))
                page.keyboard.press("Enter")

        activate("#nav-studio")
        page.locator("#quick-example").wait_for()
        require(page.locator("#key-value").inner_text() == "490 CZK", "expected value and unit")
        require(page.locator("#key-ids").inner_text() == "P2", "permitted answer")
        activate("#quick-example")
        page.locator("#table-verdict.fail").wait_for()
        require(page.locator("#table-verdict .checks .yes").count() == 2, "wrong dimensions")
        require(page.locator("#table-verdict .checks .no").count() == 1, "wrong evidence")
        require(words["excluded_citation"] in page.locator("#table-verdict").inner_text(), "no reason")
        require("P1" in page.locator("#table-verdict").inner_text(), "no offending row")
        require("P2" in page.locator("#table-verdict").inner_text(), "no usable alternative")
        with page.expect_download() as downloaded:
            activate("#quick-share")
        require(sum(path) <= 8, ("tab order", path))
        raw = downloaded.value.path().read_bytes()
        result = json.loads(raw)
        row, = result["rows"]
        require(result["total"] == 1 and result["counts"]["fail"] == 1 and
                row["first"] == "excluded_citation" and row["value_ok"] and
                row["unit_ok"] and row["citations_ok"] is False, "wrong score")
        require(all(v not in raw for v in (b"P1", b"P2", b"Aloe", b"490", b"CZK")), "personal data in export")
        require(page.evaluate("""()=>!localStorage.length&&!sessionStorage.length&&
                !document.cookie&&!document.querySelector('iframe')"""), "unexpected local state")
        return {"language":code, "width":width, "interaction":"touch" if touch else "keyboard",
                "tab_presses":path, "summary_sha256":sha256(raw).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--html",type=Path)
    args = parser.parse_args()
    html = build(args.html)
    catalog = labels()
    profiles = [("en",1280,False), ("cs",360,True), ("cs",390,False), ("en",320,True),
                ("ar",1200,False), ("ja",390,True)]
    with sync_playwright() as pw:
        browser = launch(pw)
        checks = [exercise(browser,html,code,catalog[code],width,touch) for code,width,touch in profiles]
        require(len({case["summary_sha256"] for case in checks})==1, "language changed summary")
        print(json.dumps(dict(browser=browser.version,sha256=sha256(html).hexdigest(),requests=0,
                              checks=checks,participants=0),indent=2))
        browser.close()


if __name__=="__main__":
    main()
