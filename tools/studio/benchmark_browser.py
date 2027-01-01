"""Audit every displayed pilot case, the paired denominators and original exports."""
from __future__ import annotations

from hashlib import sha256
import json

from playwright.sync_api import expect, sync_playwright

from .fixture import build, launch

from experiments.bench20 import results as p
from veritas.studio import comparison as cp
from veritas.studio.contracts import loads, read, unseal
from .browser import download, layout, require, visit
from .citation_browser import run as check_citations

WIDTHS = (320, 360, 390, 540, 768, 940, 960, 1024, 1152, 1280, 1440)


def verify_panel(page, stats):
    for arm in p.ARMS:
        n = stats["arms"][arm]["counts"]["pass"]
        require(page.locator("#pilot-"+arm+" strong").inner_text() == f"{n} / 30", "pass count")
    rows = page.locator(".pilot-domains tbody tr").all()
    require(len(rows) == 8, "wrong denominators")
    for row, label, total in zip(rows, list(p.DOMAINS) + ["correct_value_unit", "correct_value_unit_bad_citation",
                                                        "invalid_replies"], [6]*5 + [18, 18, 30], strict=True):
        expected = []
        for v in p.ARMS:
            d = stats["arms"][v]
            passed = d["domains"][label]["pass"] if label in p.DOMAINS else d[label]
            expected.append(f"{passed} / {total}")
        require(row.locator("td").all_inner_texts() == expected, label)
    page.locator("#exports summary").click()
    layout(page, "opened pilot menu")
    menu = page.locator("#exports .menu-pop")
    menu.wait_for()
    require(menu.evaluate("""element => {
        const r=element.getBoundingClientRect();
        return r.left>=0 && r.right<=document.documentElement.clientWidth;
    }"""), "pilot export menu outside viewport")
    page.locator("#exports summary").press("Escape")


def main():
    html, study = build(), read(p.ASSET, p.CAPTURE)
    stats = p.analyze(study)
    with sync_playwright() as pw:
        browser = launch(pw)
        for width in WIDTHS:
            with visit(browser, html, "cs/benchmark", width=width) as page:
                verify_panel(page, stats)
                if width not in (320, 1280):
                    continue
                require(download(page, "pilot-save") == p.ASSET.read_bytes(), "round trip lost raw evidence")
                require(download(page, "pilot-credit") == p.CREDIT.read_bytes(), "wrong source notice")
                def activate(key):
                    b = page.locator("#"+key)
                    if width < 600:
                        b.tap()
                    else:
                        b.press("Enter")
                activate("pilot-example")
                expect(page.locator("#review-case")).to_have_value("9", timeout=7500)
                layout(page, "wrong year")
                require("154" in page.locator("#answer-left .response-pair").inner_text(), "lost quantity")
                require("R3" in page.locator("#answer-left .response-pair").inner_text(), "lost citation")
                require(page.locator(".review-table .irrelevant th").inner_text() == "R3", "irrelevant row")
                require(page.locator(".review-table .allowed th").inner_text() == "R1", "supporting row")
                require(page.locator(".review-table .forbidden th").inner_text() == "R2", "lost forbidden year")
                require(unseal(loads(download(page, "pilot-save"))) == study, "review sources")
                for contrast, arm in (("model", "large"), ("instruction", "reminder")):
                    if contrast == "instruction":
                        activate("nav-benchmark")
                        page.locator("#pilot-case").select_option("28")
                        activate("pilot-instruction")
                        expect(page.locator("#review-case")).to_have_value("28", timeout=7500)
                    expected = cp.analyze(p.compare(study, "small", arm))
                    require(json.loads(download(page, "share")) == expected, "redaction or pairing mismatch")
                    if width == 1280:
                        for i, row in enumerate(study["tasks"]):
                            page.locator("#review-case").select_option(str(i))
                            expect(page.locator(".task-review .caption bdi.ref")).to_have_text(
                                row["item"]["task"]["id"], timeout=7500)
                            for side, name in (("left", "small"), ("right", arm)):
                                slot = page.locator("#answer-"+side)
                                s = row["runs"][name]
                                require(slot.locator(".badge."+s["result"]["status"]).count() == 1, "wrong result")
                                content = [turn["output"]["content"] for turn in s["turns"]]
                                require(slot.locator(".turn pre:first-of-type").all_text_contents() == content,
                                        f"changed first reply {name} case {i}")
                            layout(page, f"{contrast} {i}")
                    else:
                        layout(page, f"{contrast} {width}")
                page.locator("#language").select_option("en")
                page.locator("html[lang=en]").wait_for()
                activate("nav-benchmark")
                page.locator("#pilot-reminder").wait_for()
                verify_panel(page, stats)
        supplement = check_citations(browser, html)
        print(json.dumps(dict(browser=browser.version, sha256=sha256(html).hexdigest(), supplement=supplement,
                              capture=stats["capture_sha256"], widths=list(WIDTHS), comparisons=2,
                              distinct_replays=90, cases=30, requests=0, touch=True, keyboard=True)))
        browser.close()


if __name__ == "__main__":
    main()
