"""Check both tutorial pages with and without JavaScript using isolated, offline Chromium."""

from __future__ import annotations

from itertools import product
import json
from pathlib import Path
import shutil

from . import first_steps
from .audit_citations import require

WIDTHS = (320, 375, 640, 768, 1024, 1280)


def _layout(page):
    require(page.evaluate("""() => document.documentElement.scrollWidth <= innerWidth &&
        [...document.querySelectorAll('button:not([hidden]), table, .paper, .answers, .recap li')]
        .filter(e=>e.getClientRects().length).every(e=>e.scrollWidth<=e.clientWidth+1)"""),
            "overflow in the practice page")


def _exercise(page, lang, data, screenshots):
    require(page.locator("#session").is_visible() and page.locator("#fallback").is_hidden(),
            "tutorial did not initialize")
    for start in range(3):
        for i, lesson in enumerate(data["lessons"]):
            item = lesson[lang]
            require(page.locator("#session h1").inner_text() == item["question"], "wrong question")
            for width in WIDTHS:
                page.set_viewport_size(dict(width=width, height=850))
                _layout(page)
                if start == i == 0 and width in (375, 1280) and screenshots:
                    page.screenshot(path=screenshots / f"{lang}-{width}.png", full_page=True)
            page.locator(".choice").nth(start).press("Enter")
            require(page.locator(".choice:disabled").count() == 3, "second attempt permitted")
            right, = [idx for idx, opt in enumerate(item["choices"]) if opt["passed"]]
            require(page.locator(".correct .letter").inner_text() == "ABC"[right], "wrong selected answer")
            require(page.locator(".incorrect").count() == int(right != start), "wrong choice highlighted")
            require(page.locator("#response p").inner_text() == item["reason"], "wrong explanation")
            page.locator("#response summary").press("Enter")
            require(json.loads(page.locator("#response pre").inner_text()) == item["choices"][right]["reply"],
                    "incorrect JSON shown")
            for width in WIDTHS:
                page.set_viewport_size(dict(width=width, height=850))
                _layout(page)
            if start == i == 0 and screenshots:
                page.screenshot(path=screenshots / f"{lang}-feedback.png", full_page=True)
            page.locator("#language").click()
            other = "cs" if lang == "en" else "en"
            require(page.locator("#response p").inner_text() == lesson[other]["reason"], "language lost progress")
            require(page.locator(".choice:disabled").count() == 3, "language switch reopened attempt")
            page.locator("#language").click()
            page.locator("#response .primary").press("Enter")
        require(page.locator(".recap li").count() == 3, "incomplete summary")
        require(page.locator(".finish h1").inner_text().endswith("1 / 3"), "incorrect total")
        for width in WIDTHS:
            page.set_viewport_size(dict(width=width, height=850))
            _layout(page)
        page.locator(".finish .primary").press("Enter")
    # Exercise every possible three-choice path, including the all-correct and all-wrong cases.
    for picks in product(range(3), repeat=3):
        score = sum(lesson[lang]["choices"][choice]["passed"]
                    for lesson, choice in zip(data["lessons"], picks, strict=True))
        value = page.evaluate("""picks=>{
            for (const i of picks) {
              document.querySelectorAll(".choice")[i].click();
              document.querySelector("#response .primary").click();
            }
            const result = document.querySelector(".finish h1").textContent;
            document.querySelector(".finish .primary").click();
            return result;
        }""", list(picks))
        require(value.endswith(f"{score} / 3"), "non-reproducible summary")
    page.locator(".choice").first.click()
    page.locator("#reset").click()
    require(page.locator(".choice:enabled").count() == 3 and page.locator("#reset").is_hidden(),
            "reset left an answer in place")


def check(folder, screenshots=None):
    """Use only the output of the trusted builder."""
    from playwright.sync_api import sync_playwright

    if screenshots:
        screenshots.mkdir()
    data = first_steps.build()
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=shutil.which("chromium"))
        try:
            for scripts in (True, False):
                context = browser.new_context(offline=True, java_script_enabled=scripts, accept_downloads=False)
                context.set_default_timeout(5000)
                context.on("request", lambda r: errors.append("network"))
                for lang, suffix in (("en", ""), ("cs", ".cs")):
                    page = context.new_page()
                    page.on("pageerror", lambda e: errors.append(type(e).__name__))
                    page.on("console", lambda m: errors.append("console error") if m.type == "error" else None)
                    raw = (folder / f"FirstSteps{suffix}.html").read_bytes()
                    require(raw == first_steps.render(lang, data), "use only the generated tutorial")
                    page.set_content(raw.decode())
                    if scripts:
                        _exercise(page, lang, data, screenshots)
                    else:
                        require(page.locator("#fallback section").count() == 3 and
                                page.locator("#session").is_hidden(), "incomplete static fallback")
                        page.set_viewport_size(dict(width=320, height=850))
                        for step, detail in zip(data["lessons"], page.locator("#fallback details").all(), strict=True):
                            detail.locator("summary").press("Enter")
                            require(step[lang]["reason"] in detail.inner_text(), "incorrect fallback answer")
                        _layout(page)
                    page.close()
                context.close()
            require(not errors, "unexpected requests or errors in tutorial")
        finally:
            browser.close()
    print("All 54 paths, 18 choices and 6 static fallbacks verified at widths from 320 to 1280. No requests or errors.")


if __name__ == "__main__":
    check(Path(__file__).resolve().parents[1] / "docs/demo")
