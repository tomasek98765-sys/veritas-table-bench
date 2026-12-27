"""End-to-end tests for five explicit rule controls. No model or live web access."""
from __future__ import annotations

import json
from pathlib import Path
import shutil

from veritas.protocol import encoded
from veritas.world import LANGUAGES, guided
from veritas.world.engine import SAMPLE, parse_csv
from veritas.world.results import rules
from .check_ui import download, isolated, layout, require, switch, upload
from .page import page

MARK = "PRIVATE_SENSOR"
NAME = "PRIVATE_READER"
RAW = "PRIVATE_RAW</pre><img src=x onerror=alert(1)>"
CSV = f"id,label,value,unit\n01,{MARK},-0.5,L\n1,Valley,-0.5,L\n3,Slope,-0.5,L\n"


def controls(data=CSV, code="cs"):
    """Build deterministic inputs that exercise all axes and include an untrusted string."""
    project = guided.select(parse_csv(data), code, "stress")
    runs = []
    for side in range(5):
        run = dict(name=f"{NAME} {side}", replies=[])
        answers = rules(project, "id" if side == 1 else "both")
        for case, request, prediction in zip(project.cases, project.packet.records, answers, strict=True):
            prediction["id"] = case["echo"]
            if side == 2 and case["variant"] & 1:
                prediction.update(status="abstain", value=None, unit=None, citations=[])
            if side == 3 and prediction["status"] == "answer":
                prediction["citations"] = [next(r["id"] for r in project.rows if r["id"] != prediction["citations"][0])]
            raw = encoded(prediction).decode()
            if side == 4:
                raw = [RAW, encoded(dict(prediction, id="q-wrong")).decode(), raw, None][case["variant"]]
            run["replies"].append(dict(id=request["id"], prompt_sha256=request["prompt_sha256"],
                                       outcome="timeout" if raw is None else "response", output=raw))
        runs.append(run)
    return project, runs


def open_panel(tab, key):
    node = tab.locator("#" + key)
    if not node.evaluate("node=>node.open"):
        node.locator(":scope>summary").click()


def check_bars(tab, key, totals):
    tab.select_option("#guide-metric", key)
    bars = tab.locator("#guide-metric").locator("xpath=ancestor::section[1]").locator("progress")
    values = bars.evaluate_all("a=>a.map(x=>[x.value,x.max])")
    require(values == [list(pair) for pair in totals], (key, values, totals))


def check_privacy(tab, browser):
    from .check_guide import verify_report
    require(not tab.locator("#guide-full").is_checked(), "report privacy default")
    for full in (False, True):
        tab.locator("#guide-full").set_checked(full)
        data = download(tab, "guide-report")
        verify_report(browser, data, 12, full=full, personal=True)
        require(b"gr-method" in data and b' class="gr-fill"' in data, "report method and charts")
        require((b'<div class="gr-why">' in data) == full, "private row explanation")
        with isolated(browser, data, scripts=False) as report:
            require(report.locator("article .gr-chart-row").count() >= 20, "five chart series")
            require(report.locator("article .gr-stable-card").count() == 5, "five stability cards")
            require(report.locator("article .gr-item .gr-answer").count() == 60, "all verdicts")
            require(report.locator("article .gr-evidence").count() == (12 if full else 0), "private tables")
            report.emulate_media(media="print")
            require(report.locator(".gr-page").is_visible(), "report print view")
            require(report.evaluate("Array.from(document.querySelectorAll('.gr-scroll')).every("
                                    "n=>n.clientWidth>=n.scrollWidth-1)"), "scores fit on paper")
    tab.locator("#guide-full").uncheck()


