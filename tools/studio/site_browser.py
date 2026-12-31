"""Exercise the proposed website and old bookmarks locally without contacting any site."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from . import fixture, site
from .browser import layout, require
from .delivery_browser import isolated

OLD_PATHS = (
    ("evidence=p02&view=compare", "cs", "#ev-pair-summary", 390),
    ("evidence=e12", "en", "#ev-case", 1360),
    ("models=1&study=matched", "en", "#study-matched", 1280),
    ("replay=s09&model=smol", "cs", "#replay-index", 360),
    ("try=1", "fr", "#one-reply", 1280),
    ("guide=1", "en", "#guide-start", 375),
    ("guide=trial", "de", "#trial-note-1", 1100),
    ("guide=places&table=aurora&reader=qwen3-8b&set=cs&case=a09", "en", "#places-tie", 1280),
    ("guide=anchor&table=ferries&reader=qwen25-05&set=en&case=f08", "cs", "#anchor-save", 390),
    ("guide=relay&set=cs&case=r15", "cs", "#guide-relay-language", 1200),
)
REPO = "https://github.com/tomasek98765-sys/veritas-table-bench"


def old_routes(browser, pages):
    for query, code, target, width in OLD_PATHS:
        # The first document simulates a bookmark from an external referral. Unknown parameters stay behind.
        old = "?" + query + "&ignored=UNRECOGNIZED"
        new = "classic.html?" + query
        sources = {old: pages["index.html"], new: pages["classic.html"]}
        with isolated(browser, sources, width, True) as (tab, base, requests):
            tab.goto(base + old + "#" + code, wait_until="commit")
            tab.locator(target).wait_for(state="visible")
            require(requests == [old, new], (target, "wrong navigation"))
            require(tab.locator("html").get_attribute("lang") == code, (target, "lost language"))
            if target == "#ev-pair-summary":
                require(tab.locator(target).get_attribute("data-outcome") == "only_second", "wrong response pair")
                tab.locator("#ev-cite-0-B").tap()
                tab.locator("#ev-cite-0-A").tap()
                require(tab.locator(target).get_attribute("data-outcome") == "both_pass", "repair failed")
            if target == "#ev-case":
                require(tab.input_value(target) == "e12", "lost assignment")
            if target == "#replay-index":
                require(tab.input_value(target) == "s09", "lost replay")
                require(tab.locator("#replay-model-smol").get_attribute("aria-pressed") == "true", "wrong model")
            if target == "#study-matched":
                require(tab.locator(target).get_attribute("aria-pressed") == "true", "wrong study")
            if target in ("#anchor-save", "#places-tie"):
                require(tab.input_value("#anchor-code") == ("cs" if target=="#places-tie" else "en"),
                        "mixed up question and interface languages")
            if target == "#guide-relay-language":
                require(tab.input_value(target) == "cs", "wrong replay language")


def current_routes(browser, pages):
    for key, start, target, width in (("", "en", "#finding.fail", 320),
                                      ("index.html", "cs/studio", "#quick-example", 1280),
                                      ("?guide=unknown", "ar/compare", "#compare-outcomes", 390),
                                      ("?extra=1", "ja/benchmark", "#pilot-small", 1280)):
        with isolated(browser, {key: pages["index.html"]}, width, True) as (tab, base, requests):
            tab.goto(base+key+"#"+start)
            tab.locator(target).wait_for(state="visible")
            tab.locator("#site-classic").wait_for()
            lang = start.split("/")[0]
            require(tab.locator("html").get_attribute("lang") == lang, "wrong initial language")
            for code in (list(site.LINKS) if not key else [lang]):
                tab.locator("#language").select_option(code)
                tab.locator("#editions[lang="+code+"]").wait_for()
                expected = [*site.LINKS[code], "GitHub"]
                require(tab.locator("#editions a").all_text_contents() == expected, "mismatched links")
                for name, url in (("download", REPO+"/releases/latest"),
                                  ("classic", "classic.html#"+code), ("source", REPO)):
                    item = tab.locator("#site-"+name)
                    require(item.get_attribute("href") == url and item.get_attribute("target") == "_blank"
                            and item.get_attribute("rel") == "noopener noreferrer", "unsafe link")
                layout(tab, code)
            require(requests == [key] and not tab.evaluate("()=>localStorage.length||sessionStorage.length"),
                    "unexpected navigation or storage")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--site", type=Path, help="directory staged for review")
    args = parser.parse_args()
    pages = site.pages()
    if args.site:
        pages = {n: fixture.checked(body, args.site/n) for n, body in pages.items()}
    with sync_playwright() as pw:
        browser = fixture.launch(pw)
        try:
            current_routes(browser, pages)
            old_routes(browser, pages)
            print(json.dumps(dict(browser=browser.version, current=4, languages=len(site.LINKS),
                                  old=len(OLD_PATHS), external_requests=0,
                                  sha256={k:sha256(v).hexdigest() for k,v in pages.items()}), indent=2))
        finally:
            browser.close()


if __name__ == "__main__":
    main()
