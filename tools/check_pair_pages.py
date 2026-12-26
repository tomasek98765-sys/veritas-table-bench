"""Exercise every nonempty filter in an isolated offline Chromium using trusted, regenerated HTML."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from .audit_citations import require
from .compare_pairs import output


def inspect(page, data, path, lang):
    page.set_content(path.read_text(encoding="utf-8"))
    require(page.locator("html").get_attribute("lang") == lang, "wrong locale")
    expected = defaultdict(list)
    for row in data["pairs"]:
        ids = [row["cs"], row["en"]]
        expected["all"] += ids
        expected[row["before"] + "-" + row["after"]] += ids
        for event in set(row["events"]["en"] + row["events"]["cs"]):
            expected[event] += ids
        if {row["before"], row["after"]} == {"cs_only", "en_only"}:
            expected["swap"] += ids

    def check(key):
        shown = page.locator("li:visible code").all_text_contents()
        require(shown == expected[key], "different pairs shown for " + key)

    check("all")
    require(page.locator("a[href^='#show-']").count() == len(expected)-1, "incomplete controls")
    for mode in ("light", "dark"):
        page.emulate_media(color_scheme=mode)
        for width in (320, 375, 640, 960, 1280):
            page.set_viewport_size(dict(width=width, height=800))
            require(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),
                    "page too wide")
            require(page.locator("table.matrix").evaluate("t=>t.scrollWidth<=t.clientWidth+1"),
                    "matrix overflow")
        for key in sorted(set(expected)-{"all"}):
            control = page.locator(f'a[href="#show-{key}"]')
            control.press("Enter")
            page.locator(f'#show-{key}').wait_for(state="visible")
            check(key)
            page.locator(f'#show-{key} a[href="#all"]').click()
            page.locator("#all").wait_for(state="visible")
            check("all")
    print(lang, 2*(len(expected)-1), "filters with reset verified,", len(expected["all"]),
          "IDs, 10 layouts verified")


def check_pages(folder):
    from playwright.sync_api import sync_playwright
    data = output(folder, example=True)
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=shutil.which("chromium"))
        try:
            context = browser.new_context(offline=True, accept_downloads=False)
            context.set_default_timeout(6000)
            context.on("request", lambda r: errors.append("network"))
            for lang, suffix in (("en", ""), ("cs", ".cs")):
                page = context.new_page()
                page.on("pageerror", lambda e: errors.append(type(e).__name__))
                page.on("console", lambda m: errors.append("console error") if m.type == "error" else None)
                inspect(page, data, folder / f"Pairs{suffix}.html", lang)
                page.close()
            require(not errors, "unexpected requests or browser errors")
            print("No network requests, page or console errors.")
        finally:
            browser.close()


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        check_pages(Path(work) / "comparison")
