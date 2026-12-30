"""Exercise guided A/B tests, CSV projection, recovery and local reports in isolated Chromium."""
from __future__ import annotations

import json
from pathlib import Path
import shutil

from veritas.protocol import digest, encoded
from veritas.world import LANGUAGES, columns, guided
from veritas.world.engine import SAMPLE, parse_csv
from veritas.world.results import rules
from .check_ui import download, isolated, layout, require, switch, upload
from .guide import labels
from .page import page

PRIVATE = "PRIVATE_SENSOR"
NAME = "PRIVATE_READER"
UNUSED = "OMIT_THIS_COLUMN"
BAD = "<img src=x onerror=alert(1)>PRIVATE_RAW"
CSV = ("Notes;Reading;Key;Location\n" + UNUSED + ";-3,50;071;" + PRIVATE + "\n"
       "unused;-3,50;71;Station B\nunused;0,00;089;Station C\n")
FIELDS = ["Key", "Location", "Reading"]


def click(tab, key):
    tab.locator("#" + key).click()


def view(tab, key):
    tab.locator("#" + key).wait_for()


def verify_report(browser, data, size, *, full, personal=False):
    """Check the downloaded document, independent of the exporting tab."""
    doc = data.decode()
    require("Content-Security-Policy" in doc and "default-src 'none'" in doc, "report CSP")
    require("unsafe-inline" not in doc and "style-src 'sha256-" in doc, "unrestricted styles")
    require("<script" not in doc.lower() and "<img" not in doc.lower(), "active report content")
    if personal:
        require(UNUSED not in doc, "unexpected unselected data")
        for marker in (PRIVATE, NAME, "PRIVATE_RAW"):
            require((marker in doc) == full, f"report privacy for {marker}")
    with isolated(browser, data, mobile=True, scripts=False) as report:
        require(report.locator("article.gr-page .gr-item").count() == size, "question count")
        require(not report.locator("script,img,iframe,object,a,form,link").count(), "external content")
        require(bool(report.locator(".gr-item pre").count()) == full, "reply disclosure")
        require("undefined" not in report.inner_text("body"), "unknown report labels")
        if full:
            require(all(t.strip() for t in report.locator(".gr-question").all_text_contents()), "report questions")
        require(report.eval_on_selector(".gr-page", "el=>getComputedStyle(el).maxWidth") != "none", "report styles")
        layout(report, "report mobile")
        require(report.pdf(format="A4").startswith(b"%PDF-"), "printable report")


def tour(tab, words, mobile):
    """Use deterministic offline controls. This is a UI test, never a model result."""
    for code in LANGUAGES:
        switch(tab, code)
        msg = code + (" touch" if mobile else " desktop")
        print("Guide", msg, flush=True)
        require(tab.locator("#heading").inner_text() == words[code]["testTitle"], msg + " title")
        layout(tab, msg + " setup")
        click(tab, "guide-count-2")
        click(tab, "guide-start")
        view(tab, "guide-reply-1")
        project = guided.select(parse_csv(SAMPLE), code, "quick")
        left, right = rules(project, "both"), rules(project, "id")
        for i, record in enumerate(project.packet.records):
            require(tab.locator("#guide-prompt").input_value() == record["prompt"], msg + " prompt")
            if i == 0:
                layout(tab, msg + " collection")
            for side, answer in enumerate((left[i], right[i])):
                tab.locator(f"#guide-reply-{side}").fill(encoded(answer).decode())
            click(tab, "guide-next")
        view(tab, "guide-report")
        layout(tab, msg + " review")
        require(tab.locator(".guide-side").count() == 2, msg + " comparison")
        tab.select_option("#guide-filter", "leftOnly")
        require(tab.locator(".guide-side.positive").count() == 1, msg + " paired filter")
        checked, report = guided.evaluate(download(tab, "guide-save"))
        require(checked.requests() == project.requests(), msg + " request bytes")
        require(report["runs"][0]["summary"]["passed"] == 3, msg + " full rule")
        click(tab, "guide-new")
        click(tab, "confirm")
        view(tab, "guide-start")


