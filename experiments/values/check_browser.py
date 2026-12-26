"""Exercise the two Values-96 examples from a trusted local extraction in offline Chromium."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil

from tools import value_inspect
from .verify import check


def inspect(page, path, language, practice):
    data = json.loads(path.read_bytes().split(b'<script type="application/json" id="payload">')[1].split(b"</script>")[0])
    check(data["practice"] == practice and len(data["questions"]) == 24, "wrong example")
    # Exercise the generated document in memory with networking disabled. No file navigation.
    rendered = value_inspect.render(data, language)
    check(rendered == path.read_bytes(), "test only the current self-contained application")
    page.set_content(rendered.decode("utf-8"))
    page.locator("main").wait_for(state="visible", timeout=6000)
    check(page.locator("html").get_attribute("lang") == language, "wrong language")
    check(page.locator("#pick option").count() == 24, "incomplete selector")
    first = page.locator("#pick").input_value()
    before = page.locator("#wording").text_content()
    other = "cs" if language == "en" else "en"
    page.locator("#"+other).click()
    check(page.locator("html").get_attribute("lang") == other and
          page.locator("#wording").text_content() == before, "language switch changed the prompt")
    page.locator("#paired").click()
    check(page.locator("#wording").text_content() != before, "translation switch stuck")
    page.locator("#paired").click()
    check(page.locator("#pick").input_value() == first, "translation failed round trip")
    page.locator("#"+language).click()
    for flag, size in (("follow",8 if practice else 0), ("weak",0 if practice else 8),
                       ("unsupported",0 if practice else 8), ("incomplete",0 if practice else 4)):
        page.locator("#filter").select_option(flag)
        check(page.locator("#pick option").count() == size and page.locator("#empty").is_visible() == (not size),
              "incorrect selection for " + flag)
    page.locator("#clear").click()
    page.locator("#search").fill(data["questions"][5]["ids"][3])
    check(page.locator("#pick option").count() == 1 and page.locator("#pick").input_value()=="5"
          and page.locator("#v3").get_attribute("aria-pressed") == "true", "case search failed")
    page.locator("#clear").click()
    shown = []
    for i, question in enumerate(data["questions"]):
        page.locator("#pick").select_option(str(i))
        check(page.locator("#wording").text_content() == question["text"], "displayed question changed")
        for arm in range(4):
            page.locator("#v"+str(arm)).click()
            raw = page.locator("#answers pre").all_text_contents()
            check(raw == [r["groups"][i]["answers"][arm]["raw"] for r in data["readers"]],
                  "wrong raw answer on screen")
            shown.extend(raw)
    for width in (320,390,768,1024,1440):
        page.set_viewport_size({"width":width,"height":850})
        page.locator("#clear").click()
        page.locator("#jump").click()
        check(page.evaluate("document.activeElement.id") == "example", "focus not moved")
        check(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "page too wide")
        page.locator("#return").click()
        check(page.evaluate("document.activeElement.id") == "browse", "focus did not return")
    print(path.name, len(shown), "displayed attempts, 5 layouts and 4 filter totals verified", flush=True)


def check_pages(folder):
    from playwright.sync_api import sync_playwright
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=shutil.which("chromium"))
        try:
            context = browser.new_context(offline=True, accept_downloads=False)
            context.set_default_timeout(6000)
            context.on("request", lambda r: errors.append("network"))
            for name in ("Values-96","Practice"):
                for language, suffix in (("en",""),("cs",".cs")):
                    page = context.new_page()
                    page.on("pageerror", lambda e: errors.append(type(e).__name__))
                    page.on("console", lambda m: errors.append("console error") if m.type=="error" else None)
                    inspect(page, folder / (name+suffix+".html"), language, name=="Practice")
                    page.close()
            check(not errors, "unexpected requests or browser errors")
            print("No network requests, page or console errors.")
        finally:
            browser.close()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--folder", required=True, type=Path, help="trusted explore directory")
    check_pages(cli.parse_args().folder)
