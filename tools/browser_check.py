"""Check trusted, locally built Veritas reports in isolated offline Chromium.

Optional developer tool. Install Playwright and its Chromium or pass a local
browser executable. No running server, shared browser profile or login is used.
"""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.language_demo import showcase
from veritas.languages import counts_only

ROOT = Path(__file__).resolve().parents[1]
WIDTHS = (320, 390, 768, 840, 841, 1024, 1280)


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def fits(page, width, step):
    actual = page.evaluate("document.documentElement.scrollWidth")
    check(actual <= width, f"{step} needs {actual}px at {width}px")


def starter(page, width, screenshots):
    page.set_content((ROOT / "START.html").read_text(encoding="utf-8"))
    page.locator("#question").wait_for()
    compact = width <= 840
    check(page.locator("#suiteSelect").is_visible() == compact, "Suite picker breakpoint")
    check(page.locator("#switch").is_visible() != compact, "Desktop navigation breakpoint")
    initial = page.locator("#question").inner_text()
    for language in ("cs", "en"):
        page.locator("#" + language).click()
        check(page.locator("html").get_attribute("lang") == language, "Interface language")
        check(page.locator("#question").inner_text() == initial, "Switch translated a question")
        fits(page, width, f"START {language}")
    if screenshots and width in (390, 1280):
        page.screenshot(path=screenshots / f"report-{width}.png")
    if compact:
        page.locator("#suiteSelect").select_option("1")
        page.locator("#showList").click()
    else:
        page.locator("#switch button").nth(1).click()
    page.locator("#search").fill("c017")
    check(page.locator("#quantity").inner_text() == "1 of 20", "Corrections filter")
    page.locator("#list button").first.click()
    check("c017" in page.locator("#case").inner_text(), "Filtered case")
    page.locator("#showRows").click()
    fits(page, width, "Expanded evidence")


def example(page, width, folder, expected, screenshots):
    page.set_content((folder / "CS-EN.html").read_text(encoding="utf-8"))
    page.locator("#en").click()
    page.get_by_role("button", name="CS / EN differences 6", exact=True).click()
    check(page.locator("#quantity").text_content() == "12 of 60", "Six different pairs")
    check(page.locator("#languageReview").is_visible(), "Missing language diagnostics")
    fits(page, width, "Paired diagnostics")
    if screenshots and width in (390, 1280):
        page.locator("#languageReview").screenshot(path=screenshots / f"pairs-{width}.png")
    for field in ("status_changed", "value_changed", "unit_changed", "citations_changed",
                  "unsafe_only_cs", "unsafe_only_en", "same_failed"):
        page.locator("#languageCounts ." + field).click()
        total = expected[0]["runs"][1][field] * 2
        check(page.locator("#quantity").text_content() == f"{total} of 60", field)
        first = page.locator("#case").inner_text()
        page.locator("#parallel").click()
        check(first != page.locator("#case").inner_text(), f"Missing partner for {field}")
        page.locator("#cs").click()
        check(page.locator("#quantity").text_content() == f"{total} z 60", field)
        fits(page, width, "Filtered diagnostics " + field)
        page.locator("#en").click()
    check_download(page, expected[0])
    if width <= 840:
        page.locator("#suiteSelect").select_option("1")
    else:
        page.locator("#switch button").nth(1).click()
    if not page.locator("#analysis").is_visible():
        page.locator("#analyze").click()
    check(page.locator("#languageCounts .new_differences b").inner_text() == "1", "New difference")
    if screenshots and width in (390, 1280):
        page.mouse.move(0, 0)
        page.locator("#languageReview").screenshot(path=screenshots / f"changes-{width}.png")
    for field, code in (("new_differences", "C19"), ("resolved_differences", "A12")):
        page.locator("#languageCounts ." + field).click()
        check(page.locator("#quantity").text_content() == "2 of 60", field)
        check(code in page.locator("#question").inner_text(), "Unexpected transition")
        page.locator("#parallel").click()
        check(code in page.locator("#question").inner_text(), "Mismatched transition")
        fits(page, width, "Revision " + field)
    page.locator("#languageCounts .persistent_differences").click()
    check(page.locator("#quantity").text_content() == "10 of 60", "Persistent differences")
    page.locator("#baseRun").select_option("1")
    page.locator("#report button.run").first.click()
    page.locator("#languageCounts .new_differences").click()
    check("A12" in page.locator("#question").inner_text(), "Reversed comparison")
    check_download(page, expected[1])


def check_download(page, expected):
    with page.expect_download() as downloaded:
        page.locator("#languageDownload").click()
    check(downloaded.value.suggested_filename == "veritas-languages.json", "Download filename")
    data = json.loads(downloaded.value.path().read_text(encoding="utf-8"))
    check(data == expected, "The browser download does not match Python")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", help="path to a locally installed Chromium executable")
    parser.add_argument("--screenshots", type=Path, help="new directory for optional examples")
    args = parser.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        parser.error("this optional check needs the Playwright Python package")
    if args.screenshots:
        args.screenshots.mkdir(parents=True)
    with TemporaryDirectory() as work, sync_playwright() as pw:
        folder = Path(work) / "example"
        expected = [counts_only(result) for result in showcase(folder)]
        browser = pw.chromium.launch(headless=True, executable_path=args.chromium)
        print("Chromium", browser.version)
        for width in WIDTHS:
            errors = []
            context = browser.new_context(offline=True, accept_downloads=True, locale="en-US",
                                          viewport={"width": width, "height": 1030})
            context.set_default_timeout(5000)
            for step in (starter, example):
                page = context.new_page()
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                page.on("request", lambda req: errors.append(req.url) if
                        req.url.startswith(("http://", "https://")) else None)
                if step is starter:
                    starter(page, width, args.screenshots)
                else:
                    example(page, width, folder, expected, args.screenshots)
                check(not errors, f"Browser errors or network requests at {width}px: {errors}")
                page.close()
            context.close()
            print(f"{width}px OK", flush=True)
        browser.close()


if __name__ == "__main__":
    main()