def mapped_session(tab, browser):
    switch(tab, "cs")
    click(tab, "guide-custom")
    tab.fill("#map-text", CSV)
    click(tab, "map-read")
    for i, field in enumerate(FIELDS):
        tab.select_option(f"#map-{i}", field)
    tab.check("#map-constant")
    tab.fill("#map-3", "°C")
    tab.check("#map-comma")
    click(tab, "map-preview")
    view(tab, "map-apply")
    layout(tab, "mapping")
    tab.fill("#map-3", "m")
    require(not tab.locator("#map-apply").count(), "stale preview")
    tab.fill("#map-3", "°C")
    click(tab, "map-preview")
    click(tab, "map-apply")
    tab.fill("#guide-name-0", NAME)
    click(tab, "guide-start")
    view(tab, "guide-reply-0")
    project = guided.select(columns.mapped(CSV, FIELDS, fixed_unit="°C", comma=True), "cs", "quick")
    require(tab.locator("#guide-prompt").input_value() == project.packet.records[0]["prompt"], "projection")
    require(UNUSED not in tab.content() and NAME not in tab.url, "unrelated input or name in URL")
    links = tab.locator("a[href]").evaluate_all("nodes => nodes.map(n=>n.href)")
    require(all(marker not in url for url in links for marker in (UNUSED, NAME, PRIVATE)), "private link")
    tab.fill("#guide-reply-0", BAD)
    click(tab, "guide-save")
    view(tab, "notice")
    switch(tab, "ja")
    require(tab.input_value("#guide-reply-0") == BAD, "lost draft")
    click(tab, "guide-next")
    saved = download(tab, "guide-save")
    p, mode, runs = guided.restore(saved)
    require(p.requests() == project.requests() and mode == "quick" and len(runs[0]["replies"]) == 1,
            "restored prompt and raw output")
    require(UNUSED.encode() not in saved, "ignored field in session")
    click(tab, "guide-new")
    click(tab, "confirm")
    upload(tab, "guide-file", "saved.json", saved)
    view(tab, "guide-reply-0")
    tab.select_option("#guide-outcome-0", "timeout")
    click(tab, "guide-next")
    tab.fill("#guide-reply-0", encoded(rules(p, "both")[-1]).decode())
    click(tab, "guide-next")
    view(tab, "guide-report")
    single = download(tab, "guide-save")
    require(guided.evaluate(single)[1]["runs"][0]["summary"]["passed"] == 1, "preserved failures")
    click(tab, "guide-add")
    click(tab, "guide-start-b")
    for record, reply in zip(p.packet.records, rules(p, "both"), strict=True):
        view(tab, "guide-reply-1")
        require(not tab.locator("#guide-reply-0").count(), "original run is read-only")
        require(tab.input_value("#guide-prompt") == record["prompt"], "same questions for second AI")
        tab.fill("#guide-reply-1", encoded(reply).decode())
        click(tab, "guide-next")
    view(tab, "guide-report")
    pair = download(tab, "guide-save")
    require([r["summary"]["passed"] for r in guided.evaluate(pair)[1]["runs"]] == [1, 3], "paired results")
    tab.select_option("#guide-filter", "leftOnly")
    require(not tab.locator(".guide-side").count(), "empty selection")
    for full in (False, True):
        tab.locator("#guide-full").set_checked(full)
        verify_report(browser, download(tab, "guide-report"), 3, full=full, personal=True)
    switch(tab, "ar")
    require(not tab.is_checked("#guide-full"), "redaction must reset")
    tab.emulate_media(media="print")
    tab.evaluate("""() => {window.print=()=>{
      const snapshot=document.getElementById('guide-print');
      window.printed=[snapshot.querySelectorAll('.gr-item').length,
        getComputedStyle(snapshot).display,snapshot.innerText.includes('PRIVATE_')];
    }}""")
    # Print media can hide action buttons. Invoke the same DOM handler.
    tab.eval_on_selector("#guide-print-open", "node=>node.click()")
    require(tab.evaluate("window.printed") == [3, "block", False], "print privacy")
    tab.emulate_media(media="screen")
    require(not tab.locator("#guide-print").count(), "print cleanup")
    click(tab, "guide-new")
    click(tab, "confirm")
    upload(tab, "guide-file", "first.json", single)
    view(tab, "guide-join-open")
    upload(tab, "guide-join", "other.json", single)
    view(tab, "guide-report")
    tab.locator(".guide-side").nth(1).wait_for()
    require(len(guided.restore(download(tab, "guide-save"))[2]) == 2, "joined files")


