"""Exercise the shipped evidence controls and a private direct preview in an offline browser."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil

from tools.evidence_audit import REFERENCE
from veritas.cli import _new_output
from veritas.protocol import digest, encoded
from .check_ui import isolated, layout, require
from .page import page


def check(browser, data, *, snapshots=None):
    total = 0
    for code, narrow in (("en", False), ("cs", True)):
        with isolated(browser, data, mobile=narrow, shortcut="?evidence=p01#" + code) as browser_page:
            b = browser_page

            def click(selector):
                b.locator(selector).click()

            def passed():
                return b.locator("#ev-result.ev-pass").count() == 1

            def field(name):
                return b.locator("#ev-" + name)

            def shot(name):
                if snapshots:
                    b.screenshot(path=snapshots / f"{code}-{name}.png", full_page=True)

            require(passed(), "B applies on Wednesday")
            layout(b, code + " initial")
            shot("permitted")
            click("#ev-switch-p02")
            require(not passed() and field("row-B").get_attribute("aria-pressed") == "true", "B is now barred")
            shot("barred")
            click("#ev-row-B")
            click("#ev-row-A")
            require(passed(), "restore A")
            click("#ev-switch-p03")
            require(not passed(), "A is now barred")
            click("details.ev-foot:has(#ev-check) summary")
            states = set()
            for v in ("ok", "banned", "withdrawn", "missing", "priority", "trace", "conflict"):
                field("check").select_option(v)
                states.add(b.locator(".ev-review").inner_text())
                layout(b, f"{code} {v}")
            require(len(states) == 6, "missing or conflated design warnings")
            click("details.ev-foot:has(.ev-matrix) summary")
            require(b.locator(".ev-matrix .ev-yes").count() == 7 and
                    b.locator(".ev-matrix .ev-no").count() == 11, "price matrix")
            layout(b, code + " price matrix")
            click("#ev-p04-B")
            require(not passed() and field("case").input_value() == "p04", "price drill-down")
            visited = set()
            for n in range(4):
                click("#ev-cat-" + str(n))
                for uid in b.locator("#ev-case option").evaluate_all("options=>options.map(o=>o.value)"):
                    field("case").select_option(uid)
                    visited.add(uid)
                    layout(b, f"{code} {uid}")
                    require("undefined" not in b.locator("main").text_content(), "untranslated evidence label")
                    click("#ev-paste")
                    click(".ev-fold:has(#ev-copy) summary")
                    request = json.loads(b.locator(".ev-prompt").input_value().splitlines()[-1])
                    require(request["id"] == uid and set(request) == {"id", "rows", "op", "query", "exclude", "question"},
                            "answer leakage in the exercise prompt")
                    for v, unit, group in REFERENCE[uid]:
                        reply = dict(id=uid, value=v, unit=unit, status="answer", citations=list(reversed(group)))
                        field("json").fill(json.dumps(reply))
                        require(passed(), f"valid proof {uid} {group}")
                        total += 1
                        field("json").fill(json.dumps(dict(reply, citations=list(group) * 2)))
                        require(not passed(), "duplicate citation survived")
                    field("json").fill(json.dumps(dict(reply, citations=["<b>LOCAL_ONLY_847</b>"])))
                    require(not passed() and "LOCAL_ONLY_847" not in b.url and
                            not b.locator("#ev-result b:has-text('LOCAL_ONLY_847')").count(), "unsafe citation handling")
                    layout(b, f"{code} {uid} raw")
                    click("#ev-manual")
                    if uid == "e01":
                        expected = "44.5" if code == "en" else "41,7"
                        require(expected in b.locator(".ev-cell").last.inner_text(), "incorrect recorded age")
                        field("reader").select_option("gru")
                        field("edit").select_option("swap")
                        outcome = b.locator(".ev-cell").last.text_content().replace(",", ".")
                        require("44.5" in outcome and "Cheb" in outcome, "wrong swapped recording")
                        shot("districts")
                    if uid == "e10":
                        require(not passed(), "mixed route accepted")
                        click("#ev-row-R2")
                        require(not passed(), "extra route leg accepted")
                        click("#ev-row-R4")
                        require(passed(), "complete route rejected")
                        shot("connected")
                    if uid == "e03":
                        field("value").fill("3.0000000000000000001")
                        click("#ev-row-D5")
                        require(not passed(), "rounded a long decimal")
                        field("value").fill("+03,00")
                        require(passed(), "rejected the exact count")
            require(visited == set(REFERENCE), "unreachable exercise")
            click("#ev-language")
            require(b.locator(".ev").get_attribute("lang") != code, "cannot change exercise language")
            click("#ev-back")
            require("evidence=" not in b.url and not field("result").count(), "stale exercise")
            click("#ev-open")
            require(passed() and field("case").input_value() == "p01", "restart")
            click("#ev-paste")
            require(field("json").input_value() == "", "a previous reply survived")
            require("LOCAL_ONLY_847" not in json.dumps(b.context.storage_state()), "unexpected persistence")

    for query in ("?evidence=constructor#en", "?evidence=p02&evidence=p01#cs", "?guide=1&evidence=p01#en"):
        with isolated(browser, data, shortcut=query) as tab:
            require(not tab.locator("#ev-result").count(), "untrusted or conflicting link selected a question")
    return dict(sha256=digest(data), browser=browser.version, exercises=len(REFERENCE),
                valid_proofs=total, languages=["en", "cs"], external_requests=0)


if __name__ == "__main__":
    from playwright.sync_api import sync_playwright
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--hosted", action="store_true")
    args = cli.parse_args()
    with _new_output(args.out) as folder, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=shutil.which("google-chrome")
                                     or shutil.which("chromium"), chromium_sandbox=True)
        try:
            proof = check(browser, page(hosted=args.hosted), snapshots=folder)
            (folder / "checks.json").write_bytes(encoded(proof) + b"\n")
            print(json.dumps(proof, indent=2))
        finally:
            browser.close()
