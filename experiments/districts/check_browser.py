"""Optional offline integration test for our locally built Districts artifact.

No server, account, persistent browser profile or external connection is used.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .page import dataset, render
from .audit_inputs import check

WIDTHS = (320, 390, 550, 660, 790, 791, 930, 1024, 1280)


def exercise(page, data, width, pictures, english):
    def fits(label):
        check(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),
              f"overflow at {width}px in {label}")

    def click(selector):
        page.locator(selector).click()
        fits(selector)

    def picture(name):
        if pictures and width in (320, 390, 1280):
            page.screenshot(path=pictures / f"{name}-{width}.png", full_page=True)

    def matches(c):
        check(page.locator("#question").text_content() == c["question"], "different question")
        raw = page.locator("#prompt").input_value().encode()
        check(sha256(raw).hexdigest() == c["prompt_hash"], "prompt changed")
        check(page.locator("#raw").text_content() == c["raw"][0], "different reader reply")

    first = next(c for c in data["cards"] if c["id"] == data["first"])
    check(page.locator("#lab").is_visible() and not page.locator("#broken").is_visible(),
          "could not initialize")
    check(page.locator("html").get_attribute("lang") == ("en" if english else "cs"), "interface language")
    fits("start")
    matches(first)
    check(page.locator("#readout .test .stamp.good").count() == 2, "wrong weak checks")
    check(page.locator("#readout .test .stamp.bad").count() == 1, "wrong evidence check")
    picture("opening")
    check(page.is_visible("#quick") == (width <= 790), "incorrect summary breakpoint")
    if width <= 790:
        check("Cheb" in page.inner_text("#quick"), "summary lost the cited district")
        click("#quick")
        check(page.evaluate("document.activeElement.id") == "answerPanel", "summary navigation")
    click('[data-year="2025"]')
    check(page.locator("#readout .test .stamp.bad").count() == 2, "different ages should fail two checks")
    click("#extra")
    check(page.locator("#readout .answer .good").count() == 1, "direct lookup failed")
    click('[data-year="2024"]')
    click("#extra")
    matches(first)
    click("#allRows")
    check(page.locator("#evidence tr").count() == 50, "missing source rows")
    click("#allRows")
    click('[data-ui="cs"]' if english else '[data-ui="en"]')
    matches(first)
    page.select_option("#lang", "en")
    check(page.locator("#question").get_attribute("lang") == "en", "query language")
    page.select_option("#lang", "cs")
    matches(first)
    click("#promptPanel summary")
    with page.expect_download() as downloading:
        click("#savePrompt")
    saved = downloading.value
    check(saved.suggested_filename == first["id"] + ".txt" and
          sha256(saved.path().read_bytes()).hexdigest() == first["prompt_hash"], "download changed prompt")
    click("#promptPanel summary")
    click('[data-reader="1"]')
    click('[data-reader="2"]')
    click("#sample")
    click("#judge")
    check(page.locator("#readout .answer .bad").count() == 1, "incorrect sample passed")
    correct = json.dumps(dict(id=first["id"], **first["expected"]))
    page.fill("#entry", correct)
    check(not page.locator("#readout .answer").count(), "stale verdict while editing")
    click("#judge")
    check(page.locator("#readout .answer .good").count() == 1, "correct response failed")
    picture("practice")
    for damaged in [correct.replace(first["id"], "no"), '{"id":"other",' + correct[1:],
                    correct.replace("CZ0413", "<img src=x onerror=alert(1)>"), "~~\n" + correct,
                    "x" * 32769]:
        page.fill("#entry", damaged)
        click("#judge")
        check(page.locator("#readout .answer .bad").count() == 1, "bad reply passed")
        check(not page.locator("#readout img").count(), "pasted markup interpreted")
    click('[data-year="2025"]')
    check(page.input_value("#entry") == "", "draft from a different question retained")
    click("#restart")
    matches(first)
    click('[data-view="results"]')
    check(page.locator(".rowItem").count() == 10, "missing cases")
    picture("results")
    click("#pageNext")
    click("#pageBack")
    page.select_option("#filter", "maskTied")
    page.select_option("#kind", "answer")
    page.fill("#find", first["id"])
    check(page.locator(".rowItem").count() == 1, "wrong filter")
    click(".rowItem")
    matches(first)
    click("#backResults")
    check(page.locator(".rowItem").count() == 1, "lost search")
    page.fill("#find", "never-a-real-district")
    check(not page.locator(".rowItem").count(), "empty filter")
    click("#resetFilters")
    page.select_option("#filter", "invalid")
    click(".rowItem >> nth=0")
    click("#rawPanel summary")
    click('[data-reader="1"]')
    click('[data-view="method"]')
    check(data["pins"]["plan"] in page.locator("#planHash").text_content(), "incorrect plan")
    click('[data-view="lab"]')
    click("#restart")
    matches(first)


def run(chromium, pictures):
    from playwright.sync_api import sync_playwright

    if pictures:
        pictures.mkdir(parents=True, exist_ok=False)
    data = dataset()
    with TemporaryDirectory() as temp, sync_playwright() as pw:
        files = {}
        for lang in ("cs", "en"):
            files[lang] = Path(temp, lang + ".html")
            files[lang].write_bytes(render(lang, data=data))
        browser = pw.chromium.launch(headless=True, executable_path=chromium)
        print("Chromium", browser.version, flush=True)
        for index, width in enumerate(WIDTHS):
            ctx = browser.new_context(offline=True, accept_downloads=True,
                                      viewport={"width": width, "height": 920}, locale="en-US")
            ctx.set_default_timeout(4000)
            errors = []
            page = ctx.new_page()
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            page.on("request", lambda r: errors.append(r.url) if r.url.startswith(("http:", "https:")) else None)
            english = index % 2 == 0 and width != 1280
            # Use trusted inline HTML, like tools.browser_check. This tests the
            # app and its UI in memory, without navigating to a file or website.
            page.set_content(files["en" if english else "cs"].read_text(encoding="utf-8"))
            check(not errors, str(errors))
            try:
                exercise(page, data, width, pictures, english)
            except Exception:
                if pictures:
                    page.screenshot(path=pictures / f"interrupted-{width}.png", full_page=True)
                raise
            check(not errors, str(errors))
            ctx.close()
            print(width, "px OK", flush=True)
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium")
    parser.add_argument("--pictures", type=Path)
    args = parser.parse_args()
    run(args.chromium, args.pictures)
