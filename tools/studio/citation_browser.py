"""Recheck both citation challenges, raw exports, review and authoring, entirely offline."""
from __future__ import annotations

from hashlib import sha256
import json

from playwright.sync_api import expect, sync_playwright

from experiments.bench20 import citation_cases as pilot
from veritas.studio import comparison as cp, tables, webpage
from veritas.studio.contracts import canonical, loads, read, seal, unseal
from .author_browser import upload
from .browser import download, layout, require, visit
from .fixture import build, launch


def click(page, mobile, key):
    node = page.locator("#"+key)
    if mobile:
        node.tap()
    else:
        node.press("Enter")


def exercise(page, width, study):
    touch = width <= 660

    def choose(key):
        click(page, touch, key)

    def verify(case, selected):
        c = study["tasks"][case]["task"]
        rows = [r["id"] for r in c["rows"] if r["id"] in selected]
        answer = dict(tables.solution(c), citations=rows)
        result = tables.score(c, tables.response(c, answer))
        view = page.locator("#ev-work")
        expect(view).to_have_attribute("data-case", c["id"])
        expect(view.locator("#ev-status .ev-number")).to_have_text(answer["value"]+" CZK")
        expect(view.locator("#ev-status .chips .ref")).to_have_text(rows)
        expect(view.locator("#ev-status")).to_have_class("ev-status "+result["status"])
        for row in c["rows"]:
            key = row["id"]
            expect(view.locator("#ev-row-"+key)).to_have_attribute("aria-pressed", str(key in rows).lower())
        expected = set(tables.solution(c)["citations"])
        shown = view.locator(".ev-diff .ref").all_text_contents()
        require(sorted(shown) == sorted(expected.symmetric_difference(rows)), (c["id"], "proof delta"))
        for arm in pilot.ARMS:
            out = study["tasks"][case]["runs"][arm]["turns"][0]["output"]["content"]
            require(view.locator("#ev-"+arm+" pre").text_content() == out, ("changed capture", c["id"], arm))
        layout(page, (width, c["id"], selected))

    verify(0, ["R2"])
    page.locator("#ev-large summary").click()
    for change, selected in (("R2", []), ("R3", ["R3"]), ("R1", ["R1", "R3"]),
                             ("R2", ["R1", "R2", "R3"]), ("R3", ["R1", "R2"]),
                             ("R1", ["R2"]), ("R3", ["R2", "R3"]), ("R2", ["R3"]),
                             ("R1", ["R1", "R3"]), ("R3", ["R1"])):
        choose("ev-row-"+change)
        verify(0, selected)
        if not touch:
            expect(page.locator("#ev-row-"+change)).to_be_focused()
        require(page.locator("#ev-large pre").is_visible(), "row selection closed a recorded answer")
    choose("ev-fix")
    verify(0, ["R1", "R3"])
    choose("ev-reset")
    verify(0, ["R2"])
    total = download(page, "ev-case")
    require(unseal(loads(total)) == study["tasks"][0]["task"], "wrong total case")
    choose("ev-fare")
    verify(1, ["R1"])
    choose("ev-day-2")
    verify(2, ["R1"])
    choose("ev-row-R2")
    verify(2, ["R1", "R2"])
    choose("ev-day-1")
    verify(1, ["R1", "R2"])
    choose("ev-fix")
    verify(1, ["R2"])
    choose("ev-day-2")
    verify(2, ["R2"])
    choose("ev-row-R2")
    verify(2, [])
    choose("ev-day-1")
    verify(1, [])
    choose("ev-reset")
    verify(1, ["R1"])
    require(download(page, "ev-save") == pilot.RECORDS.read_bytes(), "changed first attempts")
    first = study["tasks"][1]
    require(download(page, "ev-input") == canonical(first["runs"]["small"]["initial"])+b"\n", "reader input")
    fare = download(page, "ev-case")
    require(unseal(loads(fare)) == first["task"], "wrong fare case")
    for axis, arm in (("model", "large"), ("instruction", "reminder")):
        choose("ev-review-"+axis)
        expect(page.locator("#review-case")).to_have_value("1")
        expect(page.locator("#study")).to_have_value("citations_"+axis)
        require(not page.locator(".task-review").get_by_text("ČSÚ", exact=False).count(), "wrong attribution")
        require("2026-06-01" in page.locator(".task-review h2").inner_text(), "lost effective date")
        require(page.locator(".review-table .ev-note").count() == 2, "lost footnotes")
        require(not page.locator(".score-side .caption").count(), "interval on dependent pair")
        layout(page, (width, "comparison", axis))
        pair = cp.bundle(cp.pair(x["task"], [x["runs"]["small"]], [x["runs"][arm]]) for x in study["tasks"])
        original = download(page, "review-save")
        require(unseal(loads(original)) == pair, "wrong study")
        require(json.loads(download(page, "share")) == cp.analyze(pair), "wrong redacted summary")
        for i, item in enumerate(study["tasks"]):
            page.locator("#review-case").select_option(str(i))
            expect(page.locator(".task-review .caption bdi.ref")).to_have_text(item["task"]["id"])
            for side, key in (("left", "small"), ("right", arm)):
                raw = page.locator("#answer-"+side+" .turn pre").first
                require(raw.text_content() == item["runs"][key]["turns"][0]["output"]["content"], "raw reply")
        # A reordered import uses the same IDs but must not be attributed to the exact export.
        reordered = dict(pair, cases=list(reversed(pair["cases"])))
        def reopen(payload):
            page.locator("#review-open-file").set_input_files(
                dict(name="study.json", mimeType="application/json", buffer=payload))
        reopen(canonical(seal(reordered)))
        expect(page.locator("#study")).to_have_value("custom")
        reopen(original)
        expect(page.locator("#study")).to_have_value("citations_"+axis)
        expect(page.locator(".compare-overview")).to_contain_text(webpage.labels()["cs"]["ev_scope"])
        require(not page.locator(".score-side .caption").count(), "lost date pair after re-opening")
        choose("nav-benchmark")
        verify(1, ["R1"])
    choose("catalog-pilot")
    page.locator("#pilot-small").wait_for()
    choose("nav-studio")
    page.locator("#facts").wait_for()
    for data, price, bad in ((total, "200", "R2"), (fare, "90", "R1")):
        upload(page, data)
        expect(page.locator("#key-value")).to_have_text(price+" CZK")
        choose("use-form")
        for field, value in (("value", price), ("unit", "CZK"), ("ids", bad)):
            page.locator("#answer-"+field).fill(value)
        choose("answer-grade")
        page.locator("#table-verdict.fail .ev-diff").first.wait_for()
        layout(page, (width, "author", price))
    require(page.locator("#facts .ev-note").count() == 2, "author missing exception")
    require(not page.locator("#cite-row-R1").count(), "suspended row has static override")
    page.locator("#table-date").fill("2026-06-02")
    page.locator("#cite-row-R1").wait_for()
    require(not page.locator("#table-verdict").count(), "stale verdict")
    require(not page.locator("#cite-row-R2").count(), "stale eligibility")
    choose("answer-reference")
    page.locator("#table-verdict.pass").wait_for()
    expect(page.locator("#table-verdict .chips .ref")).to_have_text("R1")
    require(unseal(loads(download(page, "save-reader")))["query"]["as_of"] == "2026-06-02", "stale reader")


def run(browser, html):
    study = pilot.audit(read(pilot.RECORDS, pilot.SCHEMA))
    for width in (320, 1280):
        with visit(browser, html, "cs/benchmark/citations", width=width) as page:
            exercise(page, width, study)
    preview = webpage.build(citation_preview=True)
    for route, key in (("", "counter-total"), ("ja/benchmark/pass-02", "pass-02"),
                       ("en/benchmark/collection", None)):
        with visit(browser, preview, route, width=390) as page:
            if key:
                expect(page.locator("#ev-work")).to_have_attribute("data-case", key)
            else:
                page.locator("#catalog-domain").wait_for()
    return dict(preview_sha256=sha256(preview).hexdigest(), tasks=3, families=2, first_attempts=9,
                widths=[320, 1280], deep_links=3, keyboard=True, touch=True, requests=0)


def main():
    html = build()
    with sync_playwright() as pw:
        browser = launch(pw)
        try:
            print(json.dumps(dict(browser=browser.version, sha256=sha256(html).hexdigest(), **run(browser, html))))
        finally:
            browser.close()


if __name__ == "__main__":
    main()
