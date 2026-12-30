"""Isolated browser checks of the review, private file grid and redacted reports.

Use deterministic protocol fixtures and the already recorded Anchor demonstration.
No model, camera, account, remote service or network request is permitted.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil

from veritas.world import LANGUAGES, review
from veritas.protocol import encoded
from tests.test_world_decision import PRIVATE, data, mixed
from .check_analysis import open_panel
from .check_guide import click, view, verify_report
from .check_ui import download, isolated, layout, require, switch, upload
from .guide import labels
from .page import page


def see(tab, selector, target, out):
    if out:
        tab.locator(selector).screenshot(path=str(out / (target + ".png")))


def check_storage(tab, lang):
    require(tab.evaluate("Object.entries(localStorage)") == [["veritas-table-bench.ui-language.v1", lang]],
            "only the explicitly selected language may be saved")
    require(tab.evaluate("sessionStorage.length") == 0, "private data in session storage")


def fit(tab):
    require(tab.evaluate("Array.from(document.querySelectorAll('.review-panel .gr-scroll')).every("
                         "n=>n.clientWidth>=n.scrollWidth-1)"), "columns clipped on the review panel")


def check_report(browser, raw):
    verify_report(browser, raw, 0, full=False)
    require(PRIVATE.encode() not in raw and b"K-17" not in raw, "private data in review")
    with isolated(browser, raw, mobile=True, scripts=False) as proof:
        require(not proof.locator("input,button,script,a,form,link").count(), "interactive content")
        require(proof.locator("article .review-table").count() > 0, "missing skill breakdown")
        layout(proof, "review export")
        fit(proof)
        proof.emulate_media(media="print")
        require(proof.evaluate("Array.from(document.querySelectorAll('.gr-scroll')).every("
                               "n=>n.clientWidth>=n.scrollWidth-1)"), "review on paper")


def attempt(tab, browser, lang, out):
    switch(tab, lang)
    words = labels()[lang]
    upload(tab, "guide-file", "case.json", mixed())
    view(tab, "guide-report")
    require(words["reviewInspect"] in tab.inner_text(".review-brief"), "risks not flagged")
    open_panel(tab, "review-skills")
    require(words["hiddenNote"] in tab.inner_text("#review-skills"), "missing wrong-ID caveat")
    require(words["smallWarning"] in tab.inner_text("#review-skills"), "missing resolution caveat")
    require("undefined" not in tab.inner_text("body"), "missing label")
    layout(tab, lang + " visible review")
    fit(tab)
    if lang in ("cs", "en", "ar"):
        see(tab, ".review-panel", "verdict-" + lang, out)
    for key, focus in (("hiddenRisk-1", "1"), ("lookupTask-1", "1"), ("wrong_id-0", "0"),
                       ("wasHidden", "-1"), ("newVisible", "-1")):
        click(tab, "review-" + key)
        require(tab.input_value("#guide-filter") == key.split("-")[0], "wrong question filter")
        require(tab.input_value("#guide-focus") == focus, "wrong reader")
        require(tab.locator("#guide-detail-question").is_visible(), "empty filter")
        if key == "hiddenRisk-1":
            require(words["hiddenNote"] in tab.inner_text(".guide-drill"), "wrong-ID risk not shown")
        layout(tab, lang + " " + key)
    if lang in ("cs", "en", "ar"):
        tab.check("#guide-summary-only")
        check_report(browser, download(tab, "guide-report"))
        tab.uncheck("#guide-summary-only")
        tab.check("#guide-full")
        raw = download(tab, "guide-report")
        require(PRIVATE.encode() in raw and b"review-skills" in raw, "private report")
        verify_report(browser, raw, 12, full=True)
    check_storage(tab, lang)


def submit(tab, rows):
    tab.locator("#review-files").set_input_files([
        {"name": f"{PRIVATE}-{i}.json", "mimeType": "application/json", "buffer": raw}
        for i, raw in enumerate(rows)])


def grid(tab, browser, lang, out):
    switch(tab, lang)
    words = labels()[lang]
    open_panel(tab, "review-grid")
    tests = [data(a, PRIVATE + b, t, 2 if t else -1)
             for t in (0, 1) for a in ("en", "cs") for b in ("X", "Y")]
    submit(tab, tests)
    view(tab, "review-json")
    require(words["mixedWarning"] in tab.inner_text("#review-result"), "masked decline")
    require(PRIVATE not in tab.inner_text("#review-result"), "reader or filename present")
    require(tab.locator("#review-result .review-net.down:visible").count() >= 5, "group losses")
    check_storage(tab, lang)
    layout(tab, lang + " grid")
    fit(tab)
    see(tab, "#review-result", "grid-" + lang, out)
    raw = download(tab, "review-json")
    expected = review.assess(tests)
    require(encoded(json.loads(raw)) == encoded(expected), "mismatch with CLI review")
    require(PRIVATE.encode() not in raw and b"K-17" not in raw, "identifying data")
    check_report(browser, download(tab, "review-html"))
    for bad in (tests[:-1], [tests[0], tests[0]], [tests[0]], [tests[1], b"bad"]):
        submit(tab, bad)
        view(tab, "notice")
        require(tab.inner_text("#notice").strip() and not tab.locator("#review-json").count(),
                "invalid follow-up left stale results")
    submit(tab, [tests[0], tests[2]])
    view(tab, "review-clear")
    click(tab, "review-clear")
    require(not tab.inner_text("#review-result") and not tab.input_value("#review-files"), "clear grid")


def archive(tab, out):
    switch(tab, "cs")
    open_panel(tab, "anchor-groups")
    require("33 / 65" in tab.inner_text("#anchor-groups"), "archived visibility")
    require("-2" in tab.inner_text("#anchor-groups") and "+8" in tab.inner_text("#anchor-groups"),
            "archived language direction")
    layout(tab, "archived review")
    see(tab, ".anchor-overview", "anchor-cs", out)


def main():
    from playwright.sync_api import sync_playwright
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    if args.out:
        args.out.mkdir(exist_ok=False)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=shutil.which("google-chrome")
                                     or shutil.which("chromium"), chromium_sandbox=True)
        try:
            for hosted in (False, True):
                app = page(hosted=hosted)
                out = None if hosted else args.out
                for lang in (("en", "ar", "ja") if hosted else LANGUAGES):
                    with isolated(browser, app, mobile=lang != "cs", shortcut="?guide=1#en") as tab:
                        attempt(tab, browser, lang, out)
                for lang in ("cs", "ar", "en"):
                    with isolated(browser, app, mobile=lang != "cs", shortcut="?guide=1#en") as tab:
                        grid(tab, browser, lang, out)
                with isolated(browser, app, shortcut="?guide=anchor#en") as tab:
                    archive(tab, out)
                print("Verified", "hosted build" if hosted else "offline build", "· review, filters, grid, reports")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