def recorded(tab, browser):
    for name in ("constrained", "matched"):
        view(tab, "guide-report")
        require(tab.locator(".guide-side").count() == 2, name + " two recorded readers")
        require(not tab.locator("#guide-save").count(), name + " recordings must be read only")
        for code in LANGUAGES:
            switch(tab, code)
            layout(tab, name + " " + code)
        if name == "constrained":
            require("s09" in tab.inner_text("#guide-detail-question"), "citation example")
            tab.uncheck("#guide-exclusion")
            require("s14" in tab.inner_text("#guide-detail-question") and "case=s14" in tab.url,
                    "same target without the exclusion")
            tab.check("#guide-exclusion")
            require("s09" in tab.inner_text("#guide-detail-question"), "return to the citation example")
            tab.check("#guide-full")
            verify_report(browser, download(tab, "guide-report"), 48, full=True)
            click(tab, "guide-pagerNext")
            require("s10" in tab.inner_text("#guide-detail-question"), "public case order")
            prompt = tab.input_value("#guide-detail-prompt")
            click(tab, "guide-switch")
            require("guide=matched" in tab.url, "pair switch")
            require("s10" in tab.inner_text("#guide-detail-question")
                    and tab.input_value("#guide-detail-prompt") == prompt, "same prompt across recorded pairs")
            require(not tab.is_checked("#guide-full"), "redaction reset after changing studies")
    click(tab, "guide-return")
    view(tab, "guide-start")


def main():
    from experiments.relay.verify import checked
    from .check_analysis import verify as verify_analysis
    from .check_trials import verify as verify_trials
    from .check_anchor import verify as verify_anchor
    from .check_places import verify as verify_places
    from experiments.places.replay import checked as places_results
    from experiments.anchor.verify import checked as anchor_results
    from .check_relay import reference, verify as verify_relay
    from playwright.sync_api import sync_playwright

    words = labels()
    registered = reference(checked())
    anchor = anchor_results()
    places = places_results()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=shutil.which("google-chrome")
                                     or shutil.which("chromium"), chromium_sandbox=True)
        try:
            for hosted in (False, True):
                data = page(hosted=hosted)
                if not hosted:
                    require(data == Path("Veritas-Languages.html").read_bytes(), "offline page differs")
                for mobile in (False, True):
                    with isolated(browser, data, mobile=mobile, shortcut="?guide=1#en") as tab:
                        tour(tab, words, mobile)
                        if mobile:
                            mapped_session(tab, browser)
                with isolated(browser, data, mobile=True, shortcut="?guide=constrained#cs") as tab:
                    recorded(tab, browser)
                with isolated(browser, data, shortcut="?guide=constrained&case=s40#cs") as tab:
                    view(tab, "guide-exclusion")
                    for case, winner in (("s40", 1), ("s28", 0)):
                        require(case in tab.inner_text("#guide-detail-question"), "paired wording anchor")
                        require(tab.locator(".guide-side").nth(winner).evaluate(
                            "node=>node.classList.contains('positive')"), "wording verdict")
                        require(tab.locator(".guide-side.positive").count() == 1, "one exact citation")
                        if case == "s40":
                            tab.select_option("#guide-filter", "rightOnly")
                            tab.check("#guide-exclusion")
                            require(tab.input_value("#guide-filter") == "allResults", "show counterpart")
                    click(tab, "guide-return")
                    require("case=" not in tab.url, "clear public ID before starting a private test")
                verify_analysis(browser, data, hosted=hosted)
                verify_trials(browser, data, hosted=hosted)
                verify_anchor(browser, data, hosted=hosted, result=anchor)
                verify_places(browser, data, hosted=hosted, result=places)
                verify_relay(browser, data, hosted=hosted, registered=registered)
                print(json.dumps(dict(hosted=hosted, html_sha256=digest(data), browser=browser.version,
                                      languages=list(LANGUAGES), external_requests=0)), flush=True)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
