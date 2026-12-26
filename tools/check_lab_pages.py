"""Check the practice overview, paired filters and citation failures in an offline Chromium."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from . import lab_project, lab_result
from .audit_citations import require
from .check_pair_pages import inspect as inspect_pairs


def check(folder, screenshots=None):
    """Use only the trusted output of the built-in two-rule practice."""
    from playwright.sync_api import sync_playwright

    comparison = json.loads((folder / "paired.json").read_bytes())
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=shutil.which("chromium"))
        try:
            context = browser.new_context(offline=True, accept_downloads=False)
            context.set_default_timeout(5000)
            context.on("request", lambda r: errors.append("network"))

            def document():
                # set_content keeps prior CSP policies in the same document. Give
                # each page its own policy, just like opening separate files.
                page = context.new_page()
                page.on("pageerror", lambda e: errors.append(type(e).__name__))
                page.on("console", lambda m: errors.append("console error") if m.type == "error" else None)
                return page

            for lang, suffix in (("en", ""), ("cs", ".cs")):
                page = document()
                page.set_content((folder / f"index{suffix}.html").read_text(encoding="utf-8"))
                require(page.locator("html").get_attribute("lang") == lang, "wrong local overview")
                require([s.split()[0] for s in page.locator(".score").all_text_contents()] == ["12", "24"],
                        "missing or different example scores")
                require(page.locator(".primary").get_attribute("href") == "audit/review.html", "review link")
                page.locator("summary").press("Enter")
                require(page.locator("details code").is_visible(), "verification details not keyboard accessible")
                for width in (320, 375, 640, 960, 1280):
                    page.set_viewport_size(dict(width=width, height=800))
                    require(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "overview overflow")
                    if screenshots and width in (375, 1280):
                        page.screenshot(path=screenshots / f"overview-{lang}-{width}.png", full_page=True)
                page.close()
                page = document()
                inspect_pairs(page, comparison, folder / f"Pairs{suffix}.html", lang)
                page.close()
                page = document()
                page.set_content((folder / "audit/review.html").read_text(encoding="utf-8"))
                page.locator("#app").wait_for(state="visible")
                page.locator("#" + lang).click()
                for key, count in (("all", 24), ("failed", 12), ("fixed", 12), ("regressed", 0),
                                   ("unsupported", 12), ("new-unsupported", 0), ("cited-number", 12)):
                    page.locator("#mode").select_option(key)
                    label = page.locator("#count").inner_text()
                    require(label.startswith(f"{int(count > 0)} / {count} "), f"wrong count for {key}")
                expected = {p[k] for p in comparison["pairs"] for k in ("cs", "en") if "fixed" in p["events"][k]}
                found = set()
                for i in range(12):
                    if i:
                        page.locator("#next").click()
                    found.add(page.locator("#ids").inner_text().split(" · ")[-1])
                require(found == expected and len(found) == 12, "wrong cited-number failures")
                page.locator("#clear").click()
                for width in (320, 375, 640, 960, 1280):
                    page.set_viewport_size(dict(width=width, height=800))
                    require(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "review overflow")
                page.close()
            require(not errors, "unexpected requests or browser errors")
            print("Two overviews, 40 layouts, 14 review filters, 12 failure IDs per language, no network/errors.")
        finally:
            browser.close()


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        study, receipt = lab_project.create(Path(work) / "trial", practice=True)
        lab_result.collect(study, receipt)
        check(study.results)
