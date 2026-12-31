"""Exercise replays, mobile controls, untrusted imports, redaction and browser PDF output."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json

import pdfplumber
from playwright.sync_api import expect, sync_playwright

from .fixture import build, launch

from tests.test_studio_comparison import A, C, SECRET, item, trial
from tests.test_studio_sessions import FINISH, SEARCH, WRITE, scripted
from veritas.studio import comparison as cp, sessions as s
from veritas.studio.contracts import canonical, loads, seal, unseal
from veritas.studio.examples import task
from veritas.studio.webpage import fixture
from .browser import download, layout, require, visit


def data():
    entries = [item(k, a, b, C) for k, (a, b) in enumerate((
        ("pass", "fail"), ("fail", "pass"), ("pass", "pass"), ("invalid", "invalid"),
        ("incomplete", "pass")))]
    for i, obj in enumerate(entries):
        obj["left"].append(trial(obj["task"], A, "pass", repeat=2))
        obj["right"].append(trial(obj["task"], C, "fail", repeat=2))
    case = task()
    case["query"]["company"] = '</pre><img src="https://invalid.invalid/secret">'
    case["rows"][1]["company"] = case["query"]["company"]
    def collect(cfg, wrong):
        steps = [SEARCH, WRITE, FINISH]
        if wrong:
            steps[1] = dict(WRITE, id="F-182")
        return [s.collect(case, cfg, scripted(*steps), repeat=n) for n in (1, 2)]
    entries.append(cp.pair(case, collect(A, True), collect(C, False)))
    return cp.bundle(entries)


def upload(page, record):
    page.locator("#review-open-file").set_input_files(
        dict(name="review.json", mimeType="application/json", buffer=canonical(seal(record))))


def redacted(page, forbidden):
    blob = download(page, "share-html")
    require(b"<script" not in blob and b"default-src 'none'" in blob, "scripted export")
    require(b"Veritas Studio" in blob and all(value.encode() not in blob for value in forbidden),
            "HTML includes private content")
    doc = page.pdf(format="A4", print_background=True)
    with pdfplumber.open(BytesIO(doc)) as pdf:
        pages = [sheet.extract_text() for sheet in pdf.pages]
    require(pages and all(part.strip() for part in pages), "empty printed report")
    text = "\n".join(pages)
    require("Veritas Studio" in text and all(value not in text for value in forbidden), "print contains private data")
    require(page.locator("#safe-print").count() == 0, "print surface left on screen")
    return len(blob), len(doc)


def main():
    html, bundle = build(), data()
    expected = cp.analyze(bundle)
    checks = []
    with sync_playwright() as pw:
        browser = launch(pw)
        for width in (320, 360, 390, 540, 768, 940, 1024, 1280, 1440):
            with visit(browser, html, "cs/compare", width=width) as page:
                require(page.locator(".review-table .forbidden th").inner_text() == "P1", "fixture source")
                require(page.locator("#answer-left .badge.fail").count() == 1, "example verdict")
                if width not in (360, 1280):
                    continue
                require(json.loads(download(page, "share")) == cp.analyze(fixture()), "fixture summary")
                require(unseal(loads(download(page, "review-save"))) == fixture(), "fixture preservation")
                upload(page, bundle)
                page.locator("#review-filter").wait_for()
                layout(page, "uploaded")
                require(json.loads(download(page, "share")) == expected, "cross-engine summary")
                require(unseal(loads(download(page, "review-save"))) == bundle, "raw repeat preservation")
                require(page.locator("#score-left").inner_text() == "2 / 6", "first attempts")
                page.locator("#review-filter").select_option("right_only")
                expect(page.locator("#review-case option")).to_have_count(2, timeout=7500)
                require(page.locator("#review-case").input_value() == "1", "first B improvement")
                page.locator("#review-repeat").select_option("1")
                page.locator("#answer-right .badge.fail").wait_for()
                require(page.locator("#score-left").inner_text() == "2 / 6", "repeat changes primary score")
                if width < 660:
                    page.locator("#case-next").tap()
                else:
                    page.locator("#case-next").press("Enter")
                expect(page.locator("#review-case")).to_have_value("5", timeout=7500)
                require(page.locator("#review-repeat").input_value() == "0", "previous repeat persisted")
                page.locator("#answer-left details").first.locator("summary").click()
                require(page.locator("#answer-left .turn").count() == 3, "missing receipt")
                require(page.locator("img").count() == 0, "executable user data")
                layout(page, "ledger")
                require(unseal(loads(download(page, "review-left"))) == bundle["cases"][5]["left"][0], "record")
                if width == 1280:
                    checks.append(redacted(page, (SECRET, "PX3", "Private reminder", "private-model",
                                                  "invalid.invalid", "F-182", "ALFA", "BETA", "scripted-input")))
                bad = deepcopy(bundle)
                bad["cases"][1]["left"][0]["turns"][0]["output"]["content"] = "{}"
                upload(page, bad)
                page.locator("#notice.error").wait_for()
                require(page.locator("#review-case").input_value() == "5", "invalid input replaced the workspace")
                page.locator("#review-filter").select_option("ungraded")
                expect(page.locator("#review-case")).to_have_value("4", timeout=7500)
                page.locator("#answer-left .badge.incomplete").wait_for()
                page.locator("#language").select_option("en")
                page.locator("html[lang=en]").wait_for()
                layout(page, "language switch")
                require(json.loads(download(page, "share")) == expected, "language changed the score")
                page.locator("#study").select_option("fixture")
                page.locator("#review-filter").wait_for(state="detached")
        for other, forbidden in [("agent", ("ALFA", "BETA", "F-182", "F-184", "12500")),
                                 ("studio", ("Aloe", "P1", "P2", "CZK", "490"))]:
            with visit(browser, html, "en/"+other) as page:
                if other == "studio":
                    page.locator("#answer-trap").click()
                    page.locator("#table-verdict.fail").wait_for()
                checks.append(redacted(page, forbidden))
        print(json.dumps(dict(browser=browser.version, sha256=sha256(html).hexdigest(),
                              widths=9, groups=6, attempts=24, print_and_html=checks, requests=0,
                              keyboard=True, touch=True, corruption_rejected=True)))
        browser.close()


if __name__ == "__main__":
    main()
