"""Exercise the trusted entry pages, prompt trials, CSV builder and save/restore path with offline Chromium.

Serve only trusted in-memory fixtures through Playwright's request interception.
The synthetic HTTPS origin supplies Web Crypto. No server, site or network is used.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from veritas import __version__
from veritas.archive import restore
from .audit_citations import require
from . import lab_project

ORIGIN = "https://veritas.invalid/"
WIDTHS = (320, 375, 640, 768, 1024, 1280)
LANGUAGE_APP = "languages/Veritas-Languages.html"


def _fits(page, label):
    for width in WIDTHS:
        page.set_viewport_size(dict(width=width, height=800))
        sizes = page.evaluate("""() => [document.documentElement, ...document.querySelectorAll('dialog[open]')]
              .map(element => [element.scrollWidth, element.clientWidth])""")
        require(all(a <= b + 1 for a, b in sizes), f"overflow at {width} in {label}: {sizes}")


def _save(page):
    with page.expect_download() as export:
        page.locator("#saveFile").click()
    data = json.loads(export.value.path().read_bytes())
    require(export.value.suggested_filename == "veritas-private-" + data["suite_sha256"][:12] + ".json",
            "different export name")
    return data


def _cross_check(saved):
    with TemporaryDirectory() as work:
        path = Path(work) / "report.json"
        path.write_text(json.dumps(saved), encoding="utf-8")
        fresh, _ = restore(path, path.parent, source="csv", original=None, counts_only=True)
    require(fresh["version"] == saved["version"] == __version__, "different dashboard version")
    require(len(fresh["runs"]) == len(saved["runs"]) == 2, "wrong number of rule runs")
    require(len(fresh["cases"]) == 24 and fresh["suite_sha256"] == saved["suite_sha256"],
            "different questions in the browser and the CLI")
    for left, right in zip(fresh["runs"], saved["runs"], strict=True):
        require(left["items"] == right["items"] and left["summary"] == right["summary"],
                "different decision or score in the browser and the CLI")


def _load(page, data):
    page.locator("#reportFile").set_input_files(
        dict(name="exercise.json", mimeType="application/json", buffer=json.dumps(data).encode()))
    page.locator("#loadFile").click()
    page.locator("#files:not([open]), #fileError:not([hidden])").first.wait_for(state="attached")


def _open(ctx, errors, start, lang, action):
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(type(e).__name__))
    page.on("console", lambda m: errors.append("console error") if m.type == "error" else None)
    page.goto(ORIGIN + start)
    if action == "csv":
        require(page.locator("html").get_attribute("lang") == lang, "wrong menu language")
        _fits(page, "start")
        for control in page.locator("details > summary").all():
            control.press("Enter")
        _fits(page, "expanded menu")
    page.locator(f'a[href="explore/START.html#{action}-{lang}"]').press("Enter")
    dialog = "#builder" if action == "csv" else "#files"
    page.locator(dialog).wait_for(state="visible")
    require(page.locator("html").get_attribute("lang") == lang, "the menu language was lost")
    _fits(page, "dialog " + action)
    return page


def _roundtrip(ctx, errors, start, lang):
    page = _open(ctx, errors, start, lang, "csv")
    upload = page.locator("#csvFile")
    upload.set_input_files(dict(name="rows.csv", mimeType="text/csv", buffer=b"id,id,value,unit\nX,X,1,m\n"))
    page.locator("#buildStatus").wait_for(state="visible")
    require(page.locator("#buildSubmit").is_disabled(), "duplicate CSV headings passed")
    upload.set_input_files(dict(name="rows.csv", mimeType="text/csv", buffer=lab_project.SAMPLE))
    page.locator("#csvPreview").wait_for(state="visible")
    page.locator("#buildLang").select_option("paired")
    page.locator("#suiteName").fill("Tři rozhodnutí")
    _fits(page, "CSV preview")
    page.locator("#buildSubmit").click()
    page.locator("#builder").wait_for(state="hidden")
    _fits(page, "dashboard")
    page.locator("#openFiles").click()
    saved = _save(page)
    _cross_check(saved)
    page.close()

    # Start afresh. No original table or previous in-memory cases are present.
    page = _open(ctx, errors, start, lang, "saved")
    changed = deepcopy(saved)
    changed["cases"][0]["question"] += "?"
    _load(page, changed)
    require(page.locator("#fileError").is_visible(), "accepted a changed question")
    # Stored totals are never authoritative. Keep the evidence and alter only a stored verdict.
    stale = deepcopy(saved)
    item = next(iter(stale["runs"][0]["items"].values()))
    item["passed"] = not item["passed"]
    stale["runs"][0]["summary"]["passed"] = 9999
    _load(page, stale)
    require(page.locator("#files").is_hidden(), "failed to restore a valid report")
    page.locator("#openFiles").click()
    checked = _save(page)
    for field in ("runs", "cases", "suite_sha256", "selection"):
        if field == "runs":
            for a, b in zip(saved[field], checked[field], strict=True):
                require(a["items"] == b["items"] and a["summary"] == b["summary"],
                        "verdict or score was not recalculated")
        else:
            require(saved[field] == checked[field], "restore changed " + field)
    _cross_check(checked)
    page.close()
    return saved["suite_sha256"]


def _prompt_links(ctx, errors, start, lang):
    for query, control in (("guide=trial", "#trial-note-1"), (f"guide=anchor&set={lang}", "#anchor-save")):
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(type(e).__name__))
        page.on("console", lambda m: errors.append("console error") if m.type == "error" else None)
        page.goto(ORIGIN + start)
        require(f"Veritas {__version__}" in page.locator(".hero .kicker").text_content(),
                "wrong version on the download landing page")
        page.locator(f'a[href="{LANGUAGE_APP}?{query}#{lang}"]').press("Enter")
        page.locator(control).wait_for(state="visible")
        require(page.locator("html").get_attribute("lang") == lang, "wrong application language")
        if query == "guide=trial":
            require("{qid}" in page.input_value(control), "missing trial example")
        else:
            require(page.input_value("#anchor-code") == lang, "wrong recorded question language")
        _fits(page, query)
        page.close()


def check(folder):
    """Use only the extracted release built from the current checkout."""
    from playwright.sync_api import sync_playwright

    files = {ORIGIN + n: (folder / n).read_bytes() for n in ("index.html", "index.cs.html", "explore/START.html")}
    require(files[ORIGIN + "explore/START.html"] == (Path(__file__).resolve().parents[1] / "START.html").read_bytes(),
            "use the matching trusted dashboard")
    app = (folder / LANGUAGE_APP).read_bytes()
    require(app == (Path(__file__).resolve().parents[1] / "Veritas-Languages.html").read_bytes(),
            "use the matching trusted language workspace")
    for query in ("guide=trial", "guide=anchor&set=cs", "guide=anchor&set=en"):
        files[ORIGIN + LANGUAGE_APP + "?" + query] = app
    errors, requests, checks = [], [], []

    def fixture(route):
        url = route.request.url
        if url not in files or route.request.resource_type != "document":
            errors.append("unexpected request")
            route.abort()
            return
        requests.append(url)
        route.fulfill(status=200, content_type="text/html; charset=utf-8", body=files[url])

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=shutil.which("google-chrome")
                                     or shutil.which("chromium"), chromium_sandbox=True)
        try:
            for lang, start, locale in (("cs", "index.cs.html", "en-US"), ("en", "index.html", "cs-CZ")):
                ctx = browser.new_context(offline=True, locale=locale, service_workers="block", accept_downloads=True)
                ctx.set_default_timeout(6000)
                ctx.route("**/*", fixture)
                checks.append(_roundtrip(ctx, errors, start, lang))
                _prompt_links(ctx, errors, start, lang)
                ctx.close()
        finally:
            browser.close()
    require(len(requests) == 16 and not errors and checks[0] == checks[1], "unexpected requests or different runs")
    print("Both menu languages and six widths passed, including prompt trials and Anchor-72.")
    print("Offline CSV, export, fresh import and rescore match Python.")
    print("Suite SHA-256", checks[0])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("folder", type=Path, help="trusted extracted ZIP directory")
    check(parser.parse_args().folder)