def history(tab):
    require(tab.evaluate("localStorage.length") == 0, "test must never persist automatically")
    open_panel(tab, "guide-history")
    tab.locator("#history-save").click()
    require(tab.evaluate("localStorage.length") == 0, "unnamed series")
    tab.fill("#history-series", "Bench")
    tab.click("#history-save")
    tab.select_option("#history-model", "3")
    tab.click("#history-save")
    require(tab.locator(".history-entry").count() == 2, "two scores")
    text = tab.evaluate("JSON.stringify(Object.entries(localStorage))")
    backup = download(tab, "history-export")
    entries = json.loads(backup)["entries"]
    for token in (MARK, NAME, "PRIVATE_RAW", "r-", "q-wrong", "Slope", "Valley", "citations\""):
        require(token not in text and token not in backup.decode(), token)
    require([e["scores"]["exact"] for e in entries] == [[12, 12], [8, 12]], "history scores")
    require(all(set(e) == {"at", "series", "prompt", "scores"} for e in entries), "record shape")
    require(tab.locator(".history-entry").first.locator(".gr-no").count() == 2, "deteriorations")
    tab.select_option("#history-metric", "rightNumber")
    require(tab.locator(".history-scroll progress").evaluate_all("a=>a.map(x=>x.value)") == [0, 4], "trend")
    tab.click("#history-remove-1")
    tab.click("#history-cancel")
    require(tab.locator(".history-entry").count() == 2, "cancel")
    tab.click("#history-remove-0")
    tab.click("#history-confirm")
    require(tab.locator(".history-entry").count() == 1, "single delete")
    for _ in range(2):
        upload(tab, "history-import", "backup.json", backup)
        tab.locator(".history-entry").nth(1).wait_for()
        require(download(tab, "history-export") == backup, "idempotent import")
    malicious = json.loads(backup)
    malicious["entries"][0]["raw"] = RAW
    upload(tab, "history-import", "bad.json", encoded(malicious) + b"\n")
    tab.locator("#history-status.guide-sensitive").wait_for()
    require(download(tab, "history-export") == backup, "atomic rejection")
    layout(tab, "history")
    tab.click("#history-clear")
    tab.click("#history-confirm")
    require(tab.evaluate("localStorage.length") == 0, "remove only history")
    upload(tab, "history-import", "backup.json", backup)
    tab.locator(".history-entry").nth(1).wait_for()
    tab.click("#guide-new")
    tab.click("#confirm")
    project, runs = controls(code="en")
    upload(tab, "guide-file", "english.json", guided.save(project, "stress", runs[:1]))
    open_panel(tab, "guide-history")
    tab.fill("#history-series", "Bench")
    tab.click("#history-save")
    require(tab.locator("#history-group option").count() == 2, "never group different prompts")
    require(tab.locator(".history-entry").count() == 1, "new series starts at zero comparisons")


