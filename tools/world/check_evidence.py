"""Exercise the shipped evidence controls and a private direct preview in an offline browser."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil

from tools.evidence_audit import REFERENCE
from veritas.cli import _new_output
from veritas.evidence import compare
from veritas.evidence_examples import example_pair, examples
from veritas.protocol import digest, encoded
from .check_ui import isolated, layout, require
from .page import page


def controls(tab, label):
    """Report hidden names, duplicate identities and undersized interactive targets."""
    issues = tab.evaluate("""() => {
      const shown=[...document.querySelectorAll('.ev :is(button,select,input,summary,textarea)')]
        .filter(e=>e.checkVisibility() && !e.closest('details:not([open]) > :not(summary)'));
      const small=shown.filter(e=>e.offsetHeight<44||e.offsetWidth<44).map(e=>[e.id,e.offsetWidth,e.offsetHeight]);
      const unnamed=shown.filter(e=>!(e.getAttribute("aria-label")||e.getAttribute("aria-labelledby")||
        e.labels?.length||e.innerText.trim())).map(e=>e.id);
      const ids=[...document.querySelectorAll('.ev [id]')].map(e=>e.id);
      return {small,unnamed,repeated:ids.length-new Set(ids).size};
    }""")
    require(not any(issues.values()), f"{label} {issues}")


def check(browser, data, *, snapshots=None):
    total = comparisons = 0
    cases = list(examples())
    sides = [list(side) for side in zip(*(example_pair(c["id"]) for c in cases))]
    pairs = {p["id"]: p for p in compare(cases, *sides)["results"]}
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
            controls(b, code + " initial")
            shot("permitted")
            click("#ev-switch-p02")
            require(not passed() and field("row-B").get_attribute("aria-pressed") == "true", "B is now barred")
            shot("barred")
            click("#ev-row-B")
            click("#ev-row-A")
            require(passed(), "restore A")
            click("#ev-switch-p03")
            require(not passed(), "A is now barred")
            click("#ev-view-check")
            require(field("check").input_value() == "current" and b.locator(".ev-review.ev-pass").count(),
                    "wrong current task check")
            states = set()
            for v in ("ok", "banned", "withdrawn", "missing", "priority", "trace", "conflict"):
                field("check").select_option(v)
                require(not field("result").count() and not field("pair-summary").count()
                        and not field("copy").count(), "a design exercise left a live score or prompt")
                require(b.locator(".ev-review.ev-fail").count() == int(v != "ok"), f"design state {v}")
                states.add(b.locator(".ev-review").inner_text())
                layout(b, f"{code} {v}")
                controls(b, f"{code} {v}")
            require(len(states) == 6, "missing or conflated design warnings")
            shot("conflicting-prices")
            click("#ev-check-intent")
            reason = field("design-output").inner_text()
            require(all(k in reason for k in ("K-22", "K-36", "Bříza", "Dub"))
                    and b.locator(".ev-review.ev-pass").count(), "intentional conflict was blocked")
            click("#ev-view-single")
            require(not passed() and field("row-A").get_attribute("aria-pressed") == "true", "lost work during review")
            click("details.ev-foot:has(.ev-matrix) summary")
            require(b.locator(".ev-matrix .ev-yes").count() == 7 and
                    b.locator(".ev-matrix .ev-no").count() == 11, "price matrix")
            layout(b, code + " price matrix")
            click("#ev-p04-B")
            require(not passed() and field("case").input_value() == "p04", "price drill-down")
            visited = set()
            choice = "all" if narrow else "case"
            for n in range(1 if narrow else 4):
                if not narrow:
                    click("#ev-cat-" + str(n))
                for uid in field(choice).locator("option").evaluate_all("options=>options.map(o=>o.value)"):
                    field(choice).select_option(uid)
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
                    click("#ev-view-compare")
                    outcome = field("pair-summary").get_attribute("data-outcome")
                    require(outcome == pairs[uid]["outcome"], f"different pair verdict for {uid}")
                    changed = b.locator(".ev-pair-table .ev-changed").evaluate_all(
                        "rows=>rows.map(r=>r.id.replace('ev-diff-',''))")
                    require(changed == pairs[uid]["difference"]["changed"], f"changed fields {uid}")
                    for j, reply in enumerate(example_pair(uid)):
                        selected = b.locator(f'[id^="ev-cite-{j}-"][aria-pressed=true]').evaluate_all(
                            "xs=>xs.map(x=>x.id.slice(10))")
                        require(sorted(selected) == sorted(reply["citations"]), f"incorrect highlights for {uid}")
                    layout(b, f"{code} {uid} pair")
                    controls(b, f"{code} {uid} pair")
                    if uid == "p02":
                        require("10 JPY" in field("note-0").inner_text() and
                                field("note-0").inner_text().endswith(" · A"), "missing proposed repair")
                    if uid in ("p02", "e12"):
                        shot(uid + "-compare")
                    comparisons += 1
                    click("#ev-view-single")
            require(visited == set(REFERENCE), "unreachable exercise")
            if narrow:
                click("#ev-next")
                require(field("all").input_value() == "p01", "cannot cycle all exercises")
                click("#ev-prev")
                require(field("all").input_value() == "e12", "cannot cycle backwards")
            else:
                click("#ev-cat-0")
            field(choice).select_option("p02")
            field("view-compare").focus()
            b.keyboard.press("Enter")
            require(b.evaluate("document.activeElement.id") == "ev-view-compare", "mode switch lost focus")
            trigger = field("cite-0-A")
            trigger.focus()
            b.keyboard.press("Space")
            require(trigger.get_attribute("aria-pressed") == "true", "keyboard cannot select row")
            click("#ev-cite-0-B")
            require(field("pair-summary").get_attribute("data-outcome") == "both_pass", "could not fix first")
            field("unit-1").fill("USD")
            require(field("pair-summary").get_attribute("data-outcome") == "only_first", "unit mismatch")
            field("unit-1").fill("JPY")
            field("value-1").fill("10.000000000000000001")
            require(field("pair-summary").get_attribute("data-outcome") == "only_first", "precision lost")
            field("value-1").fill("+010,00")
            require(not b.locator(".ev-changed").count(), "false numeric difference")
            if narrow:
                require(field("go-result").inner_text() == field("pair-summary").locator("strong").inner_text(),
                        "the mobile summary disagrees with the verdict")
                click("#ev-go-result")
                require(b.evaluate("document.activeElement.id") == "ev-pair-summary", "jump lost focus")
            click("#ev-input-json")
            click(".ev-fold:has(#ev-copy) summary")
            controls(b, code + " pasted pair")
            task = json.loads(b.locator(".ev-prompt").input_value().splitlines()[-1])
            require(task["id"] == "p02" and set(task) == {"id", "rows", "op", "query", "exclude", "question"},
                    "pair prompt includes reference")
            raw = field("json-0")
            original = raw.input_value()
            sentinel = "<b>LOCAL_ONLY_847</b>"
            raw.fill(json.dumps(dict(json.loads(original), citations=[sentinel])))
            require(field("pair-summary").get_attribute("data-outcome") == "only_second"
                    and sentinel in field("citations-cell-0").text_content()
                    and not field("citations-cell-0").locator("b").count(), "unsafe citation handling")
            require(sentinel not in b.locator(".ev-prompt").input_value(), "reply entered prompt")
            layout(b, code + " pasted pair")
            raw.fill(original + " " * 16384)
            require(len(raw.input_value()) > 16384 and raw.get_attribute("aria-invalid") == "true",
                    "pasted data was silently truncated")
            raw.fill(original.replace("{", '{"id":"other",'))
            require(field("pair-summary").get_attribute("data-outcome") == "invalid" and
                    field("json-1").get_attribute("aria-invalid") == "false" and
                    not b.locator(".ev-changed").count(), "invalid side polluted comparison")
            field("json-1").fill(json.dumps(dict(json.loads(original), citations=[sentinel])))
            click("#ev-view-check")
            field("check").select_option("conflict")
            click("#ev-view-compare")
            require(sentinel in field("json-1").input_value(), "lost pair when checking the task")
            click("#ev-clear-0")
            require(field("json-0").input_value() == "" and sentinel in field("json-1").input_value(),
                    "cannot clear one reply independently")
            click("#ev-switch-p01")
            click("#ev-input-json")
            require(sentinel not in field("json-1").input_value() and "LOCAL_ONLY_847" not in b.url,
                    "pasted reply transferred to another exercise")
            click("#ev-reset-pair")
            require(field("pair-summary").get_attribute("data-outcome") == "both_pass", "pair reset failed")
            click("#ev-language")
            require(b.locator(".ev").get_attribute("lang") != code, "cannot change exercise language")
            click("#ev-back")
            require("evidence=" not in b.url and not field("result").count(), "stale exercise")
            click("#ev-open")
            require(passed() and field("case").input_value() == "p01", "restart")
            click("#ev-paste")
            require(field("json").input_value() == "", "a previous reply survived")
            require("LOCAL_ONLY_847" not in json.dumps(b.context.storage_state()), "unexpected persistence")

    for view, marker in (("compare", "#ev-pair-summary"), ("check", "#ev-check"),
                         ("invalid", "#ev-result"), ("check&view=compare", "#ev-result")):
        with isolated(browser, data, shortcut=f"?evidence=p02&view={view}#en") as tab:
            require(tab.locator(marker).count() == 1, "bad view selection")
            if view == "compare":
                require(tab.locator(marker).get_attribute("data-outcome") == "only_second", "wrong deep link")
                tab.locator("#ev-back").click()
                require("view=" not in tab.url and "evidence=" not in tab.url, "stale comparison link")
    for query in ("?evidence=constructor#en", "?evidence=p02&evidence=p01#cs", "?guide=1&evidence=p01#en"):
        with isolated(browser, data, shortcut=query) as tab:
            require(not tab.locator("#ev-result").count(), "untrusted or conflicting link selected a question")
    return dict(sha256=digest(data), browser=browser.version, exercises=len(REFERENCE),
                valid_proofs=total, paired_examples=comparisons, languages=["en", "cs"], external_requests=0)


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
