"""Offline browser checks for the optional qualifier, local row search and full private reports."""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil

from veritas.world import LANGUAGES, columns, guided
from veritas.world.results import rules
from veritas.protocol import encoded
from .check_guide import click, view
from .check_ui import download, isolated, layout, require, shot, switch, upload
from .guide import labels
from .page import page

SOURCE = "code,place,area,value,unit,spare\n" + "".join(
    f"{i:04d},Lípa {i // 2},A{i % 2},{i},kg,NOT_FOR_THE_MODEL\n" for i in range(200))
ROWS = columns.mapped(SOURCE, ["code", "place", "value", "unit"], qualifier="area")


def search(tab, target, text, n):
    within = tab.locator(target)
    within.locator('input[type="search"]').fill(text)
    require(within.locator("tbody tr:visible").count() == n, "unexpected search count")


def mapping(tab, language):
    switch(tab, language)
    click(tab, "guide-custom")
    click(tab, "map-example")
    require(tab.input_value("#map-qualifier") == "region", "example uses an explicit qualifier")
    click(tab, "map-preview")
    view(tab, "map-apply")
    layout(tab, language + " example")
    tab.fill("#map-text", SOURCE)
    click(tab, "map-read")
    require(tab.input_value("#map-qualifier") == "", "do not infer a disambiguator")
    for n, field in enumerate(("code", "place", "value", "unit")):
        tab.select_option("#map-" + str(n), field)
    click(tab, "map-preview")
    require(labels()[language]["repeatedLabel"] in tab.inner_text("#notice"), "duplicate guidance")
    tab.select_option("#map-qualifier", "area")
    click(tab, "map-preview")
    view(tab, "map-apply")
    require("NOT_FOR_THE_MODEL" not in tab.inner_text("table"), "unselected field")
    tab.select_option("#map-qualifier", "")
    require(not tab.locator("#map-apply").count(), "stale preview retained")
    tab.select_option("#map-qualifier", "area")
    click(tab, "map-preview")
    search(tab, ".searchable", "Li\u0301pa 99", 2)
    layout(tab, language + " search results")
    search(tab, ".searchable", "0199", 1)
    click(tab, "map-apply")
    require(tab.locator(".guide-table tbody tr").count() == 200, "search unexpectedly changed the table")
    tab.select_option("#guide-language", "cs")
    click(tab, "guide-start")
    view(tab, "guide-reply-0")
    project = guided.select(ROWS, "cs", "quick")
    require(project.packet.records[0]["prompt"] == tab.input_value("#guide-prompt"), "different issued question")
    saved = download(tab, "guide-save")
    require(b"NOT_FOR_THE_MODEL" not in saved and len(guided.restore(saved)[0].rows) == 200, "saved projection")


def report(tab, browser):
    project = guided.select(ROWS, "cs", "six")
    # Deterministic two-selector parser for UI assertions, no model is called.
    replies = [dict(id=req["id"], prompt_sha256=req["prompt_sha256"], outcome="response",
                    output=encoded(p).decode()) for req, p in
               zip(project.packet.records, rules(project, "both"), strict=True)]
    raw = guided.save(project, "six", [dict(name="LOCAL_READER", replies=replies)])
    upload(tab, "guide-file", "case.json", raw)
    view(tab, "guide-report")
    private = download(tab, "guide-report")
    require(all(v not in private for v in (b"LOCAL_READER", b"NOT_FOR_THE_MODEL", "Lípa".encode())),
            "private table in aggregate report")
    tab.check("#guide-full")
    data = download(tab, "guide-report")
    with isolated(browser, data, mobile=True, scripts=False) as proof:
        require(proof.locator("#report-source tbody tr").count() == 200, "missing source")
        require(proof.locator(".gr-item").count() == 6 and proof.locator(".gr-item tbody tr").count() <= 12,
                "source copied into every question")
        require(not proof.locator("input,button,script,a,form,link").count(), "active report content")
        layout(proof, "long report")
    tab.locator("#guide-evidence summary").first.click()
    marker = "#guide-evidence .searchable"
    search(tab, marker, "0199", 1)
    search(tab, marker, "", 200)
    tab.locator(marker + ' input[type="checkbox"]').check()
    required = tab.locator(marker + " .gr-needed").count()
    require(tab.locator(marker + " tbody tr:visible").count() == required, "evidence filter")
    layout(tab, "narrow evidence")


def main():
    from playwright.sync_api import sync_playwright
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    if args.out:
        args.out.mkdir(exist_ok=False)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=shutil.which("google-chrome")
                                     or shutil.which("chromium"), chromium_sandbox=True)
        try:
            for hosted in (False, True):
                data = page(hosted=hosted)
                for lang in (("en", "ar", "ja") if hosted else LANGUAGES):
                    with isolated(browser, data, mobile=lang != "en", shortcut="?guide=1#en") as tab:
                        mapping(tab, lang)
                with isolated(browser, data, mobile=True, shortcut="?guide=1#cs") as tab:
                    report(tab, browser)
                    if args.out:
                        shot(tab, args.out, "hosted" if hosted else "offline")
                print("Verified", "hosted build" if hosted else "offline build", "· 200 rows and private report")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