def exercise(tab, browser, *, mobile, thorough):
    project, runs = controls()
    upload(tab, "guide-file", "two.json", guided.save(project, "stress", runs[:2]))
    tab.locator("#guide-join-open").wait_for()
    upload(tab, "guide-join", "three.json", guided.save(project, "stress", runs[2:]))
    tab.locator("#guide-bar-4").wait_for()
    require(not tab.locator("#guide-add").count(), "five-reader cap")
    require(download(tab, "guide-save") == guided.save(project, "stress", runs), "join roundtrip")
    require(tab.locator(".guide-side").count() == 5, "five-reader evidence")
    check_bars(tab, "exact", [(12, 12), (8, 12), (6, 12), (8, 12), (3, 12)])
    check_bars(tab, "unsafe", [(0, 8), (4, 8), (0, 8), (0, 8), (0, 8)])
    check_bars(tab, "formatErrors", [(0, 12)] * 4 + [(6, 12)])
    check_bars(tab, "invalid", [(0, 12)] * 4 + [(9, 12)])
    check_bars(tab, "rightNumber", [(0, 4)] * 3 + [(4, 4), (0, 4)])
    tab.click("#guide-bar-3")
    require(tab.input_value("#guide-focus") == "3" and tab.input_value("#guide-filter") == "rightNumber",
            "chart focuses matching model and predicate")
    require(tab.inner_text("#guide-matches .stat") == "4 / 4", "use all four numeric targets")
    require(tab.locator("#guide-evidence .gr-stray").count() >= 1, "wrong witness")
    require(tab.locator("#guide-evidence .gr-needed").count() == 1, "target row")
    require(tab.locator(".gr-evidence").evaluate("n=>n.scrollWidth<=n.clientWidth+1"), "all evidence visible")
    require(tab.locator(".guide-side").nth(3).locator(".gr-diagnosis strong").count() == 1, "numeric-only trap")
    tab.click("#guide-order-2")
    require(tab.input_value("#guide-filter") == "order", "paired flip filter")
    require(tab.locator("#guide-matches .stat").inner_text() == "6 / 6", "use the six matched pairs")
    prompts = []
    for v in range(4):
        tab.click(f"#guide-variant-{v}")
        ask = json.loads(tab.input_value("#guide-detail-prompt").splitlines()[-1])
        prompts.append(ask["questions"][0])
        require(tab.locator(".guide-question").inner_text() == prompts[-1]["question"], "actual wording")
        require(tab.locator("#guide-evidence tbody th").all_inner_texts() == [r["id"] for r in ask["rows"]],
                "actual row order")
    require(len({q["id"] for q in prompts}) == 1 and len({q["question"] for q in prompts}) == 2,
            "stable echoes with two wordings")
    open_panel(tab, "guide-all-metrics")
    open_panel(tab, "guide-analysis")
    layout(tab, "five readers")
    require("undefined" not in tab.inner_text("body"), "all labels")
    if thorough:
        check_privacy(tab, browser)
        history(tab)
        for code in LANGUAGES if mobile else ("cs", "en", "ar"):
            switch(tab, code)
            open_panel(tab, "guide-history")
            tab.locator("#history-group").wait_for()
            open_panel(tab, "guide-all-metrics")
            open_panel(tab, "guide-analysis")
            layout(tab, code + " aggregate")
            require(not tab.is_checked("#guide-full"), "redaction reset")


def enter(tab):
    tab.click("#guide-count-5")
    require(not tab.is_checked("#guide-stress"), "standard test is the default")
    tab.check("#guide-stress")
    require(tab.inner_text(".guide-number bdi") == "12", "four prompts per question")
    tab.click("#guide-start")
    tab.locator("#guide-reply-4").wait_for()
    project, runs = controls(SAMPLE)
    require(tab.input_value("#guide-prompt") == project.packet.records[0]["prompt"], "first stress prompt")
    for i, run in enumerate(runs):
        tab.fill(f"#guide-reply-{i}", run["replies"][0]["output"] or " ")
    tab.click("#guide-next")
    require(tab.input_value("#guide-prompt") == project.packet.records[1]["prompt"], "next stress prompt")
    restored, mode, readers = guided.restore(download(tab, "guide-save"))
    require(mode == "stress" and len(readers) == 5 and restored.requests() == project.requests(), "partial restore")
    layout(tab, "five reply editors")


def verify(browser, data, *, hosted):
    for mobile in (False, True):
        with isolated(browser, data, mobile=mobile, shortcut="?guide=1#cs") as tab:
            exercise(tab, browser, mobile=mobile, thorough=not hosted)
    with isolated(browser, data, mobile=True, shortcut="?guide=1#cs") as tab:
        enter(tab)
    with isolated(browser, data, mobile=True, shortcut="?guide=1#en") as tab:
        tab.evaluate("""Object.defineProperty(window,'localStorage',{get(){throw new Error('disabled')}})""")
        project, runs = controls()
        upload(tab, "guide-file", "five.json", guided.save(project, "stress", runs))
        open_panel(tab, "guide-history")
        tab.fill("#history-series", "Private")
        tab.click("#history-save")
        require(len(json.loads(download(tab, "history-export"))["entries"]) == 1, "no storage fallback")
        require(tab.locator(".history-body .guide-sensitive").count() > 0, "temporary warning")
    print("Five rule controls, stability, graphs, history and report privacy OK", hosted, flush=True)


def main():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"),
                                     chromium_sandbox=True)
        try:
            for hosted in (False, True):
                verify(browser, page(hosted=hosted), hosted=hosted)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
