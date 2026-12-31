"""Exercise the observer worksheet with disposable inputs. Record no observations."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

from . import worksheet
from .fixture import checked, launch
from .browser import layout, require, visit


def check(page, mobile, pins):
    def input_value(name, value):
        page.locator("#"+name).fill(str(value))

    def select(name, value):
        page.locator("#"+name).select_option(value)

    def toggle(name):
        page.locator("#"+name).check()

    def activate(name):
        if mobile:
            page.locator(name).tap()
        else:
            page.locator(name).press("Enter")

    def options(group, reason, outcome):
        for key, value in (("group", group), ("device", "phone" if mobile else "desktop"),
                           ("reason", reason), ("outcome", outcome)):
            select(key, value)

    require(page.locator("#save").is_disabled(), "must not create a report without data")
    require(page.locator("#entry input[type=text],form textarea").count() == 0, "free-text collection")
    require(page.locator("input[type=checkbox]").evaluate_all(
        "boxes => boxes.length === 4 && boxes.every(box => { const r = box.getBoundingClientRect(); "
        "return r.width >= 24 && r.height >= 24; })"), "touch targets shrink below 24px")
    options("beginner", "run", "complete")
    input_value("verdict", 65)
    input_value("total", 64)
    toggle("why")
    toggle("saved")
    activate("#add")
    require(page.locator("#save").is_disabled(), "consent is mandatory")
    toggle("consent")
    activate("#add")
    require(page.locator("#save").is_disabled() and page.locator("#alert").inner_text(), "completion before start")
    input_value("total", 301)
    activate("#add")
    require(page.locator("#save").is_disabled(), "time limit")
    input_value("total", 300)
    activate("#add")
    require(page.locator("#save").is_enabled(), "inclusive deadline")
    options("developer", "run", "help")
    input_value("verdict", 100)
    toggle("consent")
    activate("#add")
    require(page.locator("#warn").inner_text(), "obstacle repetition")
    select("lang", "cs" if page.locator("html").get_attribute("lang") == "en" else "en")
    layout(page, "language switch")
    options("beginner", "setup", "technical")
    toggle("consent")
    activate("#add")
    for g, reason, outcome in (("beginner", "explain", "timeout"), ("developer", "other", "stopped")):
        options(g, reason, outcome)
        if g == "developer":
            toggle("private")
        toggle("consent")
        activate("#add")
    require(page.locator("#add").is_disabled(), "limit")
    layout(page, "five temporary UI fixtures")
    with page.expect_download() as downloaded:
        activate("#save")
    artifact = downloaded.value
    try:
        # Only an isolated, temporary browser context ever sees the synthetic test rows.
        result = json.loads(artifact.path().read_bytes())
        allowed = {"schema", "materials", "limit_seconds", "observations", "group", "device", "outcome", "obstacle",
                   "unaided_check", "unaided_check_beginner", "explained", "redacted_export", "complete",
                   "median_check_seconds", "median_complete_seconds", "accidental_export"}
        require(result["schema"] == "veritas-observation-totals-v2" and result["materials"] == pins,
                "different task card, Studio file or totals schema")
        require(set(result) == allowed and result["median_check_seconds"] == 82.5 and
                result["median_complete_seconds"] == 300 and result["observations"] == 5 and
                result["unaided_check_beginner"] == 1 and result["unaided_check"] == 2 and
                result["accidental_export"] == 1 and sum(result["outcome"].values()) == 5,
                "unexpected keys, times or counts")
    finally:
        artifact.delete()
    page.emulate_media(media="print")
    require(page.locator("#entry").is_hidden() and page.locator("#log").is_hidden()
            and page.locator("#stats").is_visible(), "individual entries in print view")
    page.emulate_media(media="screen")
    for _ in range(5):
        activate("#log .row:first-child button")
    require(page.locator("#save").is_disabled() and not page.locator("#warn").inner_text(), "withdrawal")
    require(page.evaluate("()=>[localStorage.length,sessionStorage.length]") == [0,0], "persistence")


def timed(page, pins):
    """Advance the clock in this disposable, offline tab. No operating-system clock changes."""
    base = datetime(2030, 1, 1, tzinfo=timezone.utc)
    page.clock.install(time=base)
    page.clock.pause_at(base + timedelta(minutes=1))
    page.locator("#materials summary").click()
    for key, element in (("app_sha256", "app-pin"), ("task_sha256", "task-pin"), ("studio", "version")):
        require(pins[key] in page.locator("#"+element).text_content(), "unidentified participant kit")
    layout(page, "material digests")
    page.locator("#materials summary").click()

    def start():
        require(page.locator("#start").is_disabled(), "start without consent")
        page.locator("#consent").check()
        page.locator("#start").press("Enter")
        require(page.locator("#start").is_disabled() and page.locator("#done").is_disabled()
                and page.locator("#add").is_disabled() and page.locator("#mark").is_enabled(), "start controls")

    start()
    page.clock.fast_forward(13001)
    page.locator("#mark").press("Enter")
    require(page.input_value("#verdict") == "14" and page.locator("#mark").is_disabled(), "round up once")
    page.locator("#lang").select_option("cs" if page.input_value("#lang") == "en" else "en")
    page.clock.fast_forward(286999)
    page.locator("#done").press("Enter")
    require(page.input_value("#total") == "300" and page.input_value("#verdict") == "14",
            "deadline or language changed the running clock")
    require(page.locator("#why").is_checked() is False and not page.locator("#saved").is_checked()
            and page.locator("#save").is_disabled(), "timer inferred a success")
    page.locator("#discard").click()
    start()
    page.clock.fast_forward(300001)
    page.clock.fast_forward(201)
    require(page.locator("#timer-face").text_content() == "00:00" and page.locator("#mark").is_disabled()
            and page.locator("#done").is_disabled() and page.input_value("#total") == "", "late result")
    page.locator("#discard").click()
    start()
    page.clock.fast_forward(37200)
    page.locator("#mark").press("Enter")
    page.locator("#stop").click()
    page.clock.fast_forward(12000)
    require(page.input_value("#verdict") == "38" and page.locator("#done").is_disabled()
            and page.locator("#start").is_disabled(), "unassisted time changed after help")
    page.locator("#consent").uncheck()
    require(page.input_value("#verdict") == "" and page.locator("#timer-face").text_content() == "05:00",
            "consent withdrawal must clear current entry")
    page.locator("#verdict").fill("38")
    page.locator("#consent").check()
    require(page.locator("#start").is_disabled(), "timer could overwrite an existing time")
    page.evaluate("()=>window.dispatchEvent(new Event('pagehide'))")
    require(page.input_value("#verdict")=="" and not page.locator("#consent").is_checked()
            and page.locator("#save").is_disabled(), "hidden page kept the current entry")


def main():
    path = os.environ.get("VERITAS_OBSERVER_HTML")
    pins = worksheet.verify()
    html = checked(worksheet.FORM.read_bytes(), Path(path) if path else None)
    with sync_playwright() as pw:
        browser = launch(pw)
        for width, lang in [(320,"cs"), (390,"en"), (740,"cs"), (1280,"en")]:
            with visit(browser, html, lang, width=width) as page:
                require(page.locator("html").get_attribute("lang") == lang, "locale")
                if width in (320,1280):
                    check(page, width == 320, pins)
                else:
                    timed(page, pins)
        print(json.dumps(dict(mode="synthetic UI check only", participants=0, sha256=sha256(html).hexdigest(),
                              chromium=browser.version, widths=[320,390,740,1280], requests=0,
                              checks=["eligibility","time-order","deadline","withdrawal","totals","no-storage",
                                      "app-and-card-pins","timer","print-privacy"])))
        browser.close()


if __name__ == "__main__":
    main()
