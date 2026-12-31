"""Exercise the actual landing links of a checked Studio ZIP in isolated Chromium."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from tools.collection_verify import audit
from veritas.studio.webpage import LOCALES
from . import fixture, landing, verify, worksheet
from .browser import layout, require

MODES = {
    "agent/rollback": "#finding.fail",
    "studio": "#quick-example",
    "compare": "#compare-outcomes",
    "benchmark": "#pilot-small",
}


@contextmanager
def isolated(browser, sources, width, secure, *, js=True):
    """Serve only the locally verified HTML pages as documents, with no network."""
    origin = ("https" if secure else "http") + "://veritas.invalid/desktop/Veritas/"
    context = browser.new_context(offline=True, java_script_enabled=js, service_workers="block",
                                  viewport={"width": width, "height": 780},
                                  has_touch=width <= 600, is_mobile=width <= 600, locale="en-US")
    tab = context.new_page()
    tab.set_default_timeout(12000)
    errors, requests = [], []
    tab.on("pageerror", lambda e: errors.append(str(e)[:160]))
    tab.on("console", lambda m: errors.append(m.text[:160]) if m.type == "error" else None)

    def serve(route):
        request = route.request
        name = request.url.removeprefix(origin)
        if (request.url.startswith(origin) and name in sources and request.resource_type == "document"
                and request.method == "GET" and request.frame == tab.main_frame):
            requests.append(name)
            route.fulfill(status=200, content_type="text/html; charset=utf-8", body=sources[name])
        else:
            errors.append("unexpected request " + request.resource_type)
            route.abort()

    context.route("**/*", serve)
    try:
        yield tab, origin, requests
        require(not errors, errors[:2])
    finally:
        context.close()


def tour(browser, root, files, lang, width, secure):
    with isolated(browser, files, width, secure) as (page, url, requests):
        entry = url + landing.PAGES[lang]

        def go(selector):
            link = page.locator(selector)
            if width <= 600:
                link.tap()
            else:
                link.press("Enter")

        page.goto(entry)
        page.locator("main h1").wait_for()
        layout(page, entry)
        page.locator("summary").click()
        layout(page, entry + " expanded")
        paths = page.locator("a[href]").evaluate_all("aa=>aa.map(a=>a.getAttribute('href'))")
        for path in paths:
            leaf = path.split("#")[0]
            target = root / leaf
            require(target.resolve().is_relative_to(root.resolve()) and target.is_file(), ("missing", leaf))
        require(page.locator(".langs a").count() == len(LOCALES), "missing languages")
        other = "cs" if lang == "en" else "en"
        go(f"nav [hreflang={other}]")
        page.locator(f"html[lang={other}]").wait_for()
        for mode, selector in MODES.items():
            page.goto(entry)
            go(f'a[href="{landing.APP}#{lang}/{mode}"]')
            page.locator(selector).first.wait_for()
            require(page.locator("html").get_attribute("lang") == lang, "wrong link language")
            require(page.locator("#nav-" + mode.split("/")[0]).get_attribute("aria-current") == "page",
                    "wrong view")
            require(page.evaluate("()=>Boolean(globalThis.crypto?.subtle)") == secure, "checksum path")
            require(not page.evaluate("()=>localStorage.length||sessionStorage.length||document.cookie"),
                    "unexpected persistence")
            layout(page, mode)
            if mode == "agent/rollback":
                require(page.locator("#scenario").input_value() == "rollback", "not the advertised example")
                go("#rerun")
                page.locator("#finding.pass").wait_for()
            elif mode == "studio":
                go("#quick-example")
                page.locator("#table-verdict.fail").wait_for()
                with page.expect_download() as save:
                    go("#quick-share")
                result = save.value.path().read_bytes()
                require(json.loads(result)["rows"][0]["first"] == "excluded_citation", "wrong reason")
                require(all(s not in result for s in (b"P1", b"P2", b"490", b"Aloe")), "raw details in summary")
            elif mode == "benchmark":
                go("#catalog-open")
                page.locator("#catalog-case-id").wait_for()
                require(page.locator("#catalog-case-id").inner_text() == "cite-0100", "catalog load")
        page.goto(entry)
        require(page.locator(f'a[href="{verify.HANDOUT}"][download]').count() == 1, "participant archive link")
        go(f'a[href="tryout/OBSERVER.html#{lang}"]')
        page.locator("#consent").wait_for()
        require(page.locator("#lang").input_value() == lang and page.locator("#start").is_disabled()
                and page.locator("#save").is_disabled(), "wrong language or nonempty observer session")
        require(sha256(files[landing.APP]).hexdigest() in page.locator("#app-pin").text_content(),
                "observer references a different Studio")
        require(requests.count(landing.APP) == len(MODES), "extra or missing documents")
        return {"lang": lang, "width": width, "native_digest": secure, "links": len(paths), "routes": len(MODES),
                "observer": "empty", "participant_files": 2,
                "summary_sha256": sha256(result).hexdigest()}


def exercise(browser, root):
    files = {path: fixture.checked(landing.page(lang), root / path) for lang, path in landing.PAGES.items()}
    files[landing.APP] = fixture.build(root / landing.APP)
    files["tryout/OBSERVER.html"] = fixture.checked(worksheet.FORM.read_bytes(), root / "tryout/OBSERVER.html")
    task = fixture.checked(worksheet.CARD.read_bytes(), root / "tryout/TASK.txt")
    inner = verify.archive((root / verify.HANDOUT).read_bytes(), landing.PARTICIPANT + "/", 4 * verify.MB)
    require(inner == {landing.APP: files[landing.APP], "TASK.txt": task}, "unexpected participant material")
    with isolated(browser, files, 360, False, js=False) as (page, url, requests):
        page.goto(url + landing.APP)
        require("JavaScript" in page.locator("noscript").inner_text(), "no script-free guidance")
    profiles = [("en", 1360, True), ("cs", 390, False), ("cs", 1220, True), ("en", 320, False)]
    out = [tour(browser, root, files, *args) for args in profiles]
    require(len({x["summary_sha256"] for x in out}) == 1, "summary bytes changed")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--manifest-sha256", required=True, help="trusted build record's archive_manifest_sha256")
    args = parser.parse_args()
    integrity = audit(args.folder, args.manifest_sha256, strict=True)
    require(integrity["ok"], "not a clean extraction")
    with sync_playwright() as pw:
        browser = fixture.launch(pw)
        try:
            checks = exercise(browser, args.folder)
            print(json.dumps(dict(browser=browser.version, checks=checks, integrity=integrity,
                                  external_requests=0, scripts_disabled=True), indent=2))
        finally:
            browser.close()


if __name__ == "__main__":
    main()
